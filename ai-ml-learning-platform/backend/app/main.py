import json
import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from .ai import ai_provider, generate_mermaid_diagram, is_ai_configured, quiz, tutor as _default_tutor, tutor_with_meta
tutor = _default_tutor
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
from .ml_model import get_model_bundle, predict_mastery
from .models import Feedback, Quiz, QuizAttempt, User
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
from .schemas import (
    AuthResponse,
    ChatRequest,
    DiagramRequest,
    FeedbackRequest,
    LoginRequest,
    LogoutResponse,
    MLPredictRequest,
    ProgressRequest,
    QuizEvaluateRequest,
    QuizRequest,
    RegisterRequest,
    RegisterResponse,
    UserResponse,
)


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


def _build_learner_profile(db: Session, user_id: int) -> dict:
    """Aggregate quiz attempts and feedback into a learner profile dictionary."""
    attempt_rows = (
        db.query(
            QuizAttempt.topic,
            func.avg(QuizAttempt.score * 100.0 / QuizAttempt.total).label("avg"),
        )
        .filter(QuizAttempt.user_id == user_id)
        .group_by(QuizAttempt.topic)
        .all()
    )
    topic_averages = {
        row.topic: round(float(row.avg), 2)
        for row in attempt_rows
        if row.avg is not None
    }
    weak_info = identify_weak_topics(topic_averages)

    feedback_rows = (
        db.query(Feedback)
        .filter(Feedback.user_id == user_id)
        .order_by(Feedback.id.desc())
        .all()
    )
    low_rated_topics = []
    pref_scores: dict[str, list[int]] = {}
    for fb in feedback_rows:
        if fb.rating <= 2 and fb.topic not in low_rated_topics:
            low_rated_topics.append(fb.topic)
        if fb.preference:
            pref_scores.setdefault(fb.preference, []).append(fb.rating)

    preferred_format = None
    if pref_scores:
        preferred_format = max(
            pref_scores.items(),
            key=lambda item: sum(item[1]) / len(item[1]),
        )[0]

    total_attempts = (
        db.query(func.count(QuizAttempt.id))
        .filter(QuizAttempt.user_id == user_id)
        .scalar()
        or 0
    )

    return {
        "topic_averages": topic_averages,
        "weak_topics": weak_info["weak_topics"],
        "average_topics": weak_info["average_topics"],
        "strong_topics": weak_info["strong_topics"],
        "overall_average": weak_info["summary"]["overall_average"] if topic_averages else None,
        "total_attempts": int(total_attempts),
        "preferred_format": preferred_format,
        "low_rated_topics": low_rated_topics,
    }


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
if "https://ai-ml-learning-platform-seven.vercel.app" not in origins and "*" not in origins:
    origins = [*origins, "https://ai-ml-learning-platform-seven.vercel.app"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"^https://ai-ml-learning-platform(-[a-z0-9-]+)?\.vercel\.app$",
    allow_credentials="*" not in origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

retriever = Retriever()


@app.get("/")
def root():
    return {"name": "LearnML API", "docs": "/docs"}


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "ai_configured": is_ai_configured(),
        "ai_provider": ai_provider(),
        "rag_enabled": retriever.collection is not None,
    }


@app.get("/api/topics")
def topics():
    return {"topics": list(CURRICULUM_TOPICS)}


@app.post("/api/chat")
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    try:
        context = retriever.search(payload.message)
        learner_profile = (
            _build_learner_profile(db, current_user.id)
            if current_user is not None
            else None
        )
        effective_level = payload.level
        adaptive_applied = False
        if payload.adaptive and learner_profile and learner_profile["topic_averages"]:
            effective_level = resolve_adaptive_difficulty(
                learner_profile["topic_averages"],
                default_level=payload.level,
            )
            adaptive_applied = True

        if tutor is _default_tutor:
            tutor_res = tutor_with_meta(
                payload.message,
                effective_level,
                payload.preference,
                context,
                payload.history,
                learner_profile=learner_profile,
            )
        else:
            answer = tutor(
                payload.message,
                effective_level,
                payload.preference,
                context,
                payload.history,
                learner_profile=learner_profile,
            )
            tutor_res = {
                "answer": answer,
                "source": ai_provider(),
                "provider": ai_provider(),
                "model": None,
                "is_demo": ai_provider() == "demo",
                "fallback_reason": None,
            }
        return {
            "answer": tutor_res["answer"],
            "used_retrieval": bool(context),
            "level": effective_level,
            "adaptive_applied": adaptive_applied,
            "source": tutor_res["source"],
            "provider": tutor_res["provider"],
            "model": tutor_res["model"],
            "is_demo": tutor_res["is_demo"],
            "fallback_reason": tutor_res["fallback_reason"],
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"AI request failed: {exc}",
        )


