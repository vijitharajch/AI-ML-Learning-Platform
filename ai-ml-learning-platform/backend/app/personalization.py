import math
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

from . import ai

CURRICULUM_TOPICS: List[str] = [
    "Introduction to Machine Learning",
    "Linear Regression",
    "Logistic Regression",
    "Decision Trees",
    "Random Forest",
    "K-Nearest Neighbors",
    "Support Vector Machines",
    "K-Means Clustering",
    "Neural Networks",
    "Model Evaluation",
    "Overfitting and Regularization",
]

ADVANCED_TOPICS: List[str] = [
    "Gradient Boosting and Ensemble Methods",
    "Principal Component Analysis and Dimensionality Reduction",
    "Hyperparameter Tuning and Cross-Validation",
    "Deep Learning Architectures",
]

TOPIC_FOCUS_HINTS: Dict[str, Tuple[str, str]] = {
    "introduction to machine learning": (
        "distinguishing supervised vs. unsupervised tasks and dataset splitting",
        "practicing end-to-end problem framing with train, validation, and test splits",
    ),
    "linear regression": (
        "modeling continuous targets with ordinary least squares and residual metrics",
        "comparing MAE, MSE, RMSE, and R-squared on regression datasets",
    ),
    "logistic regression": (
        "mapping linear scores through the sigmoid function for classification",
        "interpreting precision, recall, F1-score, and ROC-AUC under class imbalance",
    ),
    "decision trees": (
        "splitting nodes with Gini impurity or entropy while controlling depth",
        "tuning max_depth, min_samples_leaf, and pruning to prevent overfitting",
    ),
    "random forest": (
        "reducing variance by bagging trees with random feature subsets",
        "analyzing feature importances and out-of-bag error across ensemble sizes",
    ),
    "k-nearest neighbors": (
        "distance-based prediction and sensitivity to feature scaling",
        "testing feature standardization and tuning k via cross-validation",
    ),
    "support vector machines": (
        "maximizing the decision margin around critical support vectors",
        "comparing linear vs. kernel margins and tuning the regularization parameter C",
    ),
    "k-means clustering": (
        "iterative centroid assignment and updates on unlabeled data",
        "evaluating cluster stability across scaling, initialization, and choices of k",
    ),
    "neural networks": (
        "combining weighted layers with nonlinear activation functions",
        "debugging training curves with learning rates, regularization, and dropout",
    ),
    "model evaluation": (
        "preventing data leakage and measuring true generalization",
        "fitting preprocessing steps inside training folds only during cross-validation",
    ),
    "overfitting and regularization": (
        "balancing bias and variance using L1/L2 penalties and validation checks",
        "applying Ridge/Lasso penalties, early stopping, and learning-curve diagnostics",
    ),
}


def _validate_score(score: Union[int, float]) -> float:
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError("Score must be a numeric value between 0 and 100.")
    numeric = float(score)
    if math.isnan(numeric) or math.isinf(numeric) or numeric < 0.0 or numeric > 100.0:
        raise ValueError("Score must be between 0 and 100.")
    return round(numeric, 2)


def _classify_score(score: float) -> str:
    if score >= 80.0:
        return "Strong"
    if score >= 60.0:
        return "Average"
    return "Weak"


def _normalize_topic_scores(topic_scores: Optional[Dict[str, Any]]) -> Dict[str, float]:
    if not topic_scores:
        return {}
    if not isinstance(topic_scores, dict):
        raise ValueError("topic_scores must be a dictionary mapping topic names to percentage scores.")

    normalized: Dict[str, float] = {}
    for raw_topic, raw_value in topic_scores.items():
        topic = str(raw_topic).strip()
        if not topic:
            continue
        if isinstance(raw_value, dict) and "score" in raw_value and "total" in raw_value:
            total = raw_value["total"]
            scored = raw_value["score"]
            if isinstance(total, bool) or not isinstance(total, (int, float)) or total <= 0:
                raise ValueError(f"Invalid total for topic '{topic}'.")
            if isinstance(scored, bool) or not isinstance(scored, (int, float)) or scored < 0 or scored > total:
                raise ValueError(f"Invalid score for topic '{topic}'.")
            pct = (float(scored) / float(total)) * 100.0
        elif isinstance(raw_value, (list, tuple)):
            if not raw_value:
                continue
            validated_items = [_validate_score(v) for v in raw_value]
            pct = sum(validated_items) / len(validated_items)
        else:
            pct = _validate_score(raw_value)
        normalized[topic] = _validate_score(pct)
    return normalized


