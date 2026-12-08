import atexit
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Isolate module-level startup (DB engine & optional RAG) before importing app.main.
_STARTUP_TMP_DIR = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_STARTUP_TMP_DIR.name) / 'startup.db'}"
os.environ["RAG_ENABLED"] = "false"
os.environ.pop("GROQ_API_KEY", None)
os.environ.pop("OPENAI_API_KEY", None)

from app import ai as ai_module  # noqa: E402
from app import auth as auth_module  # noqa: E402
from app import main as main_module  # noqa: E402
from app.database import Base, engine as startup_engine, ensure_schema, get_db  # noqa: E402
from app.models import Feedback, QuizAttempt, User, UserSession  # noqa: E402


def _cleanup_startup_dir():
    startup_engine.dispose()
    _STARTUP_TMP_DIR.cleanup()


atexit.register(_cleanup_startup_dir)


@pytest.fixture()
def db_session_factory(tmp_path):
    db_file = tmp_path / "test_learning_platform.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield TestingSessionLocal
    finally:
        engine.dispose()


@pytest.fixture()
def client(db_session_factory, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    monkeypatch.delenv("GROQ_BASE_URL", raising=False)
    monkeypatch.setattr(main_module.retriever, "search", lambda _q: "")

    def override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    main_module.app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(main_module.app) as test_client:
            yield test_client
    finally:
        main_module.app.dependency_overrides.clear()


def test_root_and_topics(client):
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert root_res.json() == {"name": "LearnML API", "docs": "/docs"}

    topics_res = client.get("/api/topics")
    assert topics_res.status_code == 200
    topics = topics_res.json()["topics"]
    assert isinstance(topics, list)
    assert "Linear Regression" in topics
    assert "Model Evaluation" in topics


def test_health_providers_and_cors(client, monkeypatch):
    res_demo = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert res_demo.status_code == 200
    assert res_demo.json() == {
        "status": "ok",
        "ai_configured": False,
        "ai_provider": "demo",
        "rag_enabled": False,
    }
    assert res_demo.headers.get("access-control-allow-origin") == "http://localhost:5173"

    res_vercel = client.get(
        "/api/health",
        headers={"Origin": "https://ai-ml-learning-platform-seven.vercel.app"},
    )
    assert res_vercel.status_code == 200
    assert (
        res_vercel.headers.get("access-control-allow-origin")
        == "https://ai-ml-learning-platform-seven.vercel.app"
    )
    assert res_vercel.headers.get("access-control-allow-credentials") == "true"

    monkeypatch.setenv("GROQ_API_KEY", "test-groq-placeholder")
    res_groq = client.get("/api/health")
    assert res_groq.status_code == 200
    assert res_groq.json()["ai_configured"] is True
    assert res_groq.json()["ai_provider"] == "groq"

    monkeypatch.delenv("GROQ_API_KEY")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-placeholder")
    res_openai = client.get("/api/health")
    assert res_openai.status_code == 200
    assert res_openai.json()["ai_configured"] is True
    assert res_openai.json()["ai_provider"] == "openai"


def test_parse_origins_strips_whitespace_and_ignores_empty():
    assert main_module._parse_origins(" http://localhost:5173 , , https://app.example.com ") == [
        "http://localhost:5173",
        "https://app.example.com",
    ]
    assert main_module._parse_origins("") == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


def test_chat_demo_fallback_and_validation(client):
    res = client.post(
        "/api/chat",
        json={
            "message": "  Explain Linear Regression  ",
            "level": " Beginner ",
            "preference": " CODE ",
            "history": [],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert "GROQ_API_KEY" in body["answer"]
    assert "beginner" in body["answer"]
    assert "code" in body["answer"]
    assert body["used_retrieval"] is False

    bad_empty = client.post("/api/chat", json={"message": "   "})
    assert bad_empty.status_code == 422

    bad_level = client.post("/api/chat", json={"message": "Hi", "level": "expert"})
    assert bad_level.status_code == 422

    bad_pref = client.post("/api/chat", json={"message": "Hi", "preference": "video"})
    assert bad_pref.status_code == 422


def test_chat_with_mocked_groq_client_and_rag(client, monkeypatch):
    captured = {}

    class FakeCompletions:
        def create(self, **kwargs):
            captured["create_kwargs"] = kwargs
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Groq tutor reply"))]
            )

    class FakeOpenAI:
        def __init__(self, api_key, base_url=None):
            captured["api_key"] = api_key
            captured["base_url"] = base_url
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setenv("GROQ_API_KEY", "fake-groq-key")
    monkeypatch.setenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    monkeypatch.setattr(ai_module, "OpenAI", FakeOpenAI)
    monkeypatch.setattr(main_module.retriever, "search", lambda _q: "Linear regression fits y_hat = b0 + b1*x.")

    res = client.post(
        "/api/chat",
        json={
            "message": "Explain linear regression",
            "level": "intermediate",
            "preference": "visual",
            "history": [{"role": "user", "content": "Hello"}],
        },
    )
    assert res.status_code == 200
    res_body = res.json()
    assert res_body["answer"] == "Groq tutor reply"
    assert res_body["used_retrieval"] is True
    assert captured["api_key"] == "fake-groq-key"
    assert captured["base_url"] == "https://api.groq.com/openai/v1"
    assert captured["create_kwargs"]["model"] == "llama-3.3-70b-versatile"
    assert any("Retrieved course material:" in m["content"] for m in captured["create_kwargs"]["messages"])


def test_chat_returns_502_on_ai_failure(client, monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("Upstream timeout")

    monkeypatch.setattr(main_module, "tutor", boom)
    res = client.post("/api/chat", json={"message": "What is PCA?"})
    assert res.status_code == 502
    assert "AI request failed" in res.json()["detail"]


def _make_question(idx: int):
    return {
        "question": f"Quiz question {idx}?",
        "options": [f"Opt A{idx}", f"Opt B{idx}", f"Opt C{idx}", f"Opt D{idx}"],
        "answer": idx % 4,
        "explanation": f"Explanation for question {idx}.",
    }


def test_quiz_demo_mocked_groq_and_validation(client, monkeypatch):
    demo_res = client.post(
        "/api/quiz",
        json={"topic": "Decision Trees", "level": "beginner", "count": 4},
    )
    assert demo_res.status_code == 200
    demo_body = demo_res.json()
    assert demo_body["quiz_id"]
    demo_qs = demo_body["questions"]
    assert len(demo_qs) == 4
    assert all(len(q["options"]) == 4 and "answer" not in q for q in demo_qs)

    class FakeCompletions:
        def create(self, **_kwargs):
            payload = {"questions": [_make_question(i) for i in range(1, 6)]}
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
            )

    class FakeOpenAI:
        def __init__(self, api_key, base_url=None):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setenv("GROQ_API_KEY", "fake-groq-key")
    monkeypatch.setattr(ai_module, "OpenAI", FakeOpenAI)

    groq_res = client.post(
        "/api/quiz",
        json={"topic": "Decision Trees", "level": "advanced", "count": 5},
    )
    assert groq_res.status_code == 200
    groq_body = groq_res.json()
    assert groq_body["quiz_id"]
    questions = groq_body["questions"]
    assert len(questions) == 5
    for q in questions:
        assert q["question"].strip()
        assert len(q["options"]) == 4
        assert "answer" not in q
        assert q["explanation"].strip()

    bad_count = client.post("/api/quiz", json={"topic": "Decision Trees", "count": 2})
    assert bad_count.status_code == 422

    bad_topic = client.post("/api/quiz", json={"topic": "   ", "count": 5})
    assert bad_topic.status_code == 422


def test_quiz_retries_for_missing_valid_and_unique_questions(client, monkeypatch):
    calls = []
    batches = [
        [
            _make_question(1),
            _make_question(2),
            {
                "question": "Missing explanation?",
                "options": ["A", "B", "C", "D"],
                "answer": 1,
                "explanation": "   ",
            },
            {
                "question": "Bool answer?",
                "options": ["A", "B", "C", "D"],
                "answer": True,
                "explanation": "Invalid boolean answer.",
            },
        ],
        [
            _make_question(2),  # duplicate
            _make_question(3),
            _make_question(4),
        ],
        [
            _make_question(5),
        ],
    ]

    class FakeCompletions:
        def create(self, **kwargs):
            idx = len(calls)
            calls.append(kwargs)
            payload = {"questions": batches[idx]}
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
            )

    class FakeOpenAI:
        def __init__(self, api_key, base_url=None):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setenv("GROQ_API_KEY", "fake-groq-key")
    monkeypatch.setattr(ai_module, "OpenAI", FakeOpenAI)

    res = client.post(
        "/api/quiz",
        json={"topic": "Python Basics", "level": "beginner", "count": 5},
    )
    assert res.status_code == 200
    questions = res.json()["questions"]
    assert len(calls) == 3
    assert len(questions) == 5
    assert len({q["question"] for q in questions}) == 5
    assert all(
        q["question"] and len(q["options"]) == 4 and "answer" not in q and q["explanation"]
        for q in questions
    )


def test_quiz_raises_error_when_retry_limit_exhausted(client, monkeypatch):
    calls = []

    class FakeCompletions:
        def create(self, **kwargs):
            calls.append(kwargs)
            payload = {"questions": [_make_question(1), _make_question(2)]}
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
            )

    class FakeOpenAI:
        def __init__(self, api_key, base_url=None):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setenv("GROQ_API_KEY", "fake-groq-key")
    monkeypatch.setattr(ai_module, "OpenAI", FakeOpenAI)

    res = client.post(
        "/api/quiz",
        json={"topic": "Python Basics", "level": "beginner", "count": 5},
    )
    assert res.status_code == 502
    assert len(calls) == ai_module.MAX_QUIZ_ATTEMPTS
    assert "Could not generate 5 valid unique quiz questions" in res.json()["detail"]


