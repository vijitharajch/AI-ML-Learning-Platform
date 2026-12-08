"""Tests for SQLAlchemy setup, SQLite models, constraints, schemas, and DB endpoints."""

from datetime import datetime

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app import database
from app.database import Base, get_db, init_db, seed_sample_data
from app.models import Feedback, QuizAttempt
from app.schemas import ChatRequest, FeedbackRequest, ProgressRequest, QuizRequest


class TestDatabaseConnectionAndSession:
    """Verify SQLAlchemy engine configuration, session lifecycle, and transactions."""

    def test_engine_uses_sqlite_and_executes_query(self, db_engine, db_session):
        assert db_engine.dialect.name == "sqlite"
        result = db_session.execute(text("SELECT 1")).scalar()
        assert result == 1
        fk_enabled = db_session.execute(text("PRAGMA foreign_keys")).scalar()
        assert fk_enabled == 1

    def test_default_database_path_points_to_backend_dir(self):
        assert database.DEFAULT_DB_PATH.name == "learning_platform.db"
        assert database.DEFAULT_DB_PATH.parent.name == "backend"

    def test_database_file_created_at_temporary_path(self, db_engine, temp_db_path):
        assert temp_db_path.exists()
        assert temp_db_path.is_file()

    def test_session_local_configuration(self):
        assert database.engine.dialect.name == "sqlite"
        assert database.SessionLocal.kw.get("autocommit") is False
        assert database.SessionLocal.kw.get("autoflush") is False

    def test_get_db_yields_and_closes_session_on_exit(self, monkeypatch, session_factory):
        closed = {"called": False}

        def tracked_session_factory():
            session = session_factory()
            original_close = session.close

            def tracked_close():
                closed["called"] = True
                original_close()

            session.close = tracked_close
            return session

        monkeypatch.setattr(database, "SessionLocal", tracked_session_factory)

        gen = get_db()
        session = next(gen)
        assert session.execute(text("SELECT 1")).scalar() == 1
        assert session.autoflush is False
        assert closed["called"] is False

        with pytest.raises(StopIteration):
            next(gen)

        assert closed["called"] is True

    def test_get_db_closes_session_on_exception(self, monkeypatch, session_factory):
        closed = {"called": False}

        def tracked_session_factory():
            session = session_factory()
            original_close = session.close

            def tracked_close():
                closed["called"] = True
                original_close()

            session.close = tracked_close
            return session

        monkeypatch.setattr(database, "SessionLocal", tracked_session_factory)

        gen = get_db()
        _ = next(gen)
        with pytest.raises(RuntimeError, match="simulated failure"):
            gen.throw(RuntimeError("simulated failure"))

        assert closed["called"] is True

    def test_uncommitted_changes_rollback_cleanly(self, session_factory):
        session_one = session_factory()
        try:
            session_one.add(
                QuizAttempt(topic="Linear Regression", score=4, total=5, preference="code")
            )
            session_one.flush()
            session_one.rollback()
        finally:
            session_one.close()

        session_two = session_factory()
        try:
            assert session_two.query(QuizAttempt).count() == 0
        finally:
            session_two.close()


class TestTableCreationAndInitialization:
    """Verify ORM metadata initialization and SQLite schema structure."""

    def test_tables_created_on_temporary_sqlite_db(self, db_engine):
        inspector = inspect(db_engine)
        table_names = set(inspector.get_table_names())
        assert {"quiz_attempts", "feedback"}.issubset(table_names)

    def test_quiz_attempts_schema_columns(self, db_engine):
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("quiz_attempts")}
        assert set(columns.keys()) == {
            "id",
            "user_id",
            "topic",
            "score",
            "total",
            "preference",
            "created_at",
        }
        assert columns["topic"]["nullable"] is False
        assert columns["score"]["nullable"] is False
        assert columns["total"]["nullable"] is False
        assert columns["preference"]["nullable"] is True

        pk = inspector.get_pk_constraint("quiz_attempts")
        assert pk["constrained_columns"] == ["id"]

    def test_feedback_schema_columns(self, db_engine):
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("feedback")}
        assert set(columns.keys()) == {
            "id",
            "user_id",
            "topic",
            "rating",
            "preference",
            "created_at",
        }
        assert columns["topic"]["nullable"] is False
        assert columns["rating"]["nullable"] is False
        assert columns["preference"]["nullable"] is True

        pk = inspector.get_pk_constraint("feedback")
        assert pk["constrained_columns"] == ["id"]

    def test_create_all_is_idempotent(self, db_engine, session_factory):
        session = session_factory()
        try:
            session.add(
                QuizAttempt(topic="Decision Trees", score=5, total=5, preference="visual")
            )
            session.commit()
        finally:
            session.close()

        Base.metadata.create_all(bind=db_engine)
        init_db(bind_engine=db_engine)

        verify_session = session_factory()
        try:
            rows = verify_session.query(QuizAttempt).all()
            assert len(rows) == 1
            assert rows[0].topic == "Decision Trees"
        finally:
            verify_session.close()