@app.post("/api/diagram")
def create_diagram(
    payload: DiagramRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    learner_profile = (
        _build_learner_profile(db, current_user.id)
        if current_user is not None
        else None
    )
    effective_level = payload.level
    adaptive_applied = False
    if payload.adaptive and learner_profile and learner_profile["topic_averages"]:
        effective_level = resolve_adaptive_difficulty(
            learner_profile["topic_averages"],
            topic=payload.topic,
            default_level=payload.level,
        )
        adaptive_applied = True

    result = generate_mermaid_diagram(payload.topic, effective_level)
    return {
        **result,
        "adaptive_applied": adaptive_applied,
    }


@app.post("/api/audio-script")
def create_audio_script(
    payload: DiagramRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    try:
        context = retriever.search(payload.topic)
        learner_profile = (
            _build_learner_profile(db, current_user.id)
            if current_user is not None
            else None
        )
        effective_level = payload.level
        if payload.adaptive and learner_profile and learner_profile["topic_averages"]:
            effective_level = resolve_adaptive_difficulty(
                learner_profile["topic_averages"],
                topic=payload.topic,
                default_level=payload.level,
            )
        script_res = tutor_with_meta(
            f"Give a concise, spoken audio-friendly explanation of {payload.topic}.",
            effective_level,
            "audio",
            context,
            [],
            learner_profile=learner_profile,
        )
        return {
            "topic": payload.topic,
            "level": effective_level,
            "script": script_res["answer"],
            "used_retrieval": bool(context),
            "source": script_res["source"],
            "is_demo": script_res["is_demo"],
            "fallback_reason": script_res["fallback_reason"],
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Audio script generation failed: {exc}")


@app.post("/api/quiz")
def generate_quiz(
    payload: QuizRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    learner_profile = (
        _build_learner_profile(db, current_user.id)
        if current_user is not None
        else None
    )
    effective_level = payload.level
    adaptive_applied = False
    recommended_difficulty = payload.level

    if learner_profile and learner_profile["topic_averages"]:
        recommended_difficulty = resolve_adaptive_difficulty(
            learner_profile["topic_averages"],
            topic=payload.topic,
            default_level=payload.level,
        )
        if payload.adaptive:
            effective_level = recommended_difficulty
            adaptive_applied = True
    elif payload.adaptive:
        adaptive_applied = True

    context = retriever.search(payload.topic)
    try:
        quiz_result = quiz(
            payload.topic,
            effective_level,
            payload.count,
            learner_profile=learner_profile,
            context=context,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Quiz generation failed: {exc}",
        )

    questions = (
        quiz_result.get("questions", [])
        if isinstance(quiz_result, dict)
        else quiz_result
    )

    quiz_id = str(uuid.uuid4())
    db_quiz = Quiz(
        quiz_id=quiz_id,
        user_id=current_user.id if current_user is not None else None,
        topic=payload.topic,
        level=effective_level,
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
        "level": effective_level,
        "adaptive_applied": adaptive_applied,
        "recommended_difficulty": recommended_difficulty,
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

    questions = json.loads(saved_quiz.questions_json)
    answers = payload.answers if payload.answers is not None else payload.user_answers

    result = evaluate_quiz(questions, answers)
    score = result["correct_answers"]
    total = result["total_questions"]
    percentage = result["percentage_score"]

    recommended = recommend_difficulty(percentage)
    if isinstance(recommended, str):
        recommended = recommended.lower()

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

    learning_feedback = generate_learning_feedback(saved_quiz.topic, percentage)

    return {
        **result,
        "quiz_id": payload.quiz_id,
        "topic": saved_quiz.topic,
        "score": score,
        "total_questions": total,
        "percentage": percentage,
        "recommended_difficulty": recommended,
        "learning_feedback": learning_feedback,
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


@app.get("/api/analysis")
def analysis(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = _build_learner_profile(db, current_user.id)
    topic_averages = profile["topic_averages"]
    has_data = bool(topic_averages)
    weak_info = identify_weak_topics(topic_averages)
    rec_info = recommend_next_topic(topic_averages)

    overall_avg = weak_info["summary"]["overall_average"] if has_data else 0.0
    if not has_data:
        overall_perf = "Beginner"
    elif overall_avg >= 80.0:
        overall_perf = "Strong"
    elif overall_avg >= 60.0:
        overall_perf = "Average"
    else:
        overall_perf = "Weak"

    focus_topic = rec_info["recommended_topic"]
    focus_score = topic_averages.get(focus_topic, overall_avg) if has_data else 0.0
    learning_feedback = generate_learning_feedback(focus_topic, focus_score)

    return {
        "has_data": has_data,
        "total_attempts": profile["total_attempts"],
        "overall_average": overall_avg,
        "overall_performance": overall_perf,
        "recommended_difficulty": (
            resolve_adaptive_difficulty(topic_averages)
            if has_data
            else "beginner"
        ),
        "next_recommended_topic": focus_topic,
        "weak_topics": weak_info["weak_topics"],
        "average_topics": weak_info["average_topics"],
        "strong_topics": weak_info["strong_topics"],
        "classifications": weak_info["classifications"],
        "preferred_format": profile["preferred_format"],
        "learning_feedback": learning_feedback,
        "improvement_suggestions": learning_feedback["next_learning_steps"],
    }


@app.get("/api/recommendations")
def recommendations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = _build_learner_profile(db, current_user.id)
    topic_averages = profile["topic_averages"]

    if not topic_averages:
        starter = [
            "Introduction to Machine Learning",
            "Linear Regression",
            "Model Evaluation",
        ]
        return {
            "recommendations": starter,
            "recommended_topic": starter[0],
            "priority": "starter",
            "recommended_difficulty": "beginner",
            "all_topics_strong": False,
            "reason": f"No quiz attempts recorded yet. Start with {starter[0]} to build core ML fundamentals.",
        }

    rec_info = recommend_next_topic(topic_averages)
    ordered_topics = sorted(
        topic_averages.items(),
        key=lambda item: (item[1], item[0]),
    )
    items = [
        f"Revise {topic} — average {round(avg)}%"
        for topic, avg in ordered_topics[:3]
    ]
    if rec_info["all_topics_strong"]:
        items = [f"Explore next: {rec_info['recommended_topic']}"] + items[:2]

    return {
        "recommendations": items,
        "recommended_topic": rec_info["recommended_topic"],
        "priority": rec_info["priority"],
        "recommended_difficulty": rec_info["recommended_difficulty"].lower(),
        "all_topics_strong": rec_info["all_topics_strong"],
        "reason": rec_info["reason"],
    }


_METRICS_STATE = {
    "requests_total": {},
    "duration_seconds_sum": 0.0,
    "duration_seconds_count": 0,
    "ml_predictions_total": 0,
}


@app.middleware("http")
async def track_prometheus_metrics(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    key = (request.method, request.url.path, str(response.status_code))
    _METRICS_STATE["requests_total"][key] = _METRICS_STATE["requests_total"].get(key, 0) + 1
    _METRICS_STATE["duration_seconds_sum"] += elapsed
    _METRICS_STATE["duration_seconds_count"] += 1
    return response


@app.get("/metrics", response_class=PlainTextResponse)
def prometheus_metrics():
    lines = [
        "# HELP learnml_http_requests_total Total HTTP requests handled by LearnML API",
        "# TYPE learnml_http_requests_total counter",
    ]
    for (method, path, status_code), count in sorted(_METRICS_STATE["requests_total"].items()):
        safe_path = path.replace('"', '\\"')
        lines.append(
            f'learnml_http_requests_total{{method="{method}",path="{safe_path}",status="{status_code}"}} {count}'
        )
    lines.extend([
        "# HELP learnml_http_request_duration_seconds_sum Cumulative HTTP request latency in seconds",
        "# TYPE learnml_http_request_duration_seconds_sum counter",
        f'learnml_http_request_duration_seconds_sum {_METRICS_STATE["duration_seconds_sum"]:.6f}',
        "# HELP learnml_http_request_duration_seconds_count Total timed HTTP requests",
        "# TYPE learnml_http_request_duration_seconds_count counter",
        f'learnml_http_request_duration_seconds_count {_METRICS_STATE["duration_seconds_count"]}',
        "# HELP learnml_ml_predictions_total Total predictions served by the base ML model",
        "# TYPE learnml_ml_predictions_total counter",
        f'learnml_ml_predictions_total {_METRICS_STATE["ml_predictions_total"]}',
    ])
    return PlainTextResponse("\n".join(lines) + "\n", media_type="text/plain; version=0.0.4")


@app.get("/api/ml/metrics")
def ml_metrics():
    bundle = get_model_bundle()
    return bundle["metrics"]


@app.post("/api/ml/predict")
def ml_predict(payload: MLPredictRequest):
    _METRICS_STATE["ml_predictions_total"] += 1
    return predict_mastery(
        avg_score=payload.avg_score,
        attempts_count=payload.attempts_count,
        study_hours=payload.study_hours,
        quiz_accuracy=payload.quiz_accuracy,
    )
