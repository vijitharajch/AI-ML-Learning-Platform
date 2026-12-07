from collections import OrderedDict
import copy
import os
from pathlib import Path
import secrets
import threading
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from .database import Base, engine, get_db
from .models import QuizAttempt, Feedback
from .schemas import (
    ChatRequest,
    QuizRequest,
    QuizEvaluateRequest,
    DiagramRequest,
    ProgressRequest,
    FeedbackRequest,
)
from .ai import tutor, quiz, generate_mermaid_diagram, normalize_level
from .personalization import (
    CURRICULUM_TOPICS,
    evaluate_quiz,
    generate_learning_feedback,
    identify_weak_topics,
    recommend_difficulty,
    recommend_next_topic,
    resolve_adaptive_difficulty,
)
from .rag import Retriever

TOPICS = CURRICULUM_TOPICS

Base.metadata.create_all(bind=engine)
app = FastAPI(title="LearnML API", version="1.0.0")
origins = [
    x.strip()
    for x in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if x.strip()
]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
retriever = Retriever()

_MAX_STORED_QUIZZES = 500
_QUIZ_STORE: OrderedDict = OrderedDict()
_QUIZ_STORE_LOCK = threading.Lock()


def _store_generated_quiz(topic: str, level: str, questions: list) -> str:
    quiz_id = secrets.token_urlsafe(16)
    with _QUIZ_STORE_LOCK:
        _QUIZ_STORE[quiz_id] = {
            "topic": topic,
            "level": level,
            "questions": copy.deepcopy(questions),
        }
        while len(_QUIZ_STORE) > _MAX_STORED_QUIZZES:
            _QUIZ_STORE.popitem(last=False)
    return quiz_id


def _get_stored_quiz(quiz_id: str):
    with _QUIZ_STORE_LOCK:
        entry = _QUIZ_STORE.get(quiz_id)
        return copy.deepcopy(entry) if entry is not None else None


def _infer_topic_from_message(message: str):
    text = (message or "").strip().lower()
    for topic in CURRICULUM_TOPICS:
        if topic.lower() in text:
            return topic
    return None


def _resolve_requested_level(requested_level, adaptive: bool, profile: dict, topic: str = None):
    raw_level = (requested_level or "").strip().lower()
    use_adaptive = bool(adaptive) or raw_level in ("", "auto", "adaptive")
    topic_averages = profile.get("topic_averages") or {}
    recommended = resolve_adaptive_difficulty(topic_averages, topic=topic, default_level="beginner")
    if use_adaptive:
        return recommended, recommended, True
    return normalize_level(raw_level), recommended, False


def _build_learner_profile(db: Session):
    topic_rows = (
        db.query(QuizAttempt.topic, func.avg(QuizAttempt.score * 100.0 / QuizAttempt.total).label("avg"))
        .group_by(QuizAttempt.topic)
        .all()
    )
    topic_averages = {row.topic: round(float(row.avg), 2) for row in topic_rows}
    analysis = identify_weak_topics(topic_averages)
    sorted_topics = sorted(topic_averages.items(), key=lambda item: (item[1], item[0].lower()))

    overall_average = analysis["summary"]["overall_average"] if topic_averages else None

    feedback_rows = db.query(Feedback).order_by(Feedback.created_at.desc()).limit(50).all()
    low_rated_topics = []
    pref_ratings = {}
    for row in feedback_rows:
        if row.rating <= 3 and row.topic not in low_rated_topics:
            low_rated_topics.append(row.topic)
        if row.preference:
            pref_ratings.setdefault(row.preference, []).append(row.rating)

    preferred_format = None
    if pref_ratings:
        preferred_format = max(
            pref_ratings.items(),
            key=lambda item: (sum(item[1]) / len(item[1]), len(item[1])),
        )[0]

    return {
        "topic_averages": topic_averages,
        "weak_topics": analysis["weak_topics"],
        "average_topics": analysis["average_topics"],
        "strong_topics": analysis["strong_topics"],
        "classifications": analysis["classifications"],
        "analysis": analysis,
        "low_rated_topics": low_rated_topics,
        "preferred_format": preferred_format,
        "overall_average": overall_average,
        "sorted_topics": sorted_topics,
    }


@app.get("/")
def root():
    return {"name": "LearnML API", "docs": "/docs"}


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "ai_configured": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "rag_enabled": retriever.collection is not None,
    }


@app.get("/api/topics")
def topics():
    return {"topics": TOPICS}