def _register_and_login(
    test_client: TestClient,
    full_name: str = "Alice Learner",
    email: str = "alice@example.com",
    password: str = "StrongPass123!",
):
    reg_res = test_client.post(
        "/api/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )
    assert reg_res.status_code == 201
    login_res = test_client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200
    return login_res.json()["user"]


def test_progress_and_recommendations_accuracy(client, db_session_factory):
    user = _register_and_login(client)

    empty_prog = client.get("/api/progress")
    assert empty_prog.status_code == 200
    assert empty_prog.json() == {"attempts": [], "total_attempts": 0, "average_score": 0}

    empty_recs = client.get("/api/recommendations")
    assert empty_recs.status_code == 200
    assert len(empty_recs.json()["recommendations"]) == 3

    attempts_to_save = [
        {"topic": "Linear Regression", "score": 5, "total": 5, "preference": "text"},
        {"topic": "Neural Networks", "score": 1, "total": 5, "preference": "code"},
        {"topic": "K-Means Clustering", "score": 2, "total": 5, "preference": "visual"},
        {"topic": "Decision Trees", "score": 3, "total": 5, "preference": "audio"},
    ]
    for item in attempts_to_save:
        save_res = client.post("/api/progress", json=item)
        assert save_res.status_code == 200
        assert save_res.json() == {"saved": True}

    prog_res = client.get("/api/progress")
    assert prog_res.status_code == 200
    prog_data = prog_res.json()
    assert prog_data["total_attempts"] == 4
    # (100 + 20 + 40 + 60) / 4 = 55
    assert prog_data["average_score"] == 55
    assert prog_data["attempts"][0]["topic"] == "Decision Trees"

    recs_res = client.get("/api/recommendations")
    assert recs_res.status_code == 200
    assert recs_res.json()["recommendations"] == [
        "Revise Neural Networks — average 20%",
        "Revise K-Means Clustering — average 40%",
        "Revise Decision Trees — average 60%",
    ]

    invalid_score = client.post(
        "/api/progress",
        json={"topic": "Linear Regression", "score": 6, "total": 5, "preference": "text"},
    )
    assert invalid_score.status_code == 422

    # Verify total_attempts and average_score aggregate across >100 rows for this user.
    with db_session_factory() as db:
        for _ in range(101):
            db.add(QuizAttempt(user_id=user["id"], topic="Extra Topic", score=5, total=5, preference="text"))
        db.commit()

    large_prog = client.get("/api/progress").json()
    assert len(large_prog["attempts"]) == 100
    assert large_prog["total_attempts"] == 105


def test_feedback_persistence_and_validation(client, db_session_factory):
    user = _register_and_login(client, full_name="Bob Feedback", email="bob@example.com")

    res = client.post(
        "/api/feedback",
        json={"topic": "  Random Forest  ", "rating": 5, "preference": " Visual "},
    )
    assert res.status_code == 200
    assert res.json() == {"saved": True}

    with db_session_factory() as db:
        rows = db.query(Feedback).all()
        assert len(rows) == 1
        assert rows[0].user_id == user["id"]
        assert rows[0].topic == "Random Forest"
        assert rows[0].rating == 5
        assert rows[0].preference == "visual"

    bad_rating = client.post(
        "/api/feedback",
        json={"topic": "Random Forest", "rating": 6, "preference": "text"},
    )
    assert bad_rating.status_code == 422

    bad_topic = client.post(
        "/api/feedback",
        json={"topic": "   ", "rating": 4, "preference": "text"},
    )
    assert bad_topic.status_code == 422


def test_auth_register_validation_and_duplicate_email(client, db_session_factory):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "  Alice Johnson  ",
            "email": "  Alice.Johnson@Example.COM ",
            "password": "MySecretPassword99!",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["user"]["full_name"] == "Alice Johnson"
    assert body["user"]["email"] == "alice.johnson@example.com"
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]

    with db_session_factory() as db:
        saved = db.query(User).filter(User.email == "alice.johnson@example.com").one()
        assert saved.password_hash.startswith("$argon2")
        assert saved.password_hash != "MySecretPassword99!"

    dup_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Another Alice",
            "email": "ALICE.JOHNSON@example.com",
            "password": "AnotherPassword123!",
        },
    )
    assert dup_res.status_code == 409

    bad_email = client.post(
        "/api/auth/register",
        json={"full_name": "Alice", "email": "not-an-email", "password": "Password123!"},
    )
    assert bad_email.status_code == 422

    short_pw = client.post(
        "/api/auth/register",
        json={"full_name": "Alice", "email": "short@example.com", "password": "123"},
    )
    assert short_pw.status_code == 422

    blank_name = client.post(
        "/api/auth/register",
        json={"full_name": "   ", "email": "blank@example.com", "password": "Password123!"},
    )
    assert blank_name.status_code == 422


