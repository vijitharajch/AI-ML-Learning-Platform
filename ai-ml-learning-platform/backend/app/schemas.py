from pydantic import BaseModel, Field, model_validator
from typing import Any, Dict, List, Optional, Union


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    level: Optional[str] = "beginner"
    preference: str = "text"
    history: List[dict] = Field(default_factory=list)
    adaptive: bool = False


class QuizRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=120)
    level: Optional[str] = "beginner"
    count: int = Field(default=5, ge=3, le=10)
    adaptive: bool = False


class QuizEvaluateRequest(BaseModel):
    quiz_id: str = Field(min_length=1, max_length=128)
    answers: Optional[Union[List[Any], Dict[str, Any]]] = None
    user_answers: Optional[Union[List[Any], Dict[str, Any]]] = None
    save_progress: bool = False
    preference: str = "text"

    @model_validator(mode="after")
    def _ensure_answers_present(self):
        if self.answers is None and self.user_answers is None:
            raise ValueError("Either 'answers' or 'user_answers' must be provided.")
        return self


class DiagramRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=120)
    level: Optional[str] = "beginner"
    adaptive: bool = False


class ProgressRequest(BaseModel):
    topic: str
    score: int = Field(ge=0)
    total: int = Field(gt=0)
    preference: str = "text"


class FeedbackRequest(BaseModel):
    topic: str
    rating: int = Field(ge=1, le=5)
    preference: str = "text"
