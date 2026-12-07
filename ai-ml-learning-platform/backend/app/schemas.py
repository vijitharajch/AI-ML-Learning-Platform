from pydantic import BaseModel, Field
from typing import List

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    level: str = "beginner"
    preference: str = "text"
    history: List[dict] = []

class QuizRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=120)
    level: str = "beginner"
    count: int = Field(default=5, ge=3, le=10)

class ProgressRequest(BaseModel):
    topic: str
    score: int = Field(ge=0)
    total: int = Field(gt=0)
    preference: str = "text"

class FeedbackRequest(BaseModel):
    topic: str
    rating: int = Field(ge=1, le=5)
    preference: str = "text"
