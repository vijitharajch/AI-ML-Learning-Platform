from typing import Any, Dict, List, Literal
from pydantic import BaseModel, Field, field_validator, model_validator

AllowedLevel = Literal["beginner", "intermediate", "advanced"]
AllowedPreference = Literal["text", "code", "visual", "audio"]


def _strip_non_empty(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} must not be empty")
    return cleaned


def _normalize_choice(value: str) -> str:
    return value.strip().lower()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    level: AllowedLevel = "beginner"
    preference: AllowedPreference = "text"
    history: List[Dict[str, Any]] = Field(default_factory=list, max_length=50)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        return _strip_non_empty(value, "message")

    @field_validator("level", "preference", mode="before")
    @classmethod
    def normalize_options(cls, value: str) -> str:
        return _normalize_choice(value) if isinstance(value, str) else value


class QuizRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=120)
    level: AllowedLevel = "beginner"
    count: int = Field(default=5, ge=3, le=10)

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        return _strip_non_empty(value, "topic")

    @field_validator("level", mode="before")
    @classmethod
    def normalize_level(cls, value: str) -> str:
        return _normalize_choice(value) if isinstance(value, str) else value


class ProgressRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=120)
    score: int = Field(ge=0)
    total: int = Field(gt=0)
    preference: AllowedPreference = "text"

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        return _strip_non_empty(value, "topic")

    @field_validator("preference", mode="before")
    @classmethod
    def normalize_preference(cls, value: str) -> str:
        return _normalize_choice(value) if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_score_not_above_total(self) -> "ProgressRequest":
        if self.score > self.total:
            raise ValueError("Score cannot exceed total")
        return self


class FeedbackRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=120)
    rating: int = Field(ge=1, le=5)
    preference: AllowedPreference = "text"

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        return _strip_non_empty(value, "topic")

    @field_validator("preference", mode="before")
    @classmethod
    def normalize_preference(cls, value: str) -> str:
        return _normalize_choice(value) if isinstance(value, str) else value