class TestQuizAttemptAndFeedbackModels:
    """Verify inserting, retrieving, defaults, timestamps, and persistence."""

    def test_insert_and_retrieve_quiz_attempt(self, db_session):
        attempt = QuizAttempt(
            topic="Logistic Regression",
            score=4,
            total=5,
            preference="code",
        )
        db_session.add(attempt)
        db_session.commit()
        db_session.refresh(attempt)

        assert attempt.id is not None
        assert attempt.topic == "Logistic Regression"
        assert attempt.score == 4
        assert attempt.total == 5
        assert attempt.preference == "code"
        assert isinstance(attempt.created_at, datetime)

        fetched = db_session.get(QuizAttempt, attempt.id)
        assert fetched is not None
        assert fetched.topic == "Logistic Regression"
        assert fetched.score == 4
        assert fetched.total == 5

    def test_quiz_attempt_default_preference(self, db_session):
        attempt = QuizAttempt(topic="Random Forest", score=3, total=5)
        db_session.add(attempt)
        db_session.commit()
        db_session.refresh(attempt)

        assert attempt.preference == "text"
        assert attempt.created_at is not None

    def test_insert_and_retrieve_feedback(self, db_session):
        item = Feedback(topic="Neural Networks", rating=5, preference="audio")
        db_session.add(item)
        db_session.commit()
        db_session.refresh(item)

        assert item.id is not None
        assert item.topic == "Neural Networks"
        assert item.rating == 5
        assert item.preference == "audio"
        assert isinstance(item.created_at, datetime)

        fetched = db_session.get(Feedback, item.id)
        assert fetched is not None
        assert fetched.topic == "Neural Networks"
        assert fetched.rating == 5

    def test_feedback_default_preference(self, db_session):
        item = Feedback(topic="K-Means Clustering", rating=4)
        db_session.add(item)
        db_session.commit()
        db_session.refresh(item)

        assert item.preference == "text"
        assert item.created_at is not None

    def test_seed_sample_data_is_idempotent_across_restarts(self, db_url, db_session):
        first_result = seed_sample_data(db_session)
        assert first_result["quiz_attempts_added"] == len(database.SAMPLE_QUIZ_ATTEMPTS)
        assert first_result["feedback_added"] == len(database.SAMPLE_FEEDBACK)

        second_result = seed_sample_data(db_session)
        assert second_result == {"quiz_attempts_added": 0, "feedback_added": 0}

        fresh_engine = create_engine(db_url, connect_args={"check_same_thread": False})
        fresh_session_local = sessionmaker(
            autocommit=False, autoflush=False, bind=fresh_engine
        )
        try:
            fresh_session = fresh_session_local()
            try:
                assert (
                    fresh_session.query(QuizAttempt).count()
                    == len(database.SAMPLE_QUIZ_ATTEMPTS)
                )
                assert (
                    fresh_session.query(Feedback).count()
                    == len(database.SAMPLE_FEEDBACK)
                )
            finally:
                fresh_session.close()
        finally:
            fresh_engine.dispose()

    def test_records_persist_across_separate_engines(self, db_url, db_session):
        db_session.add(
            QuizAttempt(topic="Model Evaluation", score=4, total=5, preference="text")
        )
        db_session.add(Feedback(topic="Model Evaluation", rating=5, preference="visual"))
        db_session.commit()

        fresh_engine = create_engine(db_url, connect_args={"check_same_thread": False})
        fresh_session_local = sessionmaker(
            autocommit=False, autoflush=False, bind=fresh_engine
        )
        try:
            fresh_session = fresh_session_local()
            try:
                attempts = fresh_session.query(QuizAttempt).all()
                feedbacks = fresh_session.query(Feedback).all()
                assert len(attempts) == 1
                assert attempts[0].topic == "Model Evaluation"
                assert attempts[0].score == 4
                assert len(feedbacks) == 1
                assert feedbacks[0].rating == 5
                assert feedbacks[0].preference == "visual"
            finally:
                fresh_session.close()
        finally:
            fresh_engine.dispose()


