import json
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import ai  # noqa: E402
from app.personalization import (  # noqa: E402
    CURRICULUM_TOPICS,
    evaluate_quiz,
    generate_learning_feedback,
    identify_weak_topics,
    recommend_difficulty,
    recommend_next_topic,
)


class TestEvaluateQuiz(unittest.TestCase):
    def setUp(self):
        self.server_questions = ai.sample_quiz("Linear Regression", 4)["questions"]

    def test_evaluate_quiz_scores_and_explanations(self):
        # First 2 questions right (answer=0), 3rd wrong (answer=1 instead of 0), 4th unanswered (None)
        result = evaluate_quiz(self.server_questions, [0, 0, 1, None])

        self.assertEqual(result["total_questions"], 4)
        self.assertEqual(result["correct_answers"], 2)
        self.assertEqual(result["incorrect_answers"], 2)
        self.assertEqual(result["percentage_score"], 50.0)
        self.assertEqual(len(result["question_feedback"]), 4)

        q0 = result["question_feedback"][0]
        self.assertTrue(q0["is_correct"])
        self.assertEqual(q0["correct_answer"], 0)
        self.assertEqual(q0["explanation"], self.server_questions[0]["explanation"])

        q2 = result["question_feedback"][2]
        self.assertFalse(q2["is_correct"])
        self.assertEqual(q2["user_answer"], 1)
        self.assertEqual(q2["correct_answer"], 0)
        self.assertIn("Incorrect", q2["feedback"])

        q3 = result["question_feedback"][3]
        self.assertFalse(q3["is_correct"])
        self.assertIsNone(q3["user_answer"])
        self.assertIn("Unanswered", q3["feedback"])

    def test_evaluate_quiz_ignores_frontend_supplied_answer_key(self):
        # Frontend claims its wrong choice (index 2) is the correct answer key and marks is_correct=True
        tampered_answers = [
            {"selected": 2, "answer": 2, "correct_answer": 2, "is_correct": True},
            {"selected": 0, "answer": 3, "correct_answer": 3, "is_correct": False},
        ]
        result = evaluate_quiz(self.server_questions[:2], tampered_answers)

        self.assertEqual(result["total_questions"], 2)
        self.assertEqual(result["correct_answers"], 1)
        self.assertEqual(result["incorrect_answers"], 1)
        self.assertEqual(result["percentage_score"], 50.0)
        self.assertFalse(result["question_feedback"][0]["is_correct"])
        self.assertEqual(result["question_feedback"][0]["correct_answer"], 0)
        self.assertTrue(result["question_feedback"][1]["is_correct"])

    def test_evaluate_quiz_handles_empty_and_dict_answers(self):
        empty_res = evaluate_quiz([], [])
        self.assertEqual(empty_res["total_questions"], 0)
        self.assertEqual(empty_res["percentage_score"], 0.0)

        dict_res = evaluate_quiz({"questions": self.server_questions[:2]}, {"0": 0, 1: 0})
        self.assertEqual(dict_res["correct_answers"], 2)
        self.assertEqual(dict_res["percentage_score"], 100.0)