def _extract_server_questions(questions: Any) -> List[Dict[str, Any]]:
    if questions is None:
        return []
    if isinstance(questions, dict) and "questions" in questions:
        questions = questions["questions"]
    if not isinstance(questions, Sequence) or isinstance(questions, (str, bytes)):
        raise ValueError("questions must be a sequence of server-generated question dictionaries.")
    return list(questions)


def _extract_user_choice(raw_answer: Any, options: List[str]) -> Optional[int]:
    """Extract only the user's selected option index, ignoring any frontend-supplied answer key."""
    candidate = raw_answer
    if isinstance(raw_answer, dict):
        for key in ("selected", "selected_index", "selected_option", "user_answer", "choice", "value"):
            if key in raw_answer:
                candidate = raw_answer[key]
                break
        else:
            return None

    if candidate is None or isinstance(candidate, bool):
        return None
    if isinstance(candidate, int):
        return candidate if 0 <= candidate < len(options) else None
    if isinstance(candidate, str):
        text = candidate.strip()
        if not text:
            return None
        if text in options:
            return options.index(text)
        if text.isdigit():
            idx = int(text)
            return idx if 0 <= idx < len(options) else None
    return None


def _normalize_user_answers(user_answers: Any, total_questions: int) -> List[Any]:
    if user_answers is None:
        return [None] * total_questions
    if isinstance(user_answers, dict):
        return [
            user_answers.get(i, user_answers.get(str(i)))
            for i in range(total_questions)
        ]
    if isinstance(user_answers, Iterable) and not isinstance(user_answers, (str, bytes)):
        answers_list = list(user_answers)
        padded = answers_list[:total_questions]
        if len(padded) < total_questions:
            padded.extend([None] * (total_questions - len(padded)))
        return padded
    raise ValueError("user_answers must be a list/sequence or an index-keyed dictionary.")


def evaluate_quiz(questions: Any, user_answers: Any) -> Dict[str, Any]:
    """Evaluate user answers strictly against server-generated quiz questions."""
    server_questions = _extract_server_questions(questions)
    total_questions = len(server_questions)
    submitted = _normalize_user_answers(user_answers, total_questions)

    correct_count = 0
    incorrect_count = 0
    question_feedback: List[Dict[str, Any]] = []

    for idx, q in enumerate(server_questions):
        if not isinstance(q, dict):
            raise ValueError(f"Question at index {idx} must be a dictionary.")

        options = [str(opt) for opt in q.get("options", [])]
        correct_idx = q.get("answer")
        if isinstance(correct_idx, bool) or not isinstance(correct_idx, int) or not (0 <= correct_idx < len(options)):
            raise ValueError(f"Question at index {idx} is missing a valid server-generated answer index.")

        selected_idx = _extract_user_choice(submitted[idx], options)
        is_correct = selected_idx == correct_idx

        if is_correct:
            correct_count += 1
            feedback_msg = "Correct."
        elif selected_idx is None:
            incorrect_count += 1
            feedback_msg = f"Unanswered. The correct answer is '{options[correct_idx]}'."
        else:
            incorrect_count += 1
            feedback_msg = (
                f"Incorrect. You selected '{options[selected_idx]}', "
                f"but the correct answer is '{options[correct_idx]}'."
            )

        question_feedback.append(
            {
                "question_index": idx,
                "question": str(q.get("question", "")),
                "options": options,
                "user_answer": selected_idx,
                "user_answer_text": options[selected_idx] if selected_idx is not None else None,
                "correct_answer": correct_idx,
                "correct_answer_text": options[correct_idx],
                "is_correct": is_correct,
                "feedback": feedback_msg,
                "explanation": str(q.get("explanation", "")),
            }
        )

    percentage_score = round((correct_count / total_questions) * 100.0, 2) if total_questions > 0 else 0.0

    return {
        "total_questions": total_questions,
        "correct_answers": correct_count,
        "incorrect_answers": incorrect_count,
        "percentage_score": percentage_score,
        "question_feedback": question_feedback,
    }


