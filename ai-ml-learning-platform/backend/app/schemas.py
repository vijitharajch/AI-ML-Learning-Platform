import re
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import (
    BaseModel, ConfigDict, Field, field_validator, model_validator
)

AllowedLevel = Literal["beginner", "intermediate", "advanced"]
AllowedPreference = Literal["text", "code", "visual", "audio"]
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _strip_non_empty(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} must not be empty")
    return cleaned


def _normalize_choice(value: str) -> str:
    return value.strip().lower()


def _normalize_email(value: str) -> str:
    cleaned = value.strip().lower()
    if not cleaned or len(cleaned) > 255 or not _EMAIL_RE.match(cleaned):
        raise ValueError("Invalid email address")
    return cleaned


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    level: AllowedLevel = "beginner"
    preference: AllowedPreference = "text"
    history: List[Dict[str, Any]] = Field(default_factory=list, max_length=50)
    adaptive: bool = False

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
    adaptive: bool = False

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        return _strip_non_empty(value, "topic")

    @field_validator("level", mode="before")
    @classmethod
    def normalize_level(cls, value: str) -> str:
        return _normalize_choice(value) if isinstance(value, str) else value


class QuizEvaluateRequest(BaseModel):
    quiz_id: str = Field(min_length=1, max_length=128)
    answers: Optional[Union[List[Any], Dict[str, Any]]] = None
    user_answers: Optional[Union[List[Any], Dict[str, Any]]] = None
    save_progress: bool = False
    preference: AllowedPreference = "text"

    @model_validator(mode="after")
    def ensure_answers_present(self):
        if self.answers is None and self.user_answers is None:
            raise ValueError("Either 'answers' or 'user_answers' must be provided.")
        return self


class DiagramRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=120)
    level: AllowedLevel = "beginner"
    adaptive: bool = False

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        return _strip_non_empty(value, "topic")

    @field_validator("level", mode="before")
    @classmethod
    def normalize_level(cls, value: str) -> str:
        return _normalize_choice(value) if isinstance(value, str) else value


class CodeRequest(DiagramRequest):
    pass


class LearningStyleRequest(BaseModel):
    primary_mode: AllowedPreference = "text"
    secondary_mode: AllowedPreference = "code"
    detected_level: AllowedLevel = "beginner"
    scores: Dict[str, int] = Field(default_factory=dict)
    topic: Optional[str] = None
    save_preference: bool = False

    @field_validator("primary_mode", "secondary_mode", "detected_level", mode="before")
    @classmethod
    def normalize_fields(cls, value: str) -> str:
        return _normalize_choice(value) if isinstance(value, str) else value


class RoadmapRequest(BaseModel):
    level: AllowedLevel = "beginner"
    adaptive: bool = True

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


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = _strip_non_empty(value, "full_name")
        if len(cleaned) < 2:
            raise ValueError("full_name must be at least 2 characters")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("password must not be blank")
        return value


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value:
            raise ValueError("password must not be empty")
        return value


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    created_at: Optional[datetime] = None


class RegisterResponse(BaseModel):
    message: str = "Account created successfully"
    user: UserResponse


class AuthResponse(BaseModel):
    authenticated: bool = True
    user: UserResponse


class LogoutResponse(BaseModel):
    logged_out: bool = True


class MLPredictRequest(BaseModel):
    avg_score: float = Field(ge=0.0, le=100.0)
    attempts_count: int = Field(ge=0, le=1000)
    study_hours: float = Field(ge=0.0, le=168.0)
    quiz_accuracy: Optional[float] = Field(default=None, ge=0.0, le=1.0)
