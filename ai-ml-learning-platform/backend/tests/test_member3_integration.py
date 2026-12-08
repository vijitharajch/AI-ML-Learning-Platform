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
_LOCAL_DB_FILE = None
if "DATABASE_URL" not in os.environ:
    _LOCAL_DB_FILE = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    _LOCAL_DB_FILE.close()
    os.environ["DATABASE_URL"] = f"sqlite:///{_LOCAL_DB_FILE.name.replace(os.sep, '/')}"

from fastapi.testclient import TestClient  # noqa: E402
from app import ai  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.personalization import ADVANCED_TOPICS, CURRICULUM_TOPICS  # noqa: E402


class TestMember3IntegrationAndProfiles(unittest.TestCase):
    def setUp(self):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.client = TestClient(app)
        self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Integration Learner",
                "email": "integration@example.com",
                "password": "StrongPassword123!",
            },
        )
        login_res = self.client.post(
            "/api/auth/login",
            json={"email": "integration@example.com", "password": "StrongPassword123!"},
        )
        self.assertEqual(login_res.status_code, 200)

    def _seed_progress(self, records):
        for topic, score, total, pref in records:
            resp = self.client.post(
                "/api/progress",
                json={"topic": topic, "score": score, "total": total, "preference": pref},
            )
            self.assertEqual(resp.status_code, 200)

    def test_empty_student_history_analysis_recommendations_and_adaptive_quiz(self):
        analysis = self.client.get("/api/analysis")
        self.assertEqual(analysis.status_code, 200)
        adata = analysis.json()
        self.assertFalse(adata["has_data"])
        self.assertEqual(adata["total_attempts"], 0)
        self.assertEqual(adata["overall_average"], 0.0)
        self.assertEqual(adata["recommended_difficulty"], "beginner")
        self.assertEqual(adata["next_recommended_topic"], "Introduction to Machine Learning")
        self.assertTrue(adata["learning_feedback"]["next_learning_steps"])
        self.assertTrue(adata["improvement_suggestions"])

        recs = self.client.get("/api/recommendations")
        self.assertEqual(recs.status_code, 200)
        rdata = recs.json()
        self.assertEqual(
            rdata["recommendations"],
            ["Introduction to Machine Learning", "Linear Regression", "Model Evaluation"],
        )
        self.assertEqual(rdata["priority"], "starter")
        self.assertEqual(rdata["recommended_difficulty"], "beginner")

        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            quiz_resp = self.client.post(
                "/api/quiz",
                json={"topic": "Linear Regression", "adaptive": True, "count": 4},
            )
        self.assertEqual(quiz_resp.status_code, 200)
        qdata = quiz_resp.json()
        self.assertTrue(qdata["adaptive_applied"])
        self.assertEqual(qdata["level"], "beginner")
        self.assertEqual(len(qdata["questions"]), 4)
        self.assertTrue(qdata["quiz_id"])

    def test_beginner_profile_weak_scores_end_to_end(self):
        self._seed_progress([
            ("Linear Regression", 1, 5, "text"),   # 20%
            ("Decision Trees", 2, 5, "visual"),    # 40%
        ])

        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            adata = self.client.get("/api/analysis").json()
            self.assertTrue(adata["has_data"])
            self.assertEqual(adata["total_attempts"], 2)
            self.assertEqual(adata["overall_performance"], "Weak")
            self.assertEqual(adata["weak_topics"], ["Linear Regression", "Decision Trees"])
            self.assertEqual(adata["recommended_difficulty"], "beginner")
            self.assertEqual(adata["next_recommended_topic"], "Linear Regression")
            self.assertEqual(adata["learning_feedback"]["performance_level"], "Weak")
            self.assertTrue(adata["improvement_suggestions"])

            rdata = self.client.get("/api/recommendations").json()
            self.assertEqual(rdata["recommended_topic"], "Linear Regression")
            self.assertEqual(rdata["priority"], "remedial")
            self.assertEqual(rdata["recommended_difficulty"], "beginner")
            self.assertTrue(rdata["recommendations"][0].startswith("Revise Linear Regression"))

            quiz_data = self.client.post(
                "/api/quiz",
                json={"topic": "Decision Trees", "adaptive": True, "count": 4},
            ).json()
            self.assertTrue(quiz_data["adaptive_applied"])
            self.assertEqual(quiz_data["level"], "beginner")

            chat_data = self.client.post(
                "/api/chat",
                json={"message": "Explain Linear Regression", "adaptive": True},
            ).json()
            self.assertTrue(chat_data["adaptive_applied"])
            self.assertEqual(chat_data["level"], "beginner")

    def test_intermediate_profile_mixed_scores_and_explicit_level_preserved(self):
        self._seed_progress([
            ("Linear Regression", 4, 5, "code"),   # 80% Strong
            ("Decision Trees", 3, 5, "text"),      # 60% Average
            ("Neural Networks", 2, 5, "visual"),   # 40% Weak
        ])

        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            adata = self.client.get("/api/analysis").json()
            self.assertEqual(adata["weak_topics"], ["Neural Networks"])
            self.assertEqual(adata["average_topics"], ["Decision Trees"])
            self.assertEqual(adata["strong_topics"], ["Linear Regression"])
            self.assertEqual(adata["overall_performance"], "Average")
            self.assertEqual(adata["recommended_difficulty"], "intermediate")

            rdata = self.client.get("/api/recommendations").json()
            self.assertEqual(rdata["recommended_topic"], "Neural Networks")
            self.assertEqual(rdata["priority"], "remedial")
            self.assertFalse(rdata["all_topics_strong"])
            self.assertEqual(len(rdata["recommendations"]), 3)

            # Adaptive quiz on Decision Trees (60%) selects intermediate
            adaptive_quiz = self.client.post(
                "/api/quiz",
                json={"topic": "Decision Trees", "adaptive": True, "count": 4},
            ).json()
            self.assertTrue(adaptive_quiz["adaptive_applied"])
            self.assertEqual(adaptive_quiz["level"], "intermediate")

            # Explicit difficulty must NOT be overridden when adaptive=False
            explicit_quiz = self.client.post(
                "/api/quiz",
                json={"topic": "Linear Regression", "level": "beginner", "count": 4},
            ).json()
            self.assertFalse(explicit_quiz["adaptive_applied"])
            self.assertEqual(explicit_quiz["level"], "beginner")
            self.assertEqual(explicit_quiz["recommended_difficulty"], "advanced")

    def test_advanced_profile_high_scores_and_progression(self):
        self._seed_progress([
            ("Introduction to Machine Learning", 5, 5, "code"),  # 100%
            ("Linear Regression", 9, 10, "code"),                # 90%
            ("Logistic Regression", 4, 5, "text"),               # 80%
        ])

        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            adata = self.client.get("/api/analysis").json()
            self.assertEqual(adata["weak_topics"], [])
            self.assertEqual(adata["average_topics"], [])
            self.assertEqual(len(adata["strong_topics"]), 3)
            self.assertEqual(adata["overall_performance"], "Strong")
            self.assertEqual(adata["recommended_difficulty"], "advanced")
            self.assertEqual(adata["next_recommended_topic"], "Decision Trees")

            rdata = self.client.get("/api/recommendations").json()
            self.assertTrue(rdata["all_topics_strong"])
            self.assertEqual(rdata["priority"], "advancement")
            self.assertEqual(rdata["recommended_difficulty"], "advanced")
            self.assertEqual(rdata["recommended_topic"], "Decision Trees")
            self.assertTrue(any("Explore next: Decision Trees" in r for r in rdata["recommendations"]))

            quiz_data = self.client.post(
                "/api/quiz",
                json={"topic": "Decision Trees", "adaptive": True, "count": 4},
            ).json()
            self.assertTrue(quiz_data["adaptive_applied"])
            self.assertEqual(quiz_data["level"], "advanced")

            chat_data = self.client.post(
                "/api/chat",
                json={"message": "Explain Decision Trees", "adaptive": True},
            ).json()
            self.assertTrue(chat_data["adaptive_applied"])
            self.assertEqual(chat_data["level"], "advanced")

        # Complete entire core curriculum with high scores -> recommends ADVANCED_TOPICS
        for topic in CURRICULUM_TOPICS[3:]:
            self._seed_progress([(topic, 9, 10, "code")])
        rdata_all = self.client.get("/api/recommendations").json()
        self.assertTrue(rdata_all["all_topics_strong"])
        self.assertIn(rdata_all["recommended_topic"], ADVANCED_TOPICS)

    def test_quiz_evaluation_endpoint_security_and_feedback(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            quiz_resp = self.client.post(
                "/api/quiz",
                json={"topic": "Linear Regression", "level": "beginner", "count": 4},
            )
        self.assertEqual(quiz_resp.status_code, 200)
        qdata = quiz_resp.json()
        quiz_id = qdata["quiz_id"]

        # Tamper with client payload claiming wrong choices are correct
        tampered_answers = [
            {"selected": 0, "answer": 0, "correct_answer": 0, "is_correct": True},
            {"selected": 2, "answer": 2, "correct_answer": 2, "is_correct": True},
            {"selected": 0, "answer": 3, "correct_answer": 3, "is_correct": False},
            None,
        ]
        eval_resp = self.client.post(
            "/api/quiz/evaluate",
            json={"quiz_id": quiz_id, "answers": tampered_answers, "save_progress": True},
        )
        self.assertEqual(eval_resp.status_code, 200)
        edata = eval_resp.json()
        self.assertEqual(edata["score"], 2)
        self.assertEqual(edata["total_questions"], 4)
        self.assertEqual(edata["correct_answers"], 2)
        self.assertEqual(edata["incorrect_answers"], 2)
        self.assertEqual(edata["percentage"], 50.0)
        self.assertEqual(edata["recommended_difficulty"], "intermediate")
        self.assertEqual(len(edata["question_feedback"]), 4)
        self.assertTrue(edata["question_feedback"][0]["is_correct"])
        self.assertFalse(edata["question_feedback"][1]["is_correct"])
        self.assertEqual(edata["question_feedback"][1]["correct_answer"], 0)
        self.assertIn("Incorrect", edata["question_feedback"][1]["feedback"])
        self.assertIn("Unanswered", edata["question_feedback"][3]["feedback"])
        self.assertTrue(edata["question_feedback"][0]["explanation"])

        # save_progress=True persisted the attempt
        progress = self.client.get("/api/progress").json()
        self.assertEqual(progress["total_attempts"], 1)
        self.assertEqual(progress["attempts"][0]["score"], 2)

        # Unknown quiz_id must be rejected
        missing_resp = self.client.post(
            "/api/quiz/evaluate",
            json={"quiz_id": "forged_or_missing_id", "answers": [0, 0, 0, 0]},
        )
        self.assertEqual(missing_resp.status_code, 404)

    def test_mermaid_diagram_endpoint_fallbacks_and_sanitization(self):
        required_topics = [
            ("Linear Regression", "residuals"),
            ("Decision Trees", "gini"),
            ("Neural Networks", "activation"),
            ("K-Means", "centroid"),
            ("Random Forest", "bootstrap"),
        ]
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            for topic, keyword in required_topics:
                resp = self.client.post(
                    "/api/diagram",
                    json={"topic": topic, "level": "intermediate"},
                )
                self.assertEqual(resp.status_code, 200)
                data = resp.json()
                self.assertEqual(data["source"], "fallback")
                self.assertTrue(data["mermaid"].startswith("flowchart TD"))
                self.assertIn("-->", data["mermaid"])
                self.assertIn(keyword, data["mermaid"].lower())

        # Groq output with fences and unsafe script line gets sanitized/validated
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=(
                            "```mermaid\n"
                            "flowchart TD\n"
                            "    A[Input X] --> B[Model]\n"
                            "    <script>alert(1)</script>\n"
                            "    B --> C[Output y_hat]\n"
                            "```"
                        )
                    )
                )
            ]
        )
        with patch("app.ai.client", return_value=mock_client):
            groq_resp = self.client.post(
                "/api/diagram",
                json={"topic": "Linear Regression", "level": "beginner"},
            )
        self.assertEqual(groq_resp.status_code, 200)
        gdata = groq_resp.json()
        self.assertEqual(gdata["source"], "groq")
        self.assertNotIn("<script>", gdata["mermaid"].lower())
        self.assertNotIn("```", gdata["mermaid"])
        self.assertTrue(gdata["mermaid"].startswith("flowchart TD"))

        # Malformed Groq diagram falls back cleanly
        bad_client = MagicMock()
        bad_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Here is a text explanation without mermaid."))]
        )
        with patch("app.ai.client", return_value=bad_client):
            fallback_resp = self.client.post(
                "/api/diagram",
                json={"topic": "Neural Networks", "level": "advanced"},
            )
        self.assertEqual(fallback_resp.status_code, 200)
        self.assertEqual(fallback_resp.json()["source"], "fallback")

    def test_tutor_falls_back_gracefully_on_groq_error(self):
        failing_client = MagicMock()
        failing_client.chat.completions.create.side_effect = RuntimeError("Upstream timeout")
        with patch("app.ai.client", return_value=failing_client):
            resp = self.client.post(
                "/api/chat",
                json={"message": "Explain Neural Networks", "level": "intermediate", "preference": "visual"},
            )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("```mermaid", data["answer"])
        self.assertIn("intermediate", data["answer"])


def tearDownModule():
    if _LOCAL_DB_FILE is not None:
        engine.dispose()
        if os.path.exists(_LOCAL_DB_FILE.name):
            os.unlink(_LOCAL_DB_FILE.name)


if __name__ == "__main__":
    unittest.main()
