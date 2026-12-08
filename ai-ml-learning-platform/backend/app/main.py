
import os
import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from .ai import tutor, tutor_with_meta
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from typing import Optional
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
from .ml_model import get_model_bundle, predict_mastery

from .ai import (
    ai_provider,
    is_ai_configured,
    quiz,
    tutor,
    generate_mermaid_diagram,
    chat_json,
    normalize_level,
)
from .auth import (
    create_user_session,
    get_current_user,
    get_optional_current_user,
    hash_password,
    revoke_user_session,
    verify_password,
)
from .database import (
    SessionLocal,
    engine,
    ensure_schema,
    get_db,
    init_db,
    seed_sample_data,
)
from .models import Feedback, Quiz, QuizAttempt, User
from .rag import Retriever
from .schemas import (
    AuthResponse,
    ChatRequest,
    FeedbackRequest,
    LoginRequest,
    LogoutResponse,
    ProgressRequest,
    QuizRequest,
    RegisterRequest,
    RegisterResponse,
    UserResponse,
    QuizEvaluateRequest,
    DiagramRequest,
    CodeRequest,
    LearningStyleRequest,
    RoadmapRequest,
    MLPredictRequest,
)
from .personalization import (
    evaluate_quiz,
    identify_weak_topics,
    recommend_difficulty,
    recommend_next_topic,
    generate_learning_feedback,
    resolve_adaptive_difficulty,
)

def _get_learner_profile(db: Session, user_id: int) -> dict:
    """Build a topic-wise performance profile from saved quiz attempts."""
    rows = (
        db.query(
            QuizAttempt.topic,
            func.avg(
                QuizAttempt.score * 100.0 / QuizAttempt.total
            ).label("average"),
        )
        .filter(QuizAttempt.user_id == user_id)
        .group_by(QuizAttempt.topic)
        .all()
    )

    topic_averages = {
        row.topic: round(float(row.average), 2)
        for row in rows
        if row.average is not None
    }

    return {
        "topic_averages": topic_averages,
        "analysis": identify_weak_topics(topic_averages),
        "recommendation": recommend_next_topic(topic_averages),
    }

def _parse_origins(raw_origins: str | None) -> list[str]:
    raw = (
        raw_origins
        if raw_origins and raw_origins.strip()
        else "http://localhost:5173,http://127.0.0.1:5173"
    )
    return [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip()
    ]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    ensure_schema(engine)

    if os.getenv("AUTO_SEED_DB", "true").lower() == "true":
        db = SessionLocal()
        try:
            seed_sample_data(db)
        finally:
            db.close()

    yield


app = FastAPI(
    title="LearnML API",
    version="1.0.0",
    lifespan=lifespan,
)

