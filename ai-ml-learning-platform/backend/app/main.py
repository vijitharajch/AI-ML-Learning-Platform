import os
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from .database import SessionLocal, get_db, init_db, seed_sample_data
from .models import QuizAttempt, Feedback
from .schemas import ChatRequest, QuizRequest, ProgressRequest, FeedbackRequest
from .ai import tutor, quiz
from .rag import Retriever


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if os.getenv("AUTO_SEED_DB", "true").lower() == "true":
        db = SessionLocal()
        try:
            seed_sample_data(db)
        finally:
            db.close()
    yield


app=FastAPI(title="LearnML API", version="1.0.0", lifespan=lifespan)
origins=[x.strip() for x in os.getenv("FRONTEND_ORIGINS","http://localhost:5173").split(",")]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
retriever=Retriever()

@app.get("/")
def root(): return {"name":"LearnML API","docs":"/docs"}

@app.get("/api/health")
def health(): return {"status":"ok","ai_configured":bool(os.getenv("OPENAI_API_KEY")),"rag_enabled":retriever.collection is not None}

@app.get("/api/topics")
def topics():
    return {"topics":["Introduction to Machine Learning","Linear Regression","Logistic Regression","Decision Trees","Random Forest","K-Nearest Neighbors","Support Vector Machines","K-Means Clustering","Neural Networks","Model Evaluation","Overfitting and Regularization"]}

@app.post("/api/chat")
def chat(payload:ChatRequest):
    try:
        context=retriever.search(payload.message)
        return {"answer":tutor(payload.message,payload.level,payload.preference,context,payload.history),"used_retrieval":bool(context)}
    except Exception as exc: raise HTTPException(status_code=502,detail=f"AI request failed: {exc}")

@app.post("/api/quiz")
def create_quiz(payload:QuizRequest):
    try: return quiz(payload.topic,payload.level,payload.count)
    except Exception as exc: raise HTTPException(status_code=502,detail=f"Quiz generation failed: {exc}")

@app.post("/api/progress")
def save_progress(payload:ProgressRequest,db:Session=Depends(get_db)):
    if payload.score>payload.total: raise HTTPException(status_code=400,detail="Score cannot exceed total")
    db.add(QuizAttempt(topic=payload.topic,score=payload.score,total=payload.total,preference=payload.preference)); db.commit()
    return {"saved":True}

@app.get("/api/progress")
def get_progress(db:Session=Depends(get_db)):
    rows=db.query(QuizAttempt).order_by(QuizAttempt.created_at.desc(), QuizAttempt.id.desc()).limit(100).all()
    attempts=[{"id":r.id,"topic":r.topic,"score":r.score,"total":r.total,"percentage":round(100*r.score/r.total),"preference":r.preference,"created_at":r.created_at.isoformat() if r.created_at else None} for r in rows]
    return {"attempts":attempts,"total_attempts":len(attempts),"average_score":round(sum(a["percentage"] for a in attempts)/len(attempts)) if attempts else 0}

@app.post("/api/feedback")
def feedback(payload:FeedbackRequest,db:Session=Depends(get_db)):
    db.add(Feedback(topic=payload.topic,rating=payload.rating,preference=payload.preference)); db.commit()
    return {"saved":True}

@app.get("/api/recommendations")
def recommendations(db:Session=Depends(get_db)):
    rows=db.query(QuizAttempt.topic,func.avg(QuizAttempt.score*100.0/QuizAttempt.total).label("avg")).group_by(QuizAttempt.topic).all()
    if not rows: return {"recommendations":["Introduction to Machine Learning","Linear Regression","Model Evaluation"]}
    return {"recommendations":[f"Revise {r.topic} — average {round(r.avg)}%" for r in sorted(rows,key=lambda x:x.avg)[:3]]}
