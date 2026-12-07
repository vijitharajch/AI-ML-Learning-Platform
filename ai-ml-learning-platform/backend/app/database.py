import os
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

URL = os.getenv("DATABASE_URL", "sqlite:///./learning_platform.db")
engine = create_engine(URL, connect_args={"check_same_thread": False} if URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def ensure_schema(target_engine=engine):
    """Create missing tables and safely add user_id columns without overwriting existing records."""
    Base.metadata.create_all(bind=target_engine)
    inspector = inspect(target_engine)
    with target_engine.begin() as conn:
        for table_name in ("quiz_attempts", "feedback"):
            if table_name not in inspector.get_table_names():
                continue
            columns = {col["name"] for col in inspector.get_columns(table_name)}
            if "user_id" not in columns:
                conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN user_id INTEGER REFERENCES users(id)"))
                conn.execute(text(f"CREATE INDEX IF NOT EXISTS ix_{table_name}_user_id ON {table_name} (user_id)"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
