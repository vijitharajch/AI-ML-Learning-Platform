import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("RAG_ENABLED", "false")
_TEST_DB_FILE = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TEST_DB_FILE.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_FILE.name.replace(os.sep, '/')}"

from fastapi.testclient import TestClient  # noqa: E402
from app import ai  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Feedback, QuizAttempt  # noqa: E402
from app.rag import Retriever  # noqa: E402


class TestGroqAndTutorPersonalization(unittest.TestCase):
    def test_groq_client_configuration(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": "", "GROQ_MODEL": ""}, clear=False):
            self.assertIsNone(ai.client())
            self.assertEqual(ai._model_name(), ai.DEFAULT_GROQ_MODEL)

        with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_dummy_test", "GROQ_MODEL": "llama-3.1-8b-instant"}, clear=False):
            c = ai.client()
            self.assertIsNotNone(c)
            self.assertEqual(str(c.base_url).rstrip("/"), "https://api.groq.com/openai/v1")
            self.assertEqual(ai._model_name(), "llama-3.1-8b-instant")

    def test_demo_tutor_adapts_to_preferences(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            code_ans = ai.tutor("Linear Regression", "beginner", "code", "", [])
            visual_ans = ai.tutor("Linear Regression", "intermediate", "visual", "", [])
            audio_ans = ai.tutor("Linear Regression", "beginner", "audio", "", [])
            self.assertIn("```python", code_ans)
            self.assertIn("```mermaid", visual_ans)
            self.assertIn("step by step", audio_ans.lower())
            self.assertIn("GROQ_API_KEY", code_ans)

    def test_live_tutor_injects_level_preference_and_profile(self):
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Tailored explanation"))]
        )
        profile = {
            "weak_topics": ["Model Evaluation"],
            "strong_topics": ["Linear Regression"],
            "preferred_format": "visual",
            "overall_average": 78,
        }
        with patch("app.ai.client", return_value=mock_client), patch.dict(
            os.environ, {"GROQ_MODEL": "llama-3.3-70b-versatile"}, clear=False
        ):
            out = ai.tutor(
                "Explain ROC curves",
                "advanced",
                "visual",
                "Logistic regression metrics include ROC-AUC.",
                [{"role": "user", "content": "Hi"}],
                learner_profile=profile,
            )
        self.assertEqual(out, "Tailored explanation")
        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        self.assertEqual(call_kwargs["model"], "llama-3.3-70b-versatile")
        system_messages = " ".join(m["content"] for m in call_kwargs["messages"] if m["role"] == "system")
        self.assertIn("advanced", system_messages)
        self.assertIn("Mermaid", system_messages)
        self.assertIn("Model Evaluation", system_messages)
        self.assertIn("ROC-AUC", system_messages)


class TestAdaptiveQuizAndRag(unittest.TestCase):
    def test_sample_quiz_is_topic_aware(self):
        res = ai.sample_quiz("Linear Regression", 5)
        self.assertEqual(len(res["questions"]), 5)
        first_q = res["questions"][0]["question"].lower()
        self.assertTrue("linear regression" in first_q or "least squares" in first_q)

        large = ai.sample_quiz("Decision Trees", 8)
        self.assertGreaterEqual(len(large["questions"]), 5)
        self.assertLessEqual(len(large["questions"]), 8)

    def test_live_quiz_uses_profile_and_handles_fenced_json(self):
        payload = {
            "questions": [
                {
                    "question": "Q1",
                    "options": ["A", "B", "C", "D"],
                    "answer": 2,
                    "explanation": "C is right",
                },
                {
                    "question": "Q2",
                    "options": ["A", "B", "C", "D"],
                    "answer": 1,
                    "explanation": "B is right",
                },
                {
                    "question": "Q3",
                    "options": ["A", "B", "C", "D"],
                    "answer": 0,
                    "explanation": "A is right",
                },
            ]
        }
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=f"```json\n{json.dumps(payload)}\n```"))]
        )
        profile = {"topic_averages": {"Neural Networks": 45}}
        with patch("app.ai.client", return_value=mock_client):
            out = ai.quiz("Neural Networks", "intermediate", 3, learner_profile=profile)
        self.assertEqual(len(out["questions"]), 3)
        self.assertEqual(out["questions"][0]["answer"], 2)
        user_msg = mock_client.chat.completions.create.call_args.kwargs["messages"][1]["content"]
        self.assertIn("45%", user_msg)

    def test_live_quiz_falls_back_on_invalid_json(self):
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="not valid json"))]
        )
        with patch("app.ai.client", return_value=mock_client):
            out = ai.quiz("Linear Regression", "beginner", 3)
        self.assertEqual(len(out["questions"]), 3)
        self.assertIn("options", out["questions"][0])

    def test_lightweight_rag_without_chromadb(self):
        with patch.dict(os.environ, {"RAG_ENABLED": "false"}, clear=False):
            r = Retriever()
            self.assertIsNone(r.collection)
            ctx = r.search("Explain gradient overfitting and regularization")
            self.assertIn("Overfitting", ctx)
            self.assertEqual(r.search("quantum entanglement teleportation"), "")
            self.assertNotIn("chromadb", sys.modules)


