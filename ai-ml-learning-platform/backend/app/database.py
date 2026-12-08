
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

DEFAULT_DB_PATH = BACKEND_DIR / "learning_platform.db"
DEFAULT_DATABASE_URL = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"

URL = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL).strip() or DEFAULT_DATABASE_URL
if URL.startswith("postgres://"):
    URL = URL.replace("postgres://", "postgresql://", 1)

IS_SQLITE = URL.startswith("sqlite")
if not (IS_SQLITE or URL.startswith("postgresql://") or URL.startswith("postgresql+")):
    raise ValueError(
        "Unsupported DATABASE_URL. Use sqlite:///... or postgresql://..."
    )

engine_kwargs = {"connect_args": {"check_same_thread": False}} if IS_SQLITE else {"pool_pre_ping": True}
engine = create_engine(URL, **engine_kwargs)


def enable_sqlite_foreign_keys(target_engine) -> None:
    """Ensure SQLite enforces foreign key constraints on every connection."""
    if target_engine.dialect.name != "sqlite":
        return

    @event.listens_for(target_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


enable_sqlite_foreign_keys(engine)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def ensure_schema(target_engine=engine):
    """Create missing tables and safely add user_id columns."""
    Base.metadata.create_all(bind=target_engine)
    inspector = inspect(target_engine)

    with target_engine.begin() as conn:
        for table_name in ("quiz_attempts", "feedback"):
            if table_name not in inspector.get_table_names():
                continue

            columns = {
                col["name"] for col in inspector.get_columns(table_name)
            }

            if "user_id" not in columns:
                conn.execute(
                    text(
                        f"ALTER TABLE {table_name} "
                        "ADD COLUMN user_id INTEGER REFERENCES users(id)"
                    )
                )
                conn.execute(
                    text(
                        f"CREATE INDEX IF NOT EXISTS ix_{table_name}_user_id "
                        f"ON {table_name} (user_id)"
                    )
                )


def get_db():
    """Yield a database session per request and ensure rollback/cleanup."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db(bind_engine=None) -> None:
    """Create all ORM tables if they do not already exist."""
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=bind_engine or engine)


SAMPLE_QUIZ_ATTEMPTS = (
    ("Introduction to Machine Learning", 4, 5, "text"),
    ("Linear Regression", 3, 5, "code"),
    ("Model Evaluation", 5, 5, "visual"),
)

SAMPLE_FEEDBACK = (
    ("Introduction to Machine Learning", 5, "text"),
    ("Linear Regression", 4, "code"),
)


def seed_sample_data(db: Session) -> dict:
    """Insert initial sample records idempotently without duplicating existing rows."""
    from .models import Feedback, QuizAttempt

    attempts_added = 0
    feedback_added = 0

    if db.query(QuizAttempt.id).first() is None:
        for topic, score, total, preference in SAMPLE_QUIZ_ATTEMPTS:
            db.add(
                QuizAttempt(
                    topic=topic,
                    score=score,
                    total=total,
                    preference=preference,
                )
            )
            attempts_added += 1

    if db.query(Feedback.id).first() is None:
        for topic, rating, preference in SAMPLE_FEEDBACK:
            db.add(
                Feedback(
                    topic=topic,
                    rating=rating,
                    preference=preference,
                )
            )
            feedback_added += 1

    if attempts_added or feedback_added:
        db.commit()

    return {
        "quiz_attempts_added": attempts_added,
        "feedback_added": feedback_added,
    }
