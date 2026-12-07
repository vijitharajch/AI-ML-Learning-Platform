import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlalchemy.orm import Session

from .ai import ai_provider, is_ai_configured, quiz, tutor
from .database import Base, engine, get_db
from .models import Feedback, QuizAttempt
from .rag import Retriever
from .schemas import ChatRequest, FeedbackRequest, ProgressRequest, QuizRequest


def _parse_origins(raw_origins: str | None) -> list[str]:
    raw = raw_origins if raw_origins and raw_origins.strip() else "http://localhost:5173,http://127.0.0.1:5173"
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


Base.metadata.create_all(bind=engine)
app = FastAPI(title="LearnML API", version="1.0.0")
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
        raise HTTPException(status_code=502, detail=f"AI request failed: {exc}")


@app.post("/api/quiz")
def create_quiz(payload: QuizRequest):
    try:
        return quiz(payload.topic, payload.level, payload.count)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Quiz generation failed: {exc}")


@app.post("/api/progress")
def save_progress(payload: ProgressRequest, db: Session = Depends(get_db)):
    if payload.score > payload.total:
        raise HTTPException(status_code=400, detail="Score cannot exceed total")
    db.add(
        QuizAttempt(
            topic=payload.topic,
            score=payload.score,
            total=payload.total,
            preference=payload.preference,
        )
    )
    db.commit()
    return {"saved": True}


@app.get("/api/progress")
def get_progress(db: Session = Depends(get_db)):
    total_attempts, avg_percentage = db.query(
        func.count(QuizAttempt.id),
        func.avg(QuizAttempt.score * 100.0 / QuizAttempt.total),
    ).one()

    rows = (
        db.query(QuizAttempt)
        .order_by(QuizAttempt.created_at.desc(), QuizAttempt.id.desc())
        .limit(100)
        .all()
    )
    attempts = [
        {
            "id": r.id,
            "topic": r.topic,
            "score": r.score,
            "total": r.total,
            "percentage": round(100 * r.score / r.total) if r.total else 0,
            "preference": r.preference,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
    return {
        "attempts": attempts,
        "total_attempts": int(total_attempts or 0),
        "average_score": round(avg_percentage) if avg_percentage is not None else 0,
    }


@app.post("/api/feedback")
def feedback(payload: FeedbackRequest, db: Session = Depends(get_db)):
    db.add(
        Feedback(
            topic=payload.topic,
            rating=payload.rating,
            preference=payload.preference,
        )
    )
    db.commit()
    return {"saved": True}


@app.get("/api/recommendations")
def recommendations(db: Session = Depends(get_db)):
    rows = (
        db.query(
            QuizAttempt.topic,
            func.avg(QuizAttempt.score * 100.0 / QuizAttempt.total).label("avg"),
        )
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
            for r in sorted(rows, key=lambda x: (x.avg, x.topic))[:3]
        ]
    }
