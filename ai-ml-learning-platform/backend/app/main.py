
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from .ai import ai_provider, is_ai_configured, quiz, tutor
from .auth import (
    create_user_session,
    get_current_user,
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
from .models import Feedback, QuizAttempt, User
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
        context = retriever.search(payload.message)
        return {
            "answer": tutor(
                payload.message,
                payload.level,
                payload.preference,
                context,
                payload.history,
            ),
            "used_retrieval": bool(context),
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"AI request failed: {exc}",
        )


@app.post("/api/quiz")
def create_quiz(payload: QuizRequest):
    try:
        return quiz(payload.topic, payload.level, payload.count)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Quiz generation failed: {exc}",
        )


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
    rows = (
        db.query(
            QuizAttempt.topic,
            func.avg(
                QuizAttempt.score * 100.0 / QuizAttempt.total
            ).label("avg"),
        )
        .filter(QuizAttempt.user_id == current_user.id)
        .group_by(QuizAttempt.topic)
        .all()
    )

    if not rows:
        return {
            "recommendations": [
                "Introduction to Machine Learning",
                "Linear Regression",
                "Model Evaluation",
            ]
        }

    return {
        "recommendations": [
            f"Revise {r.topic} — average {round(r.avg)}%"
            for r in sorted(
                rows,
                key=lambda x: (x.avg, x.topic),
            )[:3]
        ]
    }