class TestPersonalizationEndpoints(unittest.TestCase):
    def setUp(self):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.client = TestClient(app)
        self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Personalization Learner",
                "email": "pers@example.com",
                "password": "StrongPassword123!",
            },
        )
        login_res = self.client.post(
            "/api/auth/login",
            json={"email": "pers@example.com", "password": "StrongPassword123!"},
        )
        self.assertEqual(login_res.status_code, 200)

    def test_health_and_default_recommendations(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            h = self.client.get("/api/health").json()
            self.assertEqual(h["status"], "ok")
            self.assertFalse(h["ai_configured"])
            self.assertFalse(h["rag_enabled"])
        r = self.client.get("/api/recommendations").json()
        self.assertEqual(
            r["recommendations"],
            ["Introduction to Machine Learning", "Linear Regression", "Model Evaluation"],
        )

    def test_chat_uses_retrieval_and_personalization(self):
        self.client.post("/api/progress", json={"topic": "Decision Trees", "score": 2, "total": 5, "preference": "code"})
        self.client.post("/api/feedback", json={"topic": "Decision Trees", "rating": 2, "preference": "code"})
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            resp = self.client.post(
                "/api/chat",
                json={"message": "Explain Decision Trees", "level": "beginner", "preference": "code", "history": []},
            )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["used_retrieval"])
        self.assertIn("Decision Trees", data["answer"])
        self.assertIn("```python", data["answer"])

    def test_recommendations_combine_weak_feedback_and_next_topics(self):
        self.client.post("/api/progress", json={"topic": "Linear Regression", "score": 2, "total": 5, "preference": "text"})
        self.client.post("/api/progress", json={"topic": "Decision Trees", "score": 5, "total": 5, "preference": "visual"})
        self.client.post("/api/feedback", json={"topic": "Decision Trees", "rating": 5, "preference": "visual"})
        self.client.post("/api/feedback", json={"topic": "Neural Networks", "rating": 2, "preference": "text"})

        recs = self.client.get("/api/recommendations").json()["recommendations"]
        self.assertEqual(len(recs), 2)
        self.assertTrue(recs[0].startswith("Revise Linear Regression"))
        self.assertIn("Decision Trees", recs[1])

    def test_quiz_endpoint_returns_valid_questions(self):
        self.client.post("/api/progress", json={"topic": "Linear Regression", "score": 5, "total": 5, "preference": "text"})
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            resp = self.client.post("/api/quiz", json={"topic": "Linear Regression", "level": "advanced", "count": 4})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data["questions"]), 4)


def tearDownModule():
    engine.dispose()
    if os.path.exists(_TEST_DB_FILE.name):
        os.unlink(_TEST_DB_FILE.name)


if __name__ == "__main__":
    unittest.main()
