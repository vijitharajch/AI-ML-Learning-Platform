from sqlalchemy import CheckConstraint, Column, DateTime, Integer, String
from sqlalchemy.sql import func
from .database import Base


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    __table_args__ = (
        CheckConstraint("score >= 0", name="ck_quiz_attempts_score_non_negative"),
        CheckConstraint("total > 0", name="ck_quiz_attempts_total_positive"),
        CheckConstraint("score <= total", name="ck_quiz_attempts_score_lte_total"),
    )

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String(120), nullable=False, index=True)
    score = Column(Integer, nullable=False)
    total = Column(Integer, nullable=False)
    preference = Column(String(30), default="text")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return (
            f"<QuizAttempt(id={self.id}, topic={self.topic!r}, "
            f"score={self.score}, total={self.total})>"
        )


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_feedback_rating_range"),
    )

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String(120), nullable=False, index=True)
    rating = Column(Integer, nullable=False)
    preference = Column(String(30), default="text")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return (
            f"<Feedback(id={self.id}, topic={self.topic!r}, "
            f"rating={self.rating})>"
        )