class TestTopicAnalysisAndRecommendations(unittest.TestCase):
    def test_identify_weak_topics_classifications_and_boundaries(self):
        scores = {
            "Neural Networks": 45,
            "Model Evaluation": 59.9,
            "Decision Trees": 60,
            "K-Nearest Neighbors": 79,
            "Logistic Regression": 79.5,
            "Linear Regression": 80,
            "Random Forest": 95,
        }
        analysis = identify_weak_topics(scores)

        self.assertEqual(analysis["weak_topics"], ["Neural Networks", "Model Evaluation"])
        self.assertEqual(
            analysis["average_topics"],
            ["Decision Trees", "K-Nearest Neighbors", "Logistic Regression"],
        )
        self.assertEqual(analysis["strong_topics"], ["Random Forest", "Linear Regression"])
        self.assertEqual(analysis["classifications"]["Linear Regression"]["classification"], "Strong")
        self.assertEqual(analysis["classifications"]["Decision Trees"]["classification"], "Average")
        self.assertEqual(analysis["classifications"]["Model Evaluation"]["classification"], "Weak")
        self.assertEqual(analysis["summary"]["total_topics"], 7)

    def test_recommend_next_topic_picks_weakest_first_with_reason(self):
        scores = {
            "Linear Regression": 90,
            "Decision Trees": 65,
            "Neural Networks": 42,
        }
        rec = recommend_next_topic(scores)

        self.assertEqual(rec["recommended_topic"], "Neural Networks")
        self.assertEqual(rec["priority"], "remedial")
        self.assertEqual(rec["recommended_difficulty"], "Beginner")
        self.assertFalse(rec["all_topics_strong"])
        self.assertIn("42", rec["reason"])
        for item in rec["recommendations"]:
            self.assertTrue(item["reason"])

    def test_recommend_next_topic_advances_when_all_strong(self):
        scores = {
            "Introduction to Machine Learning": 85,
            "Linear Regression": 92,
        }
        rec = recommend_next_topic(scores)

        self.assertTrue(rec["all_topics_strong"])
        self.assertEqual(rec["priority"], "advancement")
        self.assertEqual(rec["recommended_difficulty"], "Advanced")
        self.assertEqual(rec["recommended_topic"], "Logistic Regression")
        self.assertIn("Strong", rec["reason"])

    def test_recommend_next_topic_beyond_curriculum_when_all_topics_strong(self):
        all_strong = {topic: 88 for topic in CURRICULUM_TOPICS}
        rec = recommend_next_topic(all_strong)

        self.assertTrue(rec["all_topics_strong"])
        self.assertEqual(rec["priority"], "advancement")
        self.assertNotIn(rec["recommended_topic"], CURRICULUM_TOPICS)
        self.assertTrue(rec["reason"])

    def test_recommend_difficulty_thresholds(self):
        self.assertEqual(recommend_difficulty(0), "Beginner")
        self.assertEqual(recommend_difficulty(49.9), "Beginner")
        self.assertEqual(recommend_difficulty(50), "Intermediate")
        self.assertEqual(recommend_difficulty(79), "Intermediate")
        self.assertEqual(recommend_difficulty(79.9), "Intermediate")
        self.assertEqual(recommend_difficulty(80), "Advanced")
        self.assertEqual(recommend_difficulty(100), "Advanced")

        with self.assertRaises(ValueError):
            recommend_difficulty(-1)
        with self.assertRaises(ValueError):
            recommend_difficulty(101)
        with self.assertRaises(ValueError):
            recommend_difficulty(True)


class TestGenerateLearningFeedback(unittest.TestCase):
    def test_rule_based_feedback_without_groq_key(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            fb = generate_learning_feedback("Linear Regression", 40)

        self.assertEqual(fb["topic"], "Linear Regression")
        self.assertEqual(fb["score"], 40.0)
        self.assertEqual(fb["performance_level"], "Weak")
        self.assertEqual(fb["recommended_difficulty"], "Beginner")
        self.assertEqual(fb["source"], "rule_based")
        self.assertTrue(fb["strengths"])
        self.assertTrue(fb["areas_for_improvement"])
        self.assertTrue(fb["next_learning_steps"])

    def test_uses_existing_groq_client_when_available(self):
        payload = {
            "summary": "Solid grasp of Decision Trees with minor overfitting gaps.",
            "strengths": ["Accurate understanding of Gini impurity and node splits."],
            "areas_for_improvement": ["Review pruning and min_samples_leaf constraints."],
            "next_learning_steps": [
                "Practice tuning max_depth on validation data.",
                "Compare single trees against Random Forest.",
            ],
        }
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
        )
        with patch("app.ai.client", return_value=mock_client), patch(
            "app.ai._model_name", return_value="llama-3.3-70b-versatile"
        ):
            fb = generate_learning_feedback("Decision Trees", 72)

        self.assertEqual(fb["source"], "groq")
        self.assertEqual(fb["performance_level"], "Average")
        self.assertEqual(fb["recommended_difficulty"], "Intermediate")
        self.assertEqual(fb["strengths"], payload["strengths"])
        self.assertEqual(fb["areas_for_improvement"], payload["areas_for_improvement"])
        self.assertEqual(fb["next_learning_steps"], payload["next_learning_steps"])

    def test_falls_back_cleanly_if_groq_returns_invalid_json(self):
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="not-json"))]
        )
        with patch("app.ai.client", return_value=mock_client):
            fb = generate_learning_feedback("Neural Networks", 88)

        self.assertEqual(fb["source"], "rule_based")
        self.assertEqual(fb["performance_level"], "Strong")
        self.assertEqual(fb["recommended_difficulty"], "Advanced")
        self.assertTrue(fb["strengths"])
        self.assertTrue(fb["areas_for_improvement"])
        self.assertTrue(fb["next_learning_steps"])


if __name__ == "__main__":
    unittest.main()
