"""Pytest fixtures for isolated SQLite database and schema testing."""

import atexit
import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Configure isolated temporary SQLite and disable RAG before importing app modules,
# so importing app.main never writes ./learning_platform.db or loads Chroma/HF models.
_BOOTSTRAP_DIR = tempfile.TemporaryDirectory(prefix="learnml_db_test_bootstrap_")
_BOOTSTRAP_DB_PATH = (Path(_BOOTSTRAP_DIR.name) / "bootstrap.db").as_posix()
os.environ["DATABASE_URL"] = f"sqlite:///{_BOOTSTRAP_DB_PATH}"
os.environ["RAG_ENABLED"] = "false"
os.environ["AUTO_SEED_DB"] = "false"

from app.database import (  # noqa: E402
    Base,
    enable_sqlite_foreign_keys,
    engine as app_engine,
    get_db,
)
from app.main import app  # noqa: E402


def _cleanup_bootstrap() -> None:
    app_engine.dispose()
    _BOOTSTRAP_DIR.cleanup()


atexit.register(_cleanup_bootstrap)


@pytest.fixture
def temp_db_path(tmp_path: Path) -> Path:
    """Return a unique temporary SQLite database file path per test."""
    return tmp_path / "test_learning_platform.db"


@pytest.fixture
def db_url(temp_db_path: Path) -> str:
    """Return a SQLAlchemy SQLite connection URL for the temporary database."""
    return f"sqlite:///{temp_db_path.as_posix()}"


@pytest.fixture
def db_engine(db_url: str):
    """Create an isolated SQLite engine and initialize all ORM tables."""
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def session_factory(db_engine):
    """Return a sessionmaker bound to the isolated temporary SQLite engine."""
    return sessionmaker(autocommit=False, autoflush=False, bind=db_engine)


@pytest.fixture
def db_session(session_factory):
    """Yield a clean SQLAlchemy session and close it after the test."""
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(session_factory):
    """Return a FastAPI TestClient wired to the temporary SQLite database."""

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def auth_client(client):
    """Return a TestClient authenticated with a registered user session."""
    client.post(
        "/api/auth/register",
        json={
            "full_name": "DB Test Learner",
            "email": "dbtest@example.com",
            "password": "StrongPassword123!",
        },
    )
    res = client.post(
        "/api/auth/login",
        json={"email": "dbtest@example.com", "password": "StrongPassword123!"},
    )
    assert res.status_code == 200
    return client