def test_auth_login_invalid_password_me_and_logout(client, db_session_factory):
    assert client.get("/api/auth/me").status_code == 401

    client.post(
        "/api/auth/register",
        json={"full_name": "Sam Patel", "email": "sam@example.com", "password": "CorrectPassword1!"},
    )

    bad_pw = client.post(
        "/api/auth/login",
        json={"email": "sam@example.com", "password": "WrongPassword1!"},
    )
    assert bad_pw.status_code == 401
    assert auth_module.get_session_cookie_name() not in client.cookies

    unknown_email = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "CorrectPassword1!"},
    )
    assert unknown_email.status_code == 401

    login_res = client.post(
        "/api/auth/login",
        json={"email": "SAM@example.com", "password": "CorrectPassword1!"},
    )
    assert login_res.status_code == 200
    login_data = login_res.json()
    assert login_data["authenticated"] is True
    assert login_data["user"]["email"] == "sam@example.com"
    assert "password_hash" not in login_data["user"]

    cookie_name = auth_module.get_session_cookie_name()
    set_cookie_header = login_res.headers.get("set-cookie", "").lower()
    assert f"{cookie_name.lower()}=" in set_cookie_header
    assert "httponly" in set_cookie_header
    session_cookie_value = client.cookies.get(cookie_name)
    assert session_cookie_value

    me_res = client.get("/api/auth/me")
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["full_name"] == "Sam Patel"
    assert me_data["email"] == "sam@example.com"
    assert "password_hash" not in me_data

    logout_res = client.post("/api/auth/logout")
    assert logout_res.status_code == 200
    assert logout_res.json() == {"logged_out": True}

    assert client.get("/api/auth/me").status_code == 401

    # Replaying the old cookie after logout must also be rejected because the DB session was revoked.
    with TestClient(main_module.app) as replay_client:
        replay_client.cookies.set(cookie_name, session_cookie_value)
        replay_res = replay_client.get("/api/auth/me")
        assert replay_res.status_code == 401

    with db_session_factory() as db:
        assert db.query(UserSession).count() == 0