class TestEmptyDatabaseScenarios:
    """Verify queries and API endpoints behave cleanly when tables are empty."""

    def test_empty_tables_return_empty_lists(self, db_session):
        assert db_session.query(QuizAttempt).all() == []
        assert db_session.query(Feedback).all() == []

    def test_get_progress_when_database_is_empty(self, auth_client):
        response = auth_client.get("/api/progress")
        assert response.status_code == 200
        assert response.json() == {
            "attempts": [],
            "total_attempts": 0,
            "average_score": 0,
        }

    def test_get_recommendations_when_database_is_empty(self, auth_client):
        response = auth_client.get("/api/recommendations")
        assert response.status_code == 200
        assert response.json()["recommendations"] == [
            "Introduction to Machine Learning",
            "Linear Regression",
            "Model Evaluation",
        ]


class TestDatabaseConstraintsAndInvalidInputs:
    """Verify SQLite NOT NULL constraints, Pydantic schemas, and HTTP validation."""

    @pytest.mark.parametrize("missing_field", ["topic", "score", "total"])
    def test_quiz_attempt_not_null_constraints(self, db_session, missing_field):
        kwargs = {
            "topic": "Linear Regression",
            "score": 3,
            "total": 5,
            "preference": "text",
        }
        kwargs[missing_field] = None
        db_session.add(QuizAttempt(**kwargs))

        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    @pytest.mark.parametrize("missing_field", ["topic", "rating"])
    def test_feedback_not_null_constraints(self, db_session, missing_field):
        kwargs = {
            "topic": "Linear Regression",
            "rating": 4,
            "preference": "text",
        }
        kwargs[missing_field] = None
        db_session.add(Feedback(**kwargs))

        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    @pytest.mark.parametrize(
        "score,total",
        [(-1, 5), (0, 0), (1, -5), (6, 5)],
    )
    def test_quiz_attempt_check_constraints(self, db_session, score, total):
        db_session.add(
            QuizAttempt(
                topic="Linear Regression",
                score=score,
                total=total,
                preference="text",
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    @pytest.mark.parametrize("invalid_rating", [0, 6, -1])
    def test_feedback_check_constraints(self, db_session, invalid_rating):
        db_session.add(
            Feedback(
                topic="Linear Regression",
                rating=invalid_rating,
                preference="text",
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    def test_progress_request_schema_constraints(self):
        valid = ProgressRequest(topic="Linear Regression", score=0, total=5)
        assert valid.preference == "text"

        with pytest.raises(ValidationError):
            ProgressRequest(score=3, total=5)

        with pytest.raises(ValidationError):
            ProgressRequest(topic="Linear Regression", score=-1, total=5)

        with pytest.raises(ValidationError):
            ProgressRequest(topic="Linear Regression", score=0, total=0)

        with pytest.raises(ValidationError):
            ProgressRequest(topic="Linear Regression", score=1, total=-2)

    def test_feedback_request_schema_constraints(self):
        valid = FeedbackRequest(topic="Decision Trees", rating=5)
        assert valid.preference == "text"

        for invalid_rating in (0, 6, -1):
            with pytest.raises(ValidationError):
                FeedbackRequest(topic="Decision Trees", rating=invalid_rating)

        with pytest.raises(ValidationError):
            FeedbackRequest(rating=3)

    def test_chat_and_quiz_request_schema_constraints(self):
        chat = ChatRequest(message="What is gradient descent?")
        assert chat.level == "beginner"
        assert chat.preference == "text"
        assert chat.history == []

        with pytest.raises(ValidationError):
            ChatRequest(message="")

        with pytest.raises(ValidationError):
            ChatRequest(message="x" * 5001)

        quiz_req = QuizRequest(topic="Random Forest")
        assert quiz_req.count == 5

        with pytest.raises(ValidationError):
            QuizRequest(topic="", count=5)

        with pytest.raises(ValidationError):
            QuizRequest(topic="x" * 121, count=5)

        with pytest.raises(ValidationError):
            QuizRequest(topic="Random Forest", count=2)

        with pytest.raises(ValidationError):
            QuizRequest(topic="Random Forest", count=11)

    def test_post_progress_rejects_score_exceeding_total(self, auth_client, db_session):
        response = auth_client.post(
            "/api/progress",
            json={
                "topic": "Support Vector Machines",
                "score": 6,
                "total": 5,
                "preference": "text",
            },
        )
        assert response.status_code in (400, 422)
        assert db_session.query(QuizAttempt).count() == 0

    @pytest.mark.parametrize(
        "payload",
        [
            {"score": 3, "total": 5},
            {"topic": "Linear Regression", "score": -1, "total": 5},
            {"topic": "Linear Regression", "score": 0, "total": 0},
            {"topic": "Linear Regression", "score": 1, "total": -5},
            {"topic": "Linear Regression", "score": "bad", "total": 5},
        ],
    )
    def test_post_progress_rejects_invalid_payloads_with_422(
        self, auth_client, db_session, payload
    ):
        response = auth_client.post("/api/progress", json=payload)
        assert response.status_code == 422
        assert db_session.query(QuizAttempt).count() == 0

    @pytest.mark.parametrize("invalid_rating", [0, 6, -1])
    def test_post_feedback_rejects_invalid_ratings_with_422(
        self, auth_client, db_session, invalid_rating
    ):
        response = auth_client.post(
            "/api/feedback",
            json={
                "topic": "Neural Networks",
                "rating": invalid_rating,
                "preference": "code",
            },
        )
        assert response.status_code == 422
        assert db_session.query(Feedback).count() == 0


class TestProgressAndFeedbackStorageEndpoints:
    """Verify end-to-end DB storage for progress, quiz attempts, feedback, and recommendations."""

    def test_save_and_retrieve_progress_records(self, auth_client, db_session):
        res1 = auth_client.post(
            "/api/progress",
            json={
                "topic": "Linear Regression",
                "score": 4,
                "total": 5,
                "preference": "code",
            },
        )
        assert res1.status_code == 200
        assert res1.json() == {"saved": True}

        res2 = auth_client.post(
            "/api/progress",
            json={
                "topic": "Decision Trees",
                "score": 3,
                "total": 5,
                "preference": "visual",
            },
        )
        assert res2.status_code == 200
        assert res2.json() == {"saved": True}

        db_rows = db_session.query(QuizAttempt).order_by(QuizAttempt.id.asc()).all()
        assert len(db_rows) == 2
        assert db_rows[0].topic == "Linear Regression"
        assert db_rows[1].topic == "Decision Trees"

        progress_res = auth_client.get("/api/progress")
        assert progress_res.status_code == 200
        data = progress_res.json()
        assert data["total_attempts"] == 2
        assert data["average_score"] == 70
        assert len(data["attempts"]) == 2

        by_topic = {item["topic"]: item for item in data["attempts"]}
        assert by_topic["Linear Regression"]["percentage"] == 80
        assert by_topic["Linear Regression"]["preference"] == "code"
        assert by_topic["Linear Regression"]["created_at"] is not None
        assert by_topic["Decision Trees"]["percentage"] == 60
        assert by_topic["Decision Trees"]["preference"] == "visual"

    def test_save_feedback_persists_record(self, auth_client, db_session):
        response = auth_client.post(
            "/api/feedback",
            json={
                "topic": "Overfitting and Regularization",
                "rating": 5,
                "preference": "text",
            },
        )
        assert response.status_code == 200
        assert response.json() == {"saved": True}

        rows = db_session.query(Feedback).all()
        assert len(rows) == 1
        assert rows[0].topic == "Overfitting and Regularization"
        assert rows[0].rating == 5
        assert rows[0].preference == "text"
        assert rows[0].created_at is not None

    def test_recommendations_prioritize_lowest_average_topics(self, auth_client):
        attempts = [
            {"topic": "Neural Networks", "score": 1, "total": 5, "preference": "text"},
            {"topic": "Neural Networks", "score": 2, "total": 5, "preference": "text"},
            {"topic": "Decision Trees", "score": 2, "total": 5, "preference": "code"},
            {"topic": "Linear Regression", "score": 3, "total": 5, "preference": "visual"},
            {"topic": "Random Forest", "score": 5, "total": 5, "preference": "text"},
        ]
        for payload in attempts:
            res = auth_client.post("/api/progress", json=payload)
            assert res.status_code == 200

        rec_res = auth_client.get("/api/recommendations")
        assert rec_res.status_code == 200
        recommendations = rec_res.json()["recommendations"]
        assert recommendations == [
            "Revise Neural Networks \u2014 average 30%",
            "Revise Decision Trees \u2014 average 40%",
            "Revise Linear Regression \u2014 average 60%",
        ]