origins = _parse_origins(os.getenv("FRONTEND_ORIGINS"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials="*" not in origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

retriever = None

def get_retriever():
    global retriever
    if retriever is None:
        retriever = Retriever()
    return retriever


@app.get("/")
def root():
    return {"name": "LearnML API", "docs": "/docs"}


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "ai_configured": is_ai_configured(),
        "ai_provider": ai_provider(),
        "rag_enabled": os.getenv("RAG_ENABLED", "true").lower() == "true",
    }


@app.get("/api/topics")
def topics():
    return {
        "topics": [
            "Introduction to Machine Learning",
            "Linear Regression",
            "Logistic Regression",
            "Decision Trees",
            "Random Forest",
            "K-Nearest Neighbors",
            "Support Vector Machines",
            "K-Means Clustering",
            "Neural Networks",
            "Model Evaluation",
            "Overfitting and Regularization",
        ]
    }


@app.post("/api/chat")
def chat(payload: ChatRequest):
    try:
        context = get_retriever().search(payload.message)

        result = tutor_with_meta(
            payload.message,
            payload.level,
            payload.preference,
            context,
            payload.history,
        )

        return {
            "answer": result["answer"],
            "used_retrieval": bool(context),
            "source": result["source"],
            "provider": result["provider"],
            "model": result["model"],
            "is_demo": result["is_demo"],
            "fallback_reason": result["fallback_reason"],
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"AI request failed: {exc}",
        )

@app.post("/api/diagram")
def generate_diagram(payload: DiagramRequest):
    try:
        result = generate_mermaid_diagram(
            payload.topic,
            payload.level,
        )
        return result

    except Exception as exc:
        logger.exception("Diagram generation failed")
        raise HTTPException(
            status_code=502,
            detail=f"Diagram generation failed: {exc}",
        )
@app.post("/api/code")
def generate_code(payload: CodeRequest):
    level = normalize_level(payload.level)

    try:
        result = chat_json(
            system_prompt=(
                "You are an expert Python and Machine Learning tutor. "
                "Generate correct, beginner-friendly Python code. "
                "Return valid JSON with exactly these fields: "
                "code, explanation, example_output."
            ),
            user_prompt=(
                f"Generate a Python code example for: {payload.topic}. "
                f"Learner level: {level}. "
                "Include useful comments, keep the code executable, "
                "explain the important steps, and provide expected output. "
                "Return code as a string."
            ),
        )

        if not isinstance(result, dict):
            raise ValueError("AI returned an invalid response.")

        code = result.get("code")
        explanation = result.get("explanation")
        example_output = result.get("example_output", "")

        if not isinstance(code, str) or not code.strip():
            raise ValueError("Generated code is missing.")

        if not isinstance(explanation, str):
            explanation = "Python example generated for this topic."

        return {
            "code": code,
            "explanation": explanation,
            "example_output": str(example_output),
            "topic": payload.topic,
            "level": level,
            "adaptive": payload.adaptive,
        }

    except Exception as exc:
        logger.exception("Code generation failed")
        raise HTTPException(
            status_code=502,
            detail=f"Code generation failed: {exc}",
        )
@app.post("/api/learning-style/analyze")
def analyze_learning_style(payload: LearningStyleRequest):
    primary = payload.primary_mode
    secondary = payload.secondary_mode
    level = normalize_level(payload.detected_level)
    scores = payload.scores or {}

    fallback_summary = (
        f"Your preferred learning format is {primary}, "
        f"with {secondary} as your secondary format. "
        f"Your starting difficulty is {level}."
    )

    fallback_recommendations = [
        f"Use {primary} explanations as your primary learning format.",
        f"Use {secondary} activities to reinforce concepts.",
        f"Start with {level}-level Machine Learning topics.",
        "Take short quizzes regularly to track your understanding.",
    ]

    try:
        result = chat_json(
            system_prompt=(
                "You are an expert personalized Machine Learning tutor. "
                "Return valid JSON with exactly two fields: "
                "summary (string) and recommendations (array of strings)."
            ),
            user_prompt=(
                f"Primary learning preference: {primary}. "
                f"Secondary preference: {secondary}. "
                f"Detected level: {level}. "
                f"Questionnaire scores: {json.dumps(scores)}. "
                "Write a concise personalized learning summary and "
                "3 to 5 practical recommendations for learning Machine Learning."
            ),
        )

        if not isinstance(result, dict):
            result = {}

        summary = result.get("summary")
        recommendations = result.get("recommendations")

        if not isinstance(summary, str) or not summary.strip():
            summary = fallback_summary

        if not isinstance(recommendations, list):
            recommendations = fallback_recommendations
        else:
            recommendations = [
                str(item) for item in recommendations
                if isinstance(item, str) and item.strip()
            ] or fallback_recommendations

        return {
            "summary": summary,
            "recommendations": recommendations,
            "primary_mode": primary,
            "secondary_mode": secondary,
            "detected_level": level,
            "scores": scores,
            "method": "rule_based_questionnaire_with_ai_enrichment",
        }

    except Exception:
        logger.exception("Learning style analysis failed")

        return {
            "summary": fallback_summary,
            "recommendations": fallback_recommendations,
            "primary_mode": primary,
            "secondary_mode": secondary,
            "detected_level": level,
            "scores": scores,
            "method": "rule_based_fallback",
        }
@app.post("/api/roadmap")
def generate_roadmap(
    payload: RoadmapRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    topics = [
        "Introduction to Machine Learning",
        "Linear Regression",
        "Logistic Regression",
        "Decision Trees",
        "Random Forest",
        "K-Nearest Neighbors",
        "Support Vector Machines",
        "K-Means Clustering",
        "Neural Networks",
        "Model Evaluation",
        "Overfitting and Regularization",
    ]

    profile = (
        _get_learner_profile(db, current_user.id)
        if current_user else {"topic_averages": {}}
    )
    scores = profile.get("topic_averages", {})

    level = payload.level
    if payload.adaptive and scores:
        level = resolve_adaptive_difficulty(scores, default_level=level)

    sequence = []

    for topic in topics:
        score = scores.get(topic)

        if score is None:
            priority = "core"
            reason = "Build foundational understanding of this topic."
        elif score < 60:
            priority = "focus"
            reason = f"Your average score is {score}%. Revise this topic before advancing."
        elif score < 80:
            priority = "practice"
            reason = f"Your average score is {score}%. Practise more to strengthen your understanding."
        else:
            priority = "completed"
            reason = f"You have demonstrated strong understanding with a score of {score}%."

        sequence.append({
            "topic": topic,
            "priority": priority,
            "reason": reason,
        })

    # Bring weak topics to the front, then unattempted topics, then stronger topics.
    priority_order = {"focus": 0, "practice": 1, "core": 2, "completed": 3}
    sequence.sort(key=lambda item: priority_order[item["priority"]])

    return {
        "sequence": sequence,
        "summary": (
            f"Your {level}-level learning roadmap contains {len(topics)} topics. "
            "Topics are ordered using your quiz performance."
        ),
        "provider": "rule_based_personalization",
        "model": "learner_performance",
        "is_demo": False,
        "level": level,
        "adaptive": payload.adaptive,
    }
@app.post("/api/audio-script")
def generate_audio_script(payload: dict):
    try:
        topic = payload.get("topic", "Machine Learning")
        level = payload.get("level", "beginner")
        adaptive = payload.get("adaptive", False)

        if not isinstance(topic, str) or not topic.strip():
            raise HTTPException(
                status_code=400,
                detail="Topic cannot be empty."
            )

        result = tutor_with_meta(
            message=(
                f"Create a spoken audio lesson explaining {topic}. "
                "Use a natural conversational teaching style. "
                "Start with an intuitive introduction, explain the "
                "important concepts step by step, give a simple "
                "real-world example, and finish with a short recap. "
                "Avoid tables, complex formatting and unnecessary "
                "mathematical notation. Make the explanation suitable "
                "for listening rather than reading."
            ),
            level=level,
            preference="audio",
        )

        return {
            "script": result["answer"],
            "provider": result["provider"],
            "model": result["model"],
            "source": result["source"],
            "is_demo": result["is_demo"],
            "fallback_reason": result["fallback_reason"],
            "topic": topic,
            "level": level,
            "adaptive": adaptive,
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Audio lesson generation failed: {exc}"
        )


@app.post("/api/quiz")
def generate_quiz(
    payload: QuizRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    learner_profile = None
    selected_level = payload.level
    context = ""

    if current_user:
        learner_profile = _get_learner_profile(db, current_user.id)

        if payload.adaptive:
            selected_level = resolve_adaptive_difficulty(
                learner_profile["topic_averages"],
                topic=payload.topic,
                default_level=payload.level,
            )

        context = str(learner_profile.get("recommendation", ""))

    quiz_result = quiz(
        payload.topic,
        selected_level,
        payload.count,
        learner_profile=learner_profile,
        context=context,
    )

    questions = (
        quiz_result.get("questions", [])
        if isinstance(quiz_result, dict)
        else quiz_result
    )

    quiz_id = str(uuid.uuid4())

    db_quiz = Quiz(
        quiz_id=quiz_id,
        user_id=current_user.id if current_user else None,
        topic=payload.topic,
        level=selected_level,
        questions_json=json.dumps(questions),
    )

    db.add(db_quiz)
    db.commit()

    public_questions = [
        {
            key: value
            for key, value in question.items()
            if key not in ("answer", "correct_answer", "is_correct")
        }
        for question in questions
    ]

    return {
        "quiz_id": quiz_id,
        "topic": payload.topic,
        "level": selected_level,
        "adaptive": payload.adaptive,
        "questions": public_questions,
    }



@app.post("/api/quiz/evaluate")
def evaluate_generated_quiz(
    payload: QuizEvaluateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    saved_quiz = (
        db.query(Quiz)
        .filter(Quiz.quiz_id == payload.quiz_id)
        .first()
    )

    if not saved_quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    # Prevent another user from evaluating an assigned quiz.
    if saved_quiz.user_id is not None and saved_quiz.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You cannot evaluate this quiz")

    questions = json.loads(saved_quiz.questions_json)
    answers = (
        payload.answers
        if payload.answers is not None
        else payload.user_answers
    )

    result = evaluate_quiz(questions, answers)

    score = result["correct_answers"]
    total = result["total_questions"]
    percentage = result["percentage_score"]

    recommended = recommend_difficulty(percentage).lower()

    if payload.save_progress:
        db.add(
            QuizAttempt(
                user_id=current_user.id,
                topic=saved_quiz.topic,
                score=score,
                total=total,
                preference=payload.preference,
            )
        )
        db.commit()

    # Generate personalized feedback for this quiz.
    learning_feedback = generate_learning_feedback(
        saved_quiz.topic,
        percentage,
    )

    # Retrieve updated learner performance.
    learner_profile = _get_learner_profile(
        db,
        current_user.id,
    )

    weak_topics = learner_profile["analysis"]["weak_topics"]
    next_topic = learner_profile["recommendation"]

    return {
        **result,
        "score": score,
        "total_questions": total,
        "percentage": percentage,
        "recommended_difficulty": recommended,
        "learning_feedback": learning_feedback,
        "weak_topics": weak_topics,
        "next_topic_recommendation": next_topic,
    }

@app.post(
    "/api/auth/register",
    status_code=status.HTTP_201_CREATED,
    response_model=RegisterResponse,
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    db.refresh(user)
    return RegisterResponse(user=UserResponse.model_validate(user))


@app.post("/api/auth/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == payload.email).first()

    if (
        not user
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    create_user_session(db, user, response)
    return AuthResponse(
        authenticated=True,
        user=UserResponse.model_validate(user),
    )


@app.get("/api/auth/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@app.post("/api/auth/logout", response_model=LogoutResponse)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    revoke_user_session(request, response, db)
    return LogoutResponse(logged_out=True)


@app.post("/api/progress")
def save_progress(
    payload: ProgressRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.score > payload.total:
        raise HTTPException(
            status_code=400,
            detail="Score cannot exceed total",
        )

    db.add(
        QuizAttempt(
            user_id=current_user.id,
            topic=payload.topic,
            score=payload.score,
            total=payload.total,
            preference=payload.preference,
        )
    )
    db.commit()

    return {"saved": True}


@app.get("/api/progress")
def get_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total_attempts, avg_percentage = (
        db.query(
            func.count(QuizAttempt.id),
            func.avg(
                QuizAttempt.score * 100.0 / QuizAttempt.total
            ),
        )
        .filter(QuizAttempt.user_id == current_user.id)
        .one()
    )

    rows = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == current_user.id)
        .order_by(
            QuizAttempt.created_at.desc(),
            QuizAttempt.id.desc(),
        )
        .limit(100)
        .all()
    )

    attempts = [
        {
            "id": r.id,
            "topic": r.topic,
            "score": r.score,
            "total": r.total,
            "percentage": (
                round(100 * r.score / r.total)
                if r.total
                else 0
            ),
            "preference": r.preference,
            "created_at": (
                r.created_at.isoformat()
                if r.created_at
                else None
            ),
        }
        for r in rows
    ]

    return {
        "attempts": attempts,
        "total_attempts": int(total_attempts or 0),
        "average_score": (
            round(avg_percentage)
            if avg_percentage is not None
            else 0
        ),
    }


@app.post("/api/feedback")
def feedback(
    payload: FeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db.add(
        Feedback(
            user_id=current_user.id,
            topic=payload.topic,
            rating=payload.rating,
            preference=payload.preference,
        )
    )
    db.commit()

    return {"saved": True}



@app.get("/api/recommendations")
def recommendations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Build the learner's topic-wise performance profile.
    learner_profile = _get_learner_profile(
        db,
        current_user.id,
    )

    topic_averages = learner_profile["topic_averages"]
    analysis = learner_profile["analysis"]
    next_topic = learner_profile["recommendation"]

    # Preserve the existing frontend's recommendations string list.
    if not topic_averages:
        recommendation_list = [
            "Introduction to Machine Learning",
            "Linear Regression",
            "Model Evaluation",
        ]
    else:
        sorted_topics = sorted(
            topic_averages.items(),
            key=lambda item: (item[1], item[0].lower()),
        )

        recommendation_list = [
            f"Revise {topic} — average {round(score)}%"
            for topic, score in sorted_topics[:3]
        ]

    return {
        "recommendations": recommendation_list,
        "weak_topics": analysis["weak_topics"],
        "average_topics": analysis["average_topics"],
        "strong_topics": analysis["strong_topics"],
        "topic_analysis": analysis["classifications"],
        "overall_average": analysis["summary"]["overall_average"],
        "recommended_topic": next_topic["recommended_topic"],
        "recommended_difficulty": next_topic["recommended_difficulty"],
        "recommendation_reason": next_topic["reason"],
        "recommendation_details": next_topic["recommendations"],
        "all_topics_strong": next_topic["all_topics_strong"],
    }

@app.get("/api/analysis")
def get_analysis(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    if not current_user:
        return {
            "overall_performance": "No quiz data yet",
            "weak_topics": [],
            "average_topics": [],
            "strong_topics": [],
            "next_recommended_topic": "Introduction to Machine Learning",
            "learning_feedback": {
                "summary": "Take quizzes to receive personalized learning insights."
            },
            "improvement_suggestions": [
                "Start with introductory Machine Learning topics.",
                "Complete quizzes to track your progress.",
                "Practise regularly to improve your mastery."
            ],
            "preferred_format": "text",
            "classifications": {},
        }

    profile = _get_learner_profile(db, current_user.id)
    scores = profile["topic_averages"]
    result = profile["analysis"]
    recommendation = profile["recommendation"]

    overall = result["summary"]["overall_average"]
    next_topic = (
        recommendation.get("topic")
        if isinstance(recommendation, dict)
        else recommendation
    ) or "Introduction to Machine Learning"

    latest_attempt = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.created_at.desc())
        .first()
    )

    preferred_format = (
        latest_attempt.preference
        if latest_attempt and latest_attempt.preference
        else "text"
    )

    suggestions = []
    if result["weak_topics"]:
        suggestions.append(
            f"Revise {result['weak_topics'][0]} before moving to advanced topics."
        )
    if result["average_topics"]:
        suggestions.append(
            f"Practise more questions on {result['average_topics'][0]}."
        )
    if result["strong_topics"]:
        suggestions.append(
            "Continue applying your strong concepts through practical exercises."
        )
    if not scores:
        suggestions = [
            "Start with introductory Machine Learning topics.",
            "Complete quizzes to identify your strengths and weaknesses.",
            "Practise regularly to improve your mastery.",
        ]

    feedback_summary = (
        f"Your overall quiz performance is {overall}%. "
        f"Your next recommended topic is {next_topic}."
        if scores
        else "Complete quizzes to receive personalized learning feedback."
    )

    return {
        "overall_performance": f"{overall}%",
        "weak_topics": result["weak_topics"],
        "average_topics": result["average_topics"],
        "strong_topics": result["strong_topics"],
        "next_recommended_topic": next_topic,
        "learning_feedback": {"summary": feedback_summary},
        "improvement_suggestions": suggestions,
        "preferred_format": preferred_format,
        "classifications": result["classifications"],
    }


@app.get("/api/ml/metrics")
def get_ml_metrics():
    try:
        bundle = get_model_bundle()
        return bundle["metrics"]
    except Exception as exc:
        logger.exception("Unable to load ML metrics")
        raise HTTPException(
            status_code=500,
            detail=f"Unable to load ML metrics: {exc}",
        )


@app.post("/api/ml/predict")
def predict_learner_mastery(payload: MLPredictRequest):
    try:
        result = predict_mastery(
            avg_score=payload.avg_score,
            attempts_count=payload.attempts_count,
            study_hours=payload.study_hours,
            quiz_accuracy=payload.quiz_accuracy,
        )
        return result
    except Exception as exc:
        logger.exception("ML prediction failed")
        raise HTTPException(
            status_code=500,
            detail=f"ML prediction failed: {exc}",
        )