def test_protected_endpoints_require_auth_and_isolate_user_data(client):
    # All user-specific endpoints reject unauthenticated requests.
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/progress").status_code == 401
    assert (
        client.post(
            "/api/progress",
            json={"topic": "Linear Regression", "score": 4, "total": 5, "preference": "text"},
        ).status_code
        == 401
    )
    assert client.get("/api/recommendations").status_code == 401
    assert (
        client.post(
            "/api/feedback",
            json={"topic": "Linear Regression", "rating": 5, "preference": "text"},
        ).status_code
        == 401
    )

    # User A saves progress
    _register_and_login(client, full_name="User A", email="usera@example.com", password="PasswordA123!")
    assert (
        client.post(
            "/api/progress",
            json={"topic": "Neural Networks", "score": 1, "total": 5, "preference": "code"},
        ).status_code
        == 200
    )
    assert client.post("/api/auth/logout").status_code == 200

    # User B logs in and must not see User A's progress or recommendations
    _register_and_login(client, full_name="User B", email="userb@example.com", password="PasswordB123!")
    b_progress = client.get("/api/progress").json()
    assert b_progress == {"attempts": [], "total_attempts": 0, "average_score": 0}
    b_recs = client.get("/api/recommendations").json()["recommendations"]
    assert "Revise Neural Networks" not in " ".join(b_recs)