@app.post("/api/chat")
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    try:
        context = retriever.search(payload.message)
        profile = _build_learner_profile(db)
        inferred_topic = _infer_topic_from_message(payload.message)
        effective_level, recommended_level, adaptive_applied = _resolve_requested_level(
            payload.level, payload.adaptive, profile, topic=inferred_topic
        )
        answer = tutor(
            payload.message,
            effective_level,
            payload.preference,
            context,
            payload.history,
            learner_profile=profile,
        )
        return {
            "answer": answer,
            "used_retrieval": bool(context),
            "level": effective_level,
            "recommended_difficulty": recommended_level,
            "adaptive_applied": adaptive_applied,
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI request failed: {exc}")


@app.post("/api/quiz")
def create_quiz(payload: QuizRequest, db: Session = Depends(get_db)):
    try:
        profile = _build_learner_profile(db)
        effective_level, recommended_level, adaptive_applied = _resolve_requested_level(
            payload.level, payload.adaptive, profile, topic=payload.topic
        )
        context = retriever.search(payload.topic)
        result = quiz(
            payload.topic,
            effective_level,
            payload.count,
            learner_profile=profile,
            context=context,
        )
        questions = result.get("questions", [])
        quiz_id = _store_generated_quiz(payload.topic, effective_level, questions)
        return {
            "quiz_id": quiz_id,
            "topic": payload.topic,
            "level": effective_level,
            "recommended_difficulty": recommended_level,
            "adaptive_applied": adaptive_applied,
            "questions": questions,
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Quiz generation failed: {exc}")


@app.post("/api/quiz/evaluate")
def evaluate_quiz_endpoint(payload: QuizEvaluateRequest, db: Session = Depends(get_db)):
    stored = _get_stored_quiz(payload.quiz_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Quiz session not found or expired.")

    submitted_answers = payload.answers if payload.answers is not None else payload.user_answers
    try:
        evaluation = evaluate_quiz(stored["questions"], submitted_answers)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if payload.save_progress and evaluation["total_questions"] > 0:
        db.add(
            QuizAttempt(
                topic=stored["topic"],
                score=evaluation["correct_answers"],
                total=evaluation["total_questions"],
                preference=payload.preference,
            )
        )
        db.commit()

    next_difficulty = recommend_difficulty(evaluation["percentage_score"]).lower()
    return {
        "quiz_id": payload.quiz_id,
        "topic": stored["topic"],
        "level": stored["level"],
        "score": evaluation["correct_answers"],
        "total_questions": evaluation["total_questions"],
        "percentage": evaluation["percentage_score"],
        "percentage_score": evaluation["percentage_score"],
        "correct_answers": evaluation["correct_answers"],
        "incorrect_answers": evaluation["incorrect_answers"],
        "recommended_difficulty": next_difficulty,
        "question_feedback": evaluation["question_feedback"],
    }


@app.post("/api/diagram")
def create_diagram(payload: DiagramRequest, db: Session = Depends(get_db)):
    try:
        profile = _build_learner_profile(db)
        effective_level, recommended_level, adaptive_applied = _resolve_requested_level(
            payload.level, payload.adaptive, profile, topic=payload.topic
        )
        diagram = generate_mermaid_diagram(payload.topic, effective_level)
        return {
            **diagram,
            "recommended_difficulty": recommended_level,
            "adaptive_applied": adaptive_applied,
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Diagram generation failed: {exc}")


@app.post("/api/progress")
def save_progress(payload: ProgressRequest, db: Session = Depends(get_db)):
    if payload.score > payload.total:
        raise HTTPException(status_code=400, detail="Score cannot exceed total")
    db.add(QuizAttempt(topic=payload.topic, score=payload.score, total=payload.total, preference=payload.preference))
    db.commit()
    return {"saved": True}


@app.get("/api/progress")
def get_progress(db: Session = Depends(get_db)):
    rows = db.query(QuizAttempt).order_by(QuizAttempt.created_at.desc()).limit(100).all()
    attempts = [
        {
            "id": r.id,
            "topic": r.topic,
            "score": r.score,
            "total": r.total,
            "percentage": round(100 * r.score / r.total),
            "preference": r.preference,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
    return {
        "attempts": attempts,
        "total_attempts": len(attempts),
        "average_score": round(sum(a["percentage"] for a in attempts) / len(attempts)) if attempts else 0,
    }


@app.get("/api/analysis")
def get_analysis(db: Session = Depends(get_db)):
    profile = _build_learner_profile(db)
    total_attempts = db.query(func.count(QuizAttempt.id)).scalar() or 0
    topic_averages = profile["topic_averages"]
    analysis = profile["analysis"]
    next_rec = recommend_next_topic(topic_averages)

    if not topic_averages:
        starter_topic = next_rec["recommended_topic"]
        return {
            "has_data": False,
            "total_attempts": total_attempts,
            "overall_average": 0.0,
            "overall_performance": "No attempts yet",
            "recommended_difficulty": "beginner",
            "next_recommended_topic": starter_topic,
            "weak_topics": [],
            "average_topics": [],
            "strong_topics": [],
            "classifications": {},
            "summary": analysis["summary"],
            "learning_feedback": {
                "topic": starter_topic,
                "score": 0.0,
                "performance_level": "New Learner",
                "recommended_difficulty": "Beginner",
                "summary": "No quiz attempts recorded yet. Take your first beginner quiz to establish a baseline.",
                "strengths": ["Ready to build Machine Learning fundamentals from a clean baseline."],
                "areas_for_improvement": [f"Complete an initial assessment on {starter_topic} to identify focus areas."],
                "next_learning_steps": [
                    f"Study {starter_topic} at the beginner level.",
                    "Complete a 5-question quiz to unlock personalized weak-topic diagnostics.",
                ],
                "source": "rule_based",
            },
            "improvement_suggestions": [
                f"Start with {starter_topic} at beginner difficulty.",
                "Complete your first quiz to enable weak-topic identification and adaptive difficulty.",
            ],
        }

    overall_avg = analysis["summary"]["overall_average"]
    overall_perf = (
        "Strong" if overall_avg >= 80.0 else ("Average" if overall_avg >= 60.0 else "Weak")
    )
    recommended_diff = recommend_difficulty(overall_avg).lower()
    focus_topic, focus_score = profile["sorted_topics"][0]
    learning_feedback = generate_learning_feedback(focus_topic, focus_score)

    suggestions = list(learning_feedback.get("areas_for_improvement", []))
    for step in learning_feedback.get("next_learning_steps", []):
        if step not in suggestions:
            suggestions.append(step)
    if next_rec.get("reason") and next_rec["reason"] not in suggestions:
        suggestions.append(next_rec["reason"])

    return {
        "has_data": True,
        "total_attempts": total_attempts,
        "overall_average": overall_avg,
        "overall_performance": overall_perf,
        "recommended_difficulty": recommended_diff,
        "next_recommended_topic": next_rec["recommended_topic"],
        "weak_topics": analysis["weak_topics"],
        "average_topics": analysis["average_topics"],
        "strong_topics": analysis["strong_topics"],
        "classifications": analysis["classifications"],
        "summary": analysis["summary"],
        "learning_feedback": learning_feedback,
        "improvement_suggestions": suggestions,
    }


@app.post("/api/feedback")
def feedback(payload: FeedbackRequest, db: Session = Depends(get_db)):
    db.add(Feedback(topic=payload.topic, rating=payload.rating, preference=payload.preference))
    db.commit()
    return {"saved": True}


@app.get("/api/recommendations")
def recommendations(db: Session = Depends(get_db)):
    profile = _build_learner_profile(db)
    topic_averages = profile["topic_averages"]
    analysis = profile["analysis"]
    next_rec = recommend_next_topic(topic_averages)

    if not profile["sorted_topics"] and not profile["low_rated_topics"]:
        return {
            "recommendations": ["Introduction to Machine Learning", "Linear Regression", "Model Evaluation"],
            "recommended_topic": next_rec["recommended_topic"],
            "recommended_difficulty": next_rec["recommended_difficulty"].lower(),
            "priority": next_rec["priority"],
            "reason": next_rec["reason"],
            "all_topics_strong": False,
            "weak_topics": [],
            "average_topics": [],
            "strong_topics": [],
            "detailed_recommendations": next_rec["recommendations"],
        }

    recs = []
    seen_topics = set()

    for item in next_rec["recommendations"]:
        if item["classification"] in ("Weak", "Average") and item["score"] is not None:
            recs.append(f"Revise {item['topic']} — average {round(item['score'])}%")
            seen_topics.add(item["topic"])
        if len(recs) == 3:
            break

    if len(recs) < 3:
        for topic in profile["low_rated_topics"]:
            if topic not in seen_topics:
                alt_format = profile["preferred_format"]
                if alt_format:
                    recs.append(f"Revisit {topic} using {alt_format}-first explanations")
                else:
                    recs.append(f"Revisit {topic} with an alternative explanation format")
                seen_topics.add(topic)
            if len(recs) == 3:
                break

    if len(recs) < 3 and next_rec["all_topics_strong"]:
        adv_topic = next_rec["recommended_topic"]
        if adv_topic not in seen_topics:
            recs.append(f"Explore next: {adv_topic}")
            seen_topics.add(adv_topic)

    if len(recs) < 3:
        attempted = set(topic_averages.keys())
        for topic in CURRICULUM_TOPICS:
            if topic not in attempted and topic not in seen_topics:
                recs.append(f"Explore next: {topic}")
                seen_topics.add(topic)
            if len(recs) == 3:
                break

    if len(recs) < 3:
        for topic, avg in profile["sorted_topics"]:
            if topic not in seen_topics:
                target_diff = recommend_difficulty(avg).lower()
                recs.append(f"Challenge yourself on {topic} at {target_diff} difficulty (average {round(avg)}%)")
                seen_topics.add(topic)
            if len(recs) == 3:
                break

    return {
        "recommendations": recs,
        "recommended_topic": next_rec["recommended_topic"],
        "recommended_difficulty": next_rec["recommended_difficulty"].lower(),
        "priority": next_rec["priority"],
        "reason": next_rec["reason"],
        "all_topics_strong": next_rec["all_topics_strong"],
        "weak_topics": analysis["weak_topics"],
        "average_topics": analysis["average_topics"],
        "strong_topics": analysis["strong_topics"],
        "detailed_recommendations": next_rec["recommendations"],
    }