def identify_weak_topics(topic_scores: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Classify topics into Strong (>=80%), Average (60-79%), and Weak (<60%)."""
    normalized = _normalize_topic_scores(topic_scores)

    weak_pairs: List[Tuple[str, float]] = []
    average_pairs: List[Tuple[str, float]] = []
    strong_pairs: List[Tuple[str, float]] = []
    classifications: Dict[str, Dict[str, Any]] = {}

    for topic, score in normalized.items():
        label = _classify_score(score)
        classifications[topic] = {"score": score, "classification": label}
        if label == "Weak":
            weak_pairs.append((topic, score))
        elif label == "Average":
            average_pairs.append((topic, score))
        else:
            strong_pairs.append((topic, score))

    weak_pairs.sort(key=lambda item: (item[1], item[0].lower()))
    average_pairs.sort(key=lambda item: (item[1], item[0].lower()))
    strong_pairs.sort(key=lambda item: (-item[1], item[0].lower()))

    overall_avg = round(sum(normalized.values()) / len(normalized), 2) if normalized else 0.0

    return {
        "weak_topics": [topic for topic, _ in weak_pairs],
        "average_topics": [topic for topic, _ in average_pairs],
        "strong_topics": [topic for topic, _ in strong_pairs],
        "classifications": classifications,
        "summary": {
            "total_topics": len(normalized),
            "weak_count": len(weak_pairs),
            "average_count": len(average_pairs),
            "strong_count": len(strong_pairs),
            "overall_average": overall_avg,
        },
    }


def recommend_difficulty(score: Union[int, float]) -> str:
    """Map a percentage score to Beginner (<50%), Intermediate (50-79%), or Advanced (>=80%)."""
    numeric = _validate_score(score)
    if numeric < 50.0:
        return "Beginner"
    if numeric < 80.0:
        return "Intermediate"
    return "Advanced"


def resolve_adaptive_difficulty(
    topic_scores: Optional[Dict[str, Any]],
    topic: Optional[str] = None,
    default_level: str = "beginner",
) -> str:
    """Determine lowercase difficulty ('beginner'|'intermediate'|'advanced') from learner performance."""
    normalized = _normalize_topic_scores(topic_scores)
    if not normalized:
        return ai.normalize_level(default_level)

    if topic:
        target = topic.strip().lower()
        for key, score in normalized.items():
            if key.strip().lower() == target:
                return recommend_difficulty(score).lower()

    overall_avg = sum(normalized.values()) / len(normalized)
    return recommend_difficulty(overall_avg).lower()


def _pick_advanced_progression_topic(attempted_topics: Iterable[str]) -> Tuple[str, str]:
    attempted_lower = {t.strip().lower(): t for t in attempted_topics}
    curriculum_lower = [t.lower() for t in CURRICULUM_TOPICS]

    highest_mastered_idx = -1
    for idx, topic_key in enumerate(curriculum_lower):
        if topic_key in attempted_lower:
            highest_mastered_idx = idx

    for idx in range(highest_mastered_idx + 1, len(CURRICULUM_TOPICS)):
        candidate = CURRICULUM_TOPICS[idx]
        if candidate.lower() not in attempted_lower:
            return (
                candidate,
                f"All attempted topics are Strong (>=80%). Progress to {candidate} to build more advanced ML mastery.",
            )

    for candidate in CURRICULUM_TOPICS:
        if candidate.lower() not in attempted_lower:
            return (
                candidate,
                f"All attempted topics are Strong (>=80%). Explore {candidate} next to broaden your core ML foundation.",
            )

    for candidate in ADVANCED_TOPICS:
        if candidate.lower() not in attempted_lower:
            return (
                candidate,
                f"All core curriculum topics are Strong (>=80%). Advance to {candidate} for deeper applied challenge.",
            )

    return (
        ADVANCED_TOPICS[0],
        f"All topics are Strong (>=80%). Continue advancing with {ADVANCED_TOPICS[0]} projects and edge-case analysis.",
    )


def recommend_next_topic(topic_scores: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Recommend the weakest topic first, or a more advanced topic if all topics are strong."""
    normalized = _normalize_topic_scores(topic_scores)
    if not normalized:
        starter = CURRICULUM_TOPICS[0]
        reason = f"No topic scores recorded yet. Start with {starter} to establish core ML fundamentals."
        return {
            "recommended_topic": starter,
            "reason": reason,
            "priority": "starter",
            "recommended_difficulty": "Beginner",
            "all_topics_strong": False,
            "recommendations": [
                {
                    "topic": starter,
                    "score": None,
                    "classification": "Unattempted",
                    "reason": reason,
                }
            ],
        }

    ordered = sorted(normalized.items(), key=lambda item: (item[1], item[0].lower()))
    weakest_topic, weakest_score = ordered[0]
    weakest_class = _classify_score(weakest_score)

    recommendations: List[Dict[str, Any]] = []
    for topic, score in ordered:
        classification = _classify_score(score)
        if classification == "Weak":
            item_reason = (
                f"{topic} scored {score}% (Weak, below 60%). Prioritize reviewing core concepts before advancing."
            )
        elif classification == "Average":
            item_reason = (
                f"{topic} scored {score}% (Average, 60%-79%). Practice targeted problems to reach Strong (>=80%) mastery."
            )
        else:
            item_reason = (
                f"{topic} scored {score}% (Strong, >=80%). Maintain mastery and apply concepts to harder scenarios."
            )
        recommendations.append(
            {
                "topic": topic,
                "score": score,
                "classification": classification,
                "reason": item_reason,
            }
        )

    if weakest_class != "Strong":
        if weakest_class == "Weak":
            reason = (
                f"Recommended first because {weakest_topic} has the lowest score ({weakest_score}%), "
                "which is below the 60% Weak threshold."
            )
            priority = "remedial"
        else:
            reason = (
                f"Recommended first because {weakest_topic} is currently your lowest-scoring topic "
                f"({weakest_score}%, Average) and needs reinforcement to reach Strong (>=80%) mastery."
            )
            priority = "reinforcement"

        return {
            "recommended_topic": weakest_topic,
            "reason": reason,
            "priority": priority,
            "recommended_difficulty": recommend_difficulty(weakest_score),
            "all_topics_strong": False,
            "recommendations": recommendations,
        }

    next_topic, advancement_reason = _pick_advanced_progression_topic(normalized.keys())
    advancement_item = {
        "topic": next_topic,
        "score": None,
        "classification": "Advancement",
        "reason": advancement_reason,
    }
    return {
        "recommended_topic": next_topic,
        "reason": advancement_reason,
        "priority": "advancement",
        "recommended_difficulty": "Advanced",
        "all_topics_strong": True,
        "recommendations": [advancement_item] + recommendations,
    }


def _clean_str_list(value: Any) -> List[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _rule_based_feedback(topic: str, score: float, performance_level: str, difficulty: str) -> Dict[str, Any]:
    topic_key = topic.strip().lower()
    core_focus, applied_focus = TOPIC_FOCUS_HINTS.get(
        topic_key,
        (
            f"core concepts and assumptions of {topic}",
            f"practical workflows, evaluation metrics, and edge cases in {topic}",
        ),
    )

    if performance_level == "Weak":
        summary = (
            f"Your score of {score}% on {topic} indicates foundational gaps that should be addressed at the {difficulty} level."
        )
        strengths = [
            f"You completed an assessment on {topic}, establishing a concrete baseline ({score}%) to measure progress.",
        ]
        areas_for_improvement = [
            f"Strengthen understanding of {core_focus}.",
            f"Review common misconceptions and incorrect quiz explanations for {topic}.",
        ]
        next_learning_steps = [
            f"Study {topic} at the {difficulty} level focusing on intuition and worked examples.",
            f"Practice {applied_focus}.",
            f"Retake a {difficulty} quiz on {topic} aiming for at least 60% before moving on.",
        ]
    elif performance_level == "Average":
        summary = (
            f"Your score of {score}% on {topic} shows a working grasp with room to solidify {difficulty}-level mastery."
        )
        strengths = [
            f"You demonstrated foundational familiarity with {core_focus} ({score}%).",
        ]
        areas_for_improvement = [
            f"Close remaining gaps around {applied_focus}.",
            f"Improve consistency on nuance, assumptions, and trade-offs in {topic}.",
        ]
        next_learning_steps = [
            f"Work through {difficulty} exercises on {topic} and verify why each alternative option is wrong.",
            f"Focus on {applied_focus}.",
            f"Retest on {topic} until you consistently score 80% or above.",
        ]
    else:
        summary = (
            f"Strong performance ({score}%) on {topic}! You are ready for {difficulty} challenges and deeper applications."
        )
        strengths = [
            f"High accuracy ({score}%) across {core_focus}.",
            f"Solid readiness to tackle {difficulty} problem-solving in {topic}.",
        ]
        areas_for_improvement = [
            f"Push deeper into edge cases, failure modes, and production trade-offs for {topic}.",
        ]
        next_learning_steps = [
            f"Attempt {difficulty} scenarios involving {applied_focus}.",
            "Connect this topic to downstream algorithms or more advanced topics in the curriculum.",
        ]

    return {
        "topic": topic,
        "score": score,
        "performance_level": performance_level,
        "recommended_difficulty": difficulty,
        "summary": summary,
        "strengths": strengths,
        "areas_for_improvement": areas_for_improvement,
        "next_learning_steps": next_learning_steps,
        "source": "rule_based",
    }


def generate_learning_feedback(topic: str, score: Union[int, float]) -> Dict[str, Any]:
    """Generate structured learning feedback using Groq when a safe AI client is configured, else rule-based."""
    topic_name = (topic or "").strip() or "Machine Learning"
    validated_score = _validate_score(score)
    performance_level = _classify_score(validated_score)
    difficulty = recommend_difficulty(validated_score)
    fallback = _rule_based_feedback(topic_name, validated_score, performance_level, difficulty)

    chat_json_fn = getattr(ai, "chat_json", None)
    if not callable(chat_json_fn):
        return fallback

    try:
        prompt = (
            f"Analyze a Machine Learning student's performance on '{topic_name}'. "
            f"Score: {validated_score}% (classification: {performance_level}, recommended difficulty: {difficulty}). "
            'Return strict JSON only with keys: "summary" (string), '
            '"strengths" (array of 1-3 concise strings), '
            '"areas_for_improvement" (array of 1-3 concise strings), '
            '"next_learning_steps" (array of 2-3 concise actionable strings).'
        )
        parsed = chat_json_fn(
            "You are an accurate ML learning coach. Return strict JSON only.",
            prompt,
            temperature=0.3,
        )
        if not isinstance(parsed, dict):
            return fallback

        summary = str(parsed.get("summary", "")).strip()
        strengths = _clean_str_list(parsed.get("strengths"))
        areas = _clean_str_list(parsed.get("areas_for_improvement"))
        steps = _clean_str_list(parsed.get("next_learning_steps"))

        if not (summary and strengths and areas and steps):
            return fallback

        return {
            "topic": topic_name,
            "score": validated_score,
            "performance_level": performance_level,
            "recommended_difficulty": difficulty,
            "summary": summary,
            "strengths": strengths,
            "areas_for_improvement": areas,
            "next_learning_steps": steps,
            "source": "groq",
        }
    except Exception:
        return fallback