def test_cookie_settings_and_cors_credentials(client, monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.delenv("COOKIE_SECURE", raising=False)
    monkeypatch.delenv("COOKIE_SAMESITE", raising=False)
    dev_cfg = auth_module.get_cookie_settings()
    assert dev_cfg == {"httponly": True, "secure": False, "samesite": "lax", "path": "/"}

    monkeypatch.setenv("ENVIRONMENT", "production")
    prod_cfg = auth_module.get_cookie_settings()
    assert prod_cfg == {"httponly": True, "secure": True, "samesite": "none", "path": "/"}

    cors_res = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert cors_res.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert cors_res.headers.get("access-control-allow-credentials") == "true"


def test_ensure_schema_preserves_legacy_records(tmp_path):
    legacy_db = tmp_path / "legacy.db"
    legacy_engine = create_engine(
        f"sqlite:///{legacy_db}",
        connect_args={"check_same_thread": False},
    )
    try:
        with legacy_engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE quiz_attempts ("
                    "id INTEGER PRIMARY KEY, topic VARCHAR(120) NOT NULL, "
                    "score INTEGER NOT NULL, total INTEGER NOT NULL, "
                    "preference VARCHAR(30), created_at DATETIME)"
                )
            )
            conn.execute(
                text(
                    "CREATE TABLE feedback ("
                    "id INTEGER PRIMARY KEY, topic VARCHAR(120) NOT NULL, "
                    "rating INTEGER NOT NULL, preference VARCHAR(30), created_at DATETIME)"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO quiz_attempts (topic, score, total, preference) "
                    "VALUES ('Legacy Topic', 4, 5, 'text')"
                )
            )

        ensure_schema(legacy_engine)

        inspector = inspect(legacy_engine)
        assert "users" in inspector.get_table_names()
        assert "user_sessions" in inspector.get_table_names()
        assert "user_id" in {c["name"] for c in inspector.get_columns("quiz_attempts")}
        assert "user_id" in {c["name"] for c in inspector.get_columns("feedback")}

        with legacy_engine.connect() as conn:
            rows = conn.execute(text("SELECT topic, score, total, user_id FROM quiz_attempts")).fetchall()
            assert len(rows) == 1
            assert tuple(rows[0]) == ("Legacy Topic", 4, 5, None)
    finally:
        legacy_engine.dispose()


def test_chat_reports_live_vs_demo_and_fallback_metadata(client, monkeypatch):
    demo_res = client.post(
        "/api/chat",
        json={"message": "Explain KNN", "level": "beginner", "preference": "text", "history": []},
    )
    assert demo_res.status_code == 200
    demo_body = demo_res.json()
    assert demo_body["source"] == "demo"
    assert demo_body["is_demo"] is True

    monkeypatch.setenv("GROQ_API_KEY", '"gsk_testsecret1234567890"')

    class FakeSuccessClient:
        class chat:
            class completions:
                @staticmethod
                def create(**_kwargs):
                    return SimpleNamespace(
                        choices=[SimpleNamespace(message=SimpleNamespace(content="Live Groq reply"))]
                    )

    monkeypatch.setattr(ai_module, "client", lambda: FakeSuccessClient())
    live_res = client.post(
        "/api/chat",
        json={"message": "Explain KNN", "level": "beginner", "preference": "text", "history": []},
    )
    assert live_res.status_code == 200
    live_body = live_res.json()
    assert live_body["answer"] == "Live Groq reply"
    assert live_body["source"] == "groq"
    assert live_body["is_demo"] is False
    assert live_body["fallback_reason"] is None

    class FakeErrorClient:
        class chat:
            class completions:
                @staticmethod
                def create(**_kwargs):
                    raise RuntimeError("Invalid API key gsk_testsecret1234567890")

    monkeypatch.setattr(ai_module, "client", lambda: FakeErrorClient())
    fb_res = client.post(
        "/api/chat",
        json={"message": "Explain KNN", "level": "beginner", "preference": "text", "history": []},
    )
    assert fb_res.status_code == 200
    fb_body = fb_res.json()
    assert fb_body["source"] == "fallback"
    assert fb_body["is_demo"] is True
    assert "RuntimeError" in fb_body["fallback_reason"]
    assert "gsk_testsecret1234567890" not in fb_body["fallback_reason"]
    assert "[REDACTED_KEY]" in fb_body["fallback_reason"]
