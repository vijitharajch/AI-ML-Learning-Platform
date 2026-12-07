from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from .database import Base

class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id = Column(Integer, primary_key=True)
    topic = Column(String(120), nullable=False)
    score = Column(Integer, nullable=False)
    total = Column(Integer, nullable=False)
    preference = Column(String(30), default="text")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Feedback(Base):
    __tablename__ = "feedback"
    id = Column(Integer, primary_key=True)
    topic = Column(String(120), nullable=False)
    rating = Column(Integer, nullable=False)
    preference = Column(String(30), default="text")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
