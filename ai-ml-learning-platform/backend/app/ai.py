import json
import logging
import os
import re
from typing import Any

from openai import OpenAI

logger = logging.getLogger("learnml.ai")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_OPENAI_MODEL = "gpt-4.1-mini"
MAX_QUIZ_ATTEMPTS = 3

LEVEL_GUIDANCE = {
    "beginner": (
        "Use everyday analogies, intuitive explanations, minimal jargon, and short, "
        "heavily commented Python examples. Define technical terms."
    ),
    "intermediate": (
        "Balance intuition with mathematical formulas, practical workflows, and trade-offs. "
        "Use clean scikit-learn or NumPy examples."
    ),
    "advanced": (
        "Focus on mathematical derivations, optimization behavior, bias-variance and "
        "generalization trade-offs, computational complexity, and production edge cases."
    ),
}

PREFERENCE_GUIDANCE = {
    "text": "Use clear Markdown headings, structured explanations, examples, and key takeaways.",
    "code": (
        "Lead with a complete runnable Python implementation with inline comments, then "
        "explain inputs, outputs, and common pitfalls. Never claim code was executed."
    ),
    "visual": (
        "Include a concise Mermaid diagram in a ```mermaid fenced code block "
        "using flowchart TD or graph TD, followed by a visual explanation."
    ),
    "audio": (
        "Use natural conversational language suitable for text-to-speech: short sentences, "
        "smooth transitions, and no dense tables."
    ),
}

TOPIC_SAMPLE_QUESTIONS = {
    "introduction to machine learning": [
        {
            "question": "Which statement best describes supervised learning?",
            "options": [
                "Learning a mapping from input features to known target labels",
                "Grouping unlabeled records without a target variable",
                "Hardcoding every decision rule manually",
                "Deleting validation data before training",
            ],
            "answer": 0,
            "explanation": "Supervised learning trains on labeled examples where inputs are paired with target outputs.",
        },
        {
            "question": "Why split a dataset into training, validation, and test sets?",
            "options": [
                "To tune choices on validation data and measure generalization on unseen test data",
                "To increase training data threefold",
                "To guarantee zero prediction error",
                "To eliminate data cleaning",
            ],
            "answer": 0,
            "explanation": "Separate datasets help prevent optimistic evaluation bias.",
        },
    ],
    "linear regression": [
        {
            "question": "What does Ordinary Least Squares minimize?",
            "options": [
                "The sum of squared residuals",
                "The number of tree splits",
                "The cosine distance between clusters",
                "The number of support vectors",
            ],
            "answer": 0,
            "explanation": "OLS minimizes squared differences between predicted and actual values.",
        },
        {
            "question": "Which metric is commonly used for regression?",
            "options": ["RMSE", "Confusion matrix", "ROC-AUC", "Gini impurity"],
            "answer": 0,
            "explanation": "RMSE measures prediction error in the target's units.",
        },
    ],
    "logistic regression": [
        {
            "question": "What is the role of the sigmoid function in binary logistic regression?",
            "options": [
                "Maps a linear score to a probability between 0 and 1",
                "Groups unlabeled data into clusters",
                "Prunes decision trees",
                "Standardizes features",
            ],
            "answer": 0,
            "explanation": "The sigmoid function converts a real-valued score into a probability.",
        },
        {
            "question": "Why can accuracy be misleading for imbalanced classification?",
            "options": [
                "Predicting only the majority class can produce high accuracy",
                "Accuracy cannot be computed for binary targets",
                "Accuracy requires unlabeled data",
                "Accuracy ignores true negatives",
            ],
            "answer": 0,
            "explanation": "Precision, recall, and F1-score can better reveal minority-class performance.",
        },
    ],
    "decision trees": [
        {
            "question": "What do Gini impurity and entropy measure?",
            "options": [
                "How mixed the class labels are within a node",
                "The learning rate",
                "Distance to the nearest neighbor",
                "The number of neural network layers",
            ],
            "answer": 0,
            "explanation": "They measure class impurity when choosing classification tree splits.",
        },
        {
            "question": "Which hyperparameter helps prevent decision tree overfitting?",
            "options": [
                "Limiting max_depth",
                "Removing validation data",
                "Increasing polynomial degree",
                "Disabling pruning",
            ],
            "answer": 0,
            "explanation": "Limiting tree depth reduces the risk of memorizing training noise.",
        },
    ],
    "random forest": [
        {
            "question": "How does Random Forest reduce variance?",
            "options": [
                "By averaging predictions across trees trained on bootstrap samples and random feature subsets",
                "By training one deep tree",
                "By replacing categorical features with zeros",
                "By removing nonlinear splits",
            ],
            "answer": 0,
            "explanation": "Combining less-correlated trees reduces prediction variance.",
        }
    ],
    "k-nearest neighbors": [
        {
            "question": "Why is feature scaling important for KNN?",
            "options": [
                "Large numeric ranges can dominate distance calculations",
                "KNN uses backpropagation",
                "Scaling converts KNN into clustering",
                "KNN cannot accept numeric inputs",
            ],
            "answer": 0,
            "explanation": "Distance calculations are affected by differences in feature scales.",
        }
    ],
    "support vector machines": [
        {
            "question": "What does a linear SVM optimize?",
            "options": [
                "Maximizing the margin between the decision boundary and closest support vectors",
                "Minimizing the number of clusters",
                "Maximizing tree depth",
                "Reducing features to exactly one",
            ],
            "answer": 0,
            "explanation": "SVM finds a maximum-margin separating hyperplane.",
        }
    ],
    "k-means clustering": [
        {
            "question": "What happens in each K-Means iteration?",
            "options": [
                "Assign points to nearest centroids and update centroids using cluster means",
                "Predict labels using sigmoid",
                "Vote using decision trees",
                "Update weights using cross-entropy",
            ],
            "answer": 0,
            "explanation": "K-Means alternates assignment and centroid recomputation.",
        }
    ],
    "neural networks": [
        {
            "question": "Why do neural networks use nonlinear activation functions?",
            "options": [
                "Without nonlinearities, stacked linear layers collapse into one linear transformation",
                "Activations remove the need for data",
                "Activations convert supervised tasks into clustering",
                "Activations guarantee convexity",
            ],
            "answer": 0,
            "explanation": "Nonlinear activations allow networks to learn complex functions.",
        }
    ],
    "model evaluation": [
        {
            "question": "What causes data leakage during preprocessing?",
            "options": [
                "Fitting scalers or encoders on the entire dataset before splitting",
                "Saving model weights",
                "Using cross-validation on training folds",
                "Evaluating on held-out test data",
            ],
            "answer": 0,
            "explanation": "Test information leaks into training when preprocessing is fitted on all data.",
        }
    ],
    "overfitting and regularization": [
        {
            "question": "What is the primary goal of L1 or L2 regularization?",
            "options": [
                "Penalize large model weights and reduce overfitting",
                "Force training error to zero",
                "Increase variance",
                "Skip cross-validation",
            ],
            "answer": 0,
            "explanation": "Regularization limits model complexity to improve generalization.",
        }
    ],
}

TOPIC_MERMAID_FALLBACKS = {
    "linear regression": {
        "beginner": """flowchart TD
    A[Input Features X] --> B[Multiply by Weights and Add Bias]
    B --> C[Predicted Value]
    C --> D[Compare with Actual Target]
    D --> E[Calculate Squared Error]
    E --> F[Adjust Weights to Reduce Error]""",
        "intermediate": """flowchart TD
    A[Training Features] --> B[Linear Hypothesis]
    B --> C[Compute Residuals]
    C --> D[Minimize Mean Squared Error]
    D --> E[Fit Model Parameters]
    E --> F[Evaluate RMSE and R-squared]""",
        "advanced": """flowchart TD
    A[Design Matrix] --> B[Check Collinearity and Conditioning]
    B --> C[Linear Predictor]
    C --> D[Objective with Optional L1 or L2 Penalty]
    D --> E[Fit with QR SVD or Gradient Descent]
    E --> F[Residual Diagnostics]
    F --> G[Held-Out Generalization Check]""",
    },
    "decision trees": {
        "beginner": """flowchart TD
    A[Training Examples] --> B[Choose Best Feature Split]
    B --> C{Condition True?}
    C -->|Yes| D[Left Child]
    C -->|No| E[Right Child]
    D --> F[Repeat Until Leaf]
    E --> F
    F --> G[Make Prediction]""",
        "intermediate": """flowchart TD
    A[Node Dataset] --> B[Evaluate Feature Thresholds]
    B --> C[Compute Gini or Entropy Reduction]
    C --> D{Stopping Criteria Met?}
    D -->|Yes| E[Create Leaf]
    D -->|No| F[Split into Children]
    F --> A
    E --> G[Validate and Prune]""",
        "advanced": """flowchart TD
    A[Current Partition] --> B[Search Feature and Threshold]
    B --> C[Compute Weighted Child Impurity]
    C --> D{Gain and Constraints Satisfied?}
    D -->|No| E[Terminal Leaf]
    D -->|Yes| F[Recurse on Partitions]
    F --> G[Cost Complexity Pruning]
    G --> H[Cross Validation Selection]""",
    },
    "neural networks": {
        "beginner": """flowchart TD
    A[Input Features] --> B[Hidden Layer Weighted Sum]
    B --> C[Activation Function]
    C --> D[Output Prediction]
    D --> E[Calculate Loss]
    E --> F[Backpropagation Updates Weights]
    F --> B""",
        "intermediate": """flowchart TD
    A[Mini Batch Inputs] --> B[Forward Pass]
    B --> C[Nonlinear Activation]
    C --> D[Output and Loss]
    D --> E[Backpropagation Gradients]
    E --> F[Optimizer Update]
    F --> G{Validation Improving?}
    G -->|Yes| A
    G -->|No| H[Early Stopping or Regularization]""",
        "advanced": """flowchart TD
    A[Normalized Mini Batch] --> B[Affine Transform]
    B --> C[Activation and Dropout]
    C --> D[Task Loss and Weight Decay]
    D --> E[Reverse Mode Autodiff]
    E --> F[Gradient Clipping and Optimizer]
    F --> G[Monitor Generalization and Gradients]""",
    },
    "k-means": {
        "beginner": """flowchart TD
    A[Unlabeled Data] --> B[Choose Number of Clusters]
    B --> C[Initialize Centroids]
    C --> D[Assign Points to Nearest Centroid]
    D --> E[Update Centroids]
    E --> F{Centroids Still Moving?}
    F -->|Yes| D
    F -->|No| G[Final Clusters]""",
        "intermediate": """flowchart TD
    A[Scale Features] --> B[Initialize Centroids]
    B --> C[Assign Points by Distance]
    C --> D[Recompute Centroid Means]
    D --> E{Converged?}
    E -->|No| C
    E -->|Yes| F[Evaluate Clustering Quality]""",
        "advanced": """flowchart TD
    A[Scaled Feature Matrix] --> B[Probabilistic Seeding]
    B --> C[Assign to Nearest Centroid]
    C --> D[Update Cluster Means]
    D --> E{Objective Change Above Tolerance?}
    E -->|Yes| C
    E -->|No| F[Compare Restarts and Cluster Scores]""",
    },
    "random forest": {
        "beginner": """flowchart TD
    A[Training Dataset] --> B[Create Bootstrap Samples]
    B --> C[Train Tree One]
    B --> D[Train Tree Two]
    B --> E[Train More Trees]
    C --> F[Combine Predictions]
    D --> F
    E --> F
    F --> G[Final Prediction]""",
        "intermediate": """flowchart TD
    A[Training Data] --> B[Bootstrap Resampling]
    B --> C[Grow Trees with Random Feature Subsets]
    C --> D[Aggregate Votes or Means]
    D --> E[Estimate Out of Bag Error]
    E --> F[Evaluate Generalization]""",
        "advanced": """flowchart TD
    A[Dataset] --> B[Draw Bootstrap Samples]
    B --> C[Sample Features at Each Split]
    C --> D[Optimize Node Impurity]
    D --> E[Aggregate Trees]
    E --> F[Inspect OOB Error and Feature Importance]""",
    },
    "logistic regression": {
        "beginner": """flowchart TD
    A[Input Features] --> B[Compute Weighted Sum]
    B --> C[Apply Sigmoid]
    C --> D[Probability Between Zero and One]
    D --> E{Above Threshold?}
    E -->|Yes| F[Predict Class One]
    E -->|No| G[Predict Class Zero]"""
    },
    "k-nearest neighbors": {
        "beginner": """flowchart TD
    A[Scale Numeric Features] --> B[Receive Query Point]
    B --> C[Compute Distances]
    C --> D[Select K Nearest Neighbors]
    D --> E[Majority Vote or Mean]"""
    },
    "support vector machines": {
        "beginner": """flowchart TD
    A[Labeled Training Points] --> B[Optional Kernel Mapping]
    B --> C[Find Maximum Margin Hyperplane]
    C --> D[Identify Support Vectors]
    D --> E[Classify New Points]"""
    },
    "model evaluation": {
        "beginner": """flowchart TD
    A[Full Dataset] --> B[Split Train Validation and Test]
    B --> C[Fit Preprocessing on Train Only]
    C --> D[Train and Tune]
    D --> E[Evaluate on Untouched Test Set]"""
    },
    "overfitting and regularization": {
        "beginner": """flowchart TD
    A[Compare Training and Validation Error] --> B{Large Gap?}
    B -->|Yes| C[Apply Regularization or Simplify]
    B -->|No| D[Model Generalizes Well]
    C --> E[Reevaluate on Validation Data]"""
    },
}

def _clean_env(name: str, default: str = "") -> str:
    value = os.getenv(name, default)
    if not isinstance(value, str):
        return default
    return value.strip().strip('"').strip("'").strip()

def _sanitize_error_text(exc: Exception) -> str:
    message = f"{type(exc).__name__}: {exc}"
    message = re.sub(r"\b(?:gsk_|sk-)[A-Za-z0-9_-]{8,}\b", "[REDACTED_KEY]", message)
    return message[:240]

def _groq_base_url() -> str:
    value = (_clean_env("GROQ_BASE_URL") or GROQ_BASE_URL).rstrip("/")
    if value.endswith("/chat/completions"):
        value = value[:-len("/chat/completions")]
    return value or GROQ_BASE_URL

def ai_provider() -> str:
    # Groq is preferred when both keys are configured.
    if _clean_env("GROQ_API_KEY"):
        return "groq"
    if _clean_env("OPENAI_API_KEY"):
        return "openai"
    return "demo"

def is_ai_configured() -> bool:
    return ai_provider() != "demo"

def model_name() -> str:
    provider = ai_provider()
    if provider == "groq":
        return _clean_env("GROQ_MODEL") or DEFAULT_GROQ_MODEL
    if provider == "openai":
        return _clean_env("OPENAI_MODEL") or DEFAULT_OPENAI_MODEL
    return "demo"

def client():
    provider = ai_provider()
    try:
        if provider == "groq":
            return OpenAI(
                api_key=_clean_env("GROQ_API_KEY"),
                base_url=_groq_base_url(),
                timeout=45.0,
                max_retries=1,
            )
        if provider == "openai":
            return OpenAI(
                api_key=_clean_env("OPENAI_API_KEY"),
                timeout=45.0,
                max_retries=1,
            )
    except Exception as exc:
        logger.warning(
            "%s client initialization failed: %s",
            provider.upper(),
            _sanitize_error_text(exc),
        )
    return None

def normalize_level(level, default: str = "beginner") -> str:
    if not isinstance(level, str):
        return default
    value = level.strip().lower()
    return value if value in LEVEL_GUIDANCE else default

def _lookup_topic_score(topic_averages, topic):
    if not isinstance(topic_averages, dict) or not isinstance(topic, str):
        return None
    target = topic.strip().lower()
    for key, value in topic_averages.items():
        if str(key).strip().lower() == target:
            try:
                return float(value)
            except (TypeError, ValueError):
                return None
    return None

def _format_learner_profile(learner_profile) -> str:
    if not isinstance(learner_profile, dict):
        return ""
    parts = []
    average = learner_profile.get("overall_average")
    if average is not None:
        try:
            parts.append(f"Overall quiz average: {float(average):.1f}%.")
        except (TypeError, ValueError):
            pass
    for key, label in (
        ("weak_topics", "Topics needing reinforcement"),
        ("strong_topics", "Stronger topics"),
        ("low_rated_topics", "Topics with lower learner satisfaction"),
    ):
        values = learner_profile.get(key)
        if isinstance(values, list):
            cleaned = [x.strip() for x in values[:3] if isinstance(x, str) and x.strip()]
            if cleaned:
                parts.append(f"{label}: {', '.join(cleaned)}.")
    preferred = learner_profile.get("preferred_format")
    if isinstance(preferred, str) and preferred.strip():
        parts.append(f"Preferred learning format: {preferred.strip()}.")
    return " ".join(parts)

def _demo_tutor(message, level, preference, context="", learner_profile=None) -> str:
    level = normalize_level(level)
    preference = preference if preference in PREFERENCE_GUIDANCE else "text"
    notes = {
        "beginner": "Focus on core intuition, everyday analogies, and simple terminology.",
        "intermediate": "Connect intuition to formulas, practical workflows, and trade-offs.",
        "advanced": "Examine mathematical assumptions, optimization, and failure modes.",
    }
    lines = [
        f"## Demo explanation: {message}",
        "",
        f"This is a local demonstration at **{level}** level for **{preference}** learning. {notes[level]}",
    ]
    if preference == "code":
        lines.extend([
            "",
            "```python",
            "# Demo scaffold: replace X and y with your dataset.",
            "from sklearn.model_selection import train_test_split",
            "X_train, X_test, y_train, y_test = train_test_split(",
            "    X, y, test_size=0.2, random_state=42",
            ")",
            "```",
        ])
    elif preference == "visual":
        diagram = _fallback_mermaid(message, level)["mermaid"]
        lines.extend(["", "```mermaid", diagram, "```"])
    elif preference == "audio":
        lines.extend([
            "",
            f"Let us walk through {message} step by step. Start with the intuition, "
            "understand how the model learns from examples, and evaluate it on unseen data.",
        ])
    if isinstance(context, str) and context.strip():
        excerpt = context.split("\n\n")[0][:280]
        lines.extend(["", f"**Course reference:** {excerpt}"])
    profile_note = _format_learner_profile(learner_profile)
    if profile_note:
        lines.extend(["", f"**Personalization context:** {profile_note}"])
    if ai_provider() == "demo":
        lines.extend(["", "Configure GROQ_API_KEY or OPENAI_API_KEY in the backend environment for live AI answers."])
    else:
        lines.extend(["", f"Live {ai_provider().upper()} AI is temporarily unavailable. Check the API key, model, and backend logs."])
    return "\n".join(lines)

def tutor_with_meta(message, level="beginner", preference="text", context="", history=None, learner_profile=None):
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Tutor message must be a non-empty string.")
    if not isinstance(context, str):
        context = ""
    provider = ai_provider()
    active_model = model_name()
    level = normalize_level(level)
    preference = preference.strip().lower() if isinstance(preference, str) else "text"
    if preference not in PREFERENCE_GUIDANCE:
        preference = "text"

    c = client()
    if not c:
        reason = "No API key configured or client initialization failed."
        return {
            "answer": _demo_tutor(message, level, preference, context, learner_profile),
            "source": "demo",
            "provider": provider,
            "model": active_model,
            "is_demo": True,
            "fallback_reason": reason,
        }

    system_prompt = (
        f"You are LearnML, an accurate Machine Learning tutor. Target difficulty: {level}. "
        f"{LEVEL_GUIDANCE[level]} Preferred presentation: {preference}. "
        f"{PREFERENCE_GUIDANCE[preference]} Use supplied course context when relevant. "
        "Never claim code was executed. Distinguish facts from uncertainty."
    )
    messages = [{"role": "system", "content": system_prompt}]
    profile_note = _format_learner_profile(learner_profile)
    if profile_note:
        messages.append({"role": "system", "content": "Learner profile: " + profile_note})
    if context.strip():
        messages.append({"role": "system", "content": "Retrieved course material:\n" + context[:8000]})

    if isinstance(history, list):
        for item in history[-8:]:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content")
            if role in ("user", "assistant") and isinstance(content, str) and content.strip():
                messages.append({"role": role, "content": content[:3000]})
    messages.append({"role": "user", "content": message[:8000]})

    try:
        result = c.chat.completions.create(
            model=active_model,
            messages=messages,
            temperature=0.4,
        )
        answer = result.choices[0].message.content if result.choices else None
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("The AI provider returned an empty tutor response.")
        return {
            "answer": answer,
            "source": provider,
            "provider": provider,
            "model": active_model,
            "is_demo": False,
            "fallback_reason": None,
        }
    except Exception as exc:
        reason = _sanitize_error_text(exc)
        logger.warning(
            "Tutor completion failed; using demo fallback. provider=%s model=%s error=%s",
            provider, active_model, reason,
        )
        return {
            "answer": _demo_tutor(message, level, preference, context, learner_profile),
            "source": "fallback",
            "provider": provider,
            "model": active_model,
            "is_demo": True,
            "fallback_reason": reason,
        }

def tutor(message, level="beginner", preference="text", context="", history=None, learner_profile=None):
    return tutor_with_meta(
        message, level, preference, context, history, learner_profile
    )["answer"]

def _general_sample_questions(topic, level):
    return [
        {
            "question": f"What is a sensible first step when learning {topic}?",
            "options": [
                "Understand its purpose and assumptions",
                "Ignore the data",
                "Always maximize model complexity",
                "Skip evaluation",
            ],
            "answer": 0,
            "explanation": "Understand the problem, assumptions, and intended use before choosing a method.",
        },
        {
            "question": "Why should a model be evaluated on unseen data?",
            "options": [
                "To estimate how well it generalizes",
                "To guarantee 100% accuracy",
                "To avoid preprocessing",
                "To increase training rows",
            ],
            "answer": 0,
            "explanation": "Unseen data helps estimate performance on new examples.",
        },
        {
            "question": "What is data leakage?",
            "options": [
                "Using information unavailable at prediction time",
                "Saving a data backup",
                "Plotting a chart",
                "Scaling training features",
            ],
            "answer": 0,
            "explanation": "Leakage lets information from outside the training process influence model fitting.",
        },
        {
            "question": "Why establish a baseline model?",
            "options": [
                "To create a comparison point",
                "To avoid testing",
                "To guarantee success",
                "To remove labels",
            ],
            "answer": 0,
            "explanation": "A baseline shows whether a more complex model adds value.",
        },
        {
            "question": "What should you do when validation performance is poor?",
            "options": [
                "Inspect data, features, and assumptions",
                "Hide the result",
                "Delete the test set",
                "Always add more layers",
            ],
            "answer": 0,
            "explanation": "Diagnose the workflow before changing model complexity.",
        },
    ]

def sample_quiz(topic, count, level="beginner"):
    topic = topic.strip() if isinstance(topic, str) and topic.strip() else "Machine Learning"
    try:
        count = int(count)
    except (TypeError, ValueError):
        count = 5
    count = max(1, min(count, 20))
    normalized = topic.lower()
    specific = []
    for key, questions in TOPIC_SAMPLE_QUESTIONS.items():
        if key in normalized or normalized in key:
            specific.extend(questions)
    pool = specific + _general_sample_questions(topic, normalize_level(level))
    # Repeat safe general questions with a distinct wording only if caller asks for more
    # than the available bank. This guarantees the requested count in demo mode.
    result = []
    index = 0
    while len(result) < count:
        source = pool[index % len(pool)]
        item = dict(source)
        if index >= len(pool):
            item["question"] = f"{source['question']} (practice variation {index // len(pool) + 1})"
        result.append(item)
        index += 1
    return {"questions": result}

def extract_json_dict(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("The AI provider returned empty JSON content.")
    cleaned = text.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object.")
    return parsed

def _extract_json_payload(text):
    return extract_json_dict(text)

def chat_json(system_prompt, user_prompt, temperature=0.3):
    c = client()
    if not c:
        return None
    result = c.chat.completions.create(
        model=model_name(),
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=temperature,
    )
    if not result.choices:
        raise ValueError("The AI provider returned no completion choices.")
    return extract_json_dict(result.choices[0].message.content)

def _valid_quiz_question(question):
    if not isinstance(question, dict):
        return None
    question_text = question.get("question")
    options = question.get("options")
    answer = question.get("answer")
    explanation = question.get("explanation")
    if not isinstance(question_text, str) or not question_text.strip():
        return None
    if not isinstance(options, list) or len(options) != 4:
        return None
    if any(not isinstance(option, str) or not option.strip() for option in options):
        return None
    if isinstance(answer, bool) or not isinstance(answer, int) or answer not in (0, 1, 2, 3):
        return None
    if not isinstance(explanation, str) or not explanation.strip():
        return None
    return {
        "question": question_text.strip(),
        "options": [option.strip() for option in options],
        "answer": answer,
        "explanation": explanation.strip(),
    }

def quiz(topic, level="beginner", count=5, learner_profile=None, context=""):
    topic = topic.strip() if isinstance(topic, str) and topic.strip() else "Machine Learning"
    try:
        count = max(1, min(int(count), 20))
    except (TypeError, ValueError):
        count = 5
    level = normalize_level(level)
    fallback = sample_quiz(topic, count, level)
    c = client()
    if not c:
        return fallback

    personalization = ""
    if isinstance(learner_profile, dict):
        score = _lookup_topic_score(learner_profile.get("topic_averages"), topic)
        if score is not None and score < 60:
            personalization = (
                f"The learner previously scored {score:.1f}% on this topic. "
                "Emphasize fundamentals and common misconceptions."
            )
        elif score is not None and score >= 80:
            personalization = (
                f"The learner previously scored {score:.1f}% on this topic. "
                "Include applied scenarios, edge cases, and trade-offs."
            )
    context_note = context[:600] if isinstance(context, str) else ""
    valid = []
    seen = set()

    for attempt in range(MAX_QUIZ_ATTEMPTS):
        remaining = count - len(valid)
        if remaining <= 0:
            break
        prompt = (
            f"Create exactly {remaining} multiple-choice questions about {topic} at {level} level. "
            f"{personalization} Course context: {context_note}. "
            'Return JSON only in this shape: {"questions":[{"question":"...","options":["A","B","C","D"],'
            '"answer":0,"explanation":"..."}]}. Exactly four non-empty options; answer must be integer 0-3; '
            "explanation must be non-empty. Do not repeat these existing questions: "
            + json.dumps(sorted(seen))
        )
        try:
            payload = chat_json(
                "Create accurate educational machine-learning quizzes. Return strict JSON only.",
                prompt,
                temperature=0.3,
            )
        except Exception as exc:
            logger.warning("Quiz generation attempt %s failed: %s", attempt + 1, _sanitize_error_text(exc))
            continue
        if not isinstance(payload, dict):
            continue
        questions = payload.get("questions")
        if not isinstance(questions, list):
            continue
        for raw_question in questions:
            question = _valid_quiz_question(raw_question)
            if not question:
                continue
            dedupe_key = re.sub(r"\s+", " ", question["question"].lower()).strip()
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)
            valid.append(question)
            if len(valid) >= count:
                break

    if len(valid) >= count:
        return {"questions": valid[:count]}

    # If the live model returns too few valid questions, complete the quiz with
    # deterministic local questions rather than returning HTTP 500.
    for question in fallback["questions"]:
        key = re.sub(r"\s+", " ", question["question"].lower()).strip()
        if key not in seen:
            valid.append(question)
            seen.add(key)
        if len(valid) >= count:
            break
    if len(valid) < count:
        # sample_quiz guarantees count, but this is a defensive final safeguard.
        extra = sample_quiz(topic, count + len(valid), level)["questions"]
        for question in extra:
            key = re.sub(r"\s+", " ", question["question"].lower()).strip()
            if key not in seen:
                valid.append(question)
                seen.add(key)
            if len(valid) >= count:
                break
    return {"questions": valid[:count]}

_UNSAFE_MERMAID_PATTERNS = (
    r"<\s*script", r"</\s*script", r"<\s*iframe",
    r"javascript\s*:", r"vbscript\s*:", r"data\s*:\s*text/html",
    r"\bon\w+\s*=", r"^\s*click\s+.*\bhref\b",
)

def _strip_mermaid_fences(text):
    if not isinstance(text, str):
        return ""
    cleaned = text.strip()
    match = re.search(r"```(?:mermaid)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else cleaned

def sanitize_mermaid(text):
    cleaned = _strip_mermaid_fences(text)
    safe_lines = []
    for raw_line in cleaned.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        if any(re.search(pattern, line, flags=re.IGNORECASE) for pattern in _UNSAFE_MERMAID_PATTERNS):
            continue
        line = re.sub(r"<[^>]+>", "", line).strip()
        if line:
            safe_lines.append(line)
    return "\n".join(safe_lines)


def validate_mermaid(mermaid_text):
    if not isinstance(mermaid_text, str) or not mermaid_text:
        return False

    if len(mermaid_text) > 6000:
        return False

    if any(
        re.search(pattern, mermaid_text, flags=re.IGNORECASE | re.MULTILINE)
        for pattern in _UNSAFE_MERMAID_PATTERNS
    ):
        return False

    lines = [
        line.strip()
        for line in mermaid_text.splitlines()
        if line.strip()
    ]

    if len(lines) < 2:
        return False

    if not re.match(
        r"^(flowchart|graph)\s+(TD|TB|BT|RL|LR)\b",
        lines[0],
    ):
        return False

    # Reject unsupported or malformed node definitions.
    if not re.search(r"-->|---|-\.->|==>", "\n".join(lines[1:])):
        return False

    # Reject unquoted parentheses in square-bracket node labels.
    for line in lines[1:]:
        if "[" in line and "]" in line:
            label_match = re.search(r"\[(.*?)\]", line)

            if label_match:
                label = label_match.group(1)
                if "(" in label or ")" in label:
                    return False

    return True


def _fallback_mermaid(topic, level="beginner"):
    level = normalize_level(level)
    normalized = topic.strip().lower() if isinstance(topic, str) else ""
    aliases = {
        "k-means clustering": "k-means",
        "kmeans": "k-means",
        "k means": "k-means",
        "random forests": "random forest",
        "decision tree": "decision trees",
        "neural network": "neural networks",
    }
    key = aliases.get(normalized, normalized)
    entry = TOPIC_MERMAID_FALLBACKS.get(key)
    if entry is None:
        for candidate, diagrams in TOPIC_MERMAID_FALLBACKS.items():
            if candidate in key or key in candidate:
                entry = diagrams
                break
    if entry:
        diagram = entry.get(level) or entry.get("beginner") or next(iter(entry.values()))
        return {"mermaid": diagram, "source": "fallback"}
    safe_topic = re.sub(r"[^A-Za-z0-9 _-]", "", topic if isinstance(topic, str) else "")
    safe_topic = safe_topic.strip() or "Machine Learning"
    return {
        "mermaid": (
            "flowchart TD\n"
            f"    A[Input Data for {safe_topic}] --> B[Preprocess Training Data]\n"
            "    B --> C[Fit Model Parameters]\n"
            "    C --> D[Validate and Tune]\n"
            "    D --> E[Evaluate on Unseen Test Data]"
        ),
        "source": "fallback",
    }

def generate_mermaid_diagram(topic, level="beginner"):
    topic_name = topic.strip() if isinstance(topic, str) and topic.strip() else "Machine Learning"
    level = normalize_level(level)
    fallback = _fallback_mermaid(topic_name, level)
    c = client()
    if not c:
        return {"topic": topic_name, "level": level, **fallback}

    prompt = (
        f"Create a concise, accurate Mermaid flowchart (flowchart TD) for '{topic_name}' "
        f"at {level} machine-learning level. {LEVEL_GUIDANCE[level]} "
        "Return Mermaid syntax only, 5 to 10 nodes, no Markdown fences, HTML, or click links. "
        "Use simple alphanumeric node IDs. "
           "Use only simple square-bracket nodes like A[Input Data]. "
"Do not use parentheses, brackets, quotes, HTML, or special symbols inside node labels. "
"Use short plain-text labels and standard --> arrows only. "
"Every connection must be on a separate line."
    )
    provider = ai_provider()
    active_model = model_name()
    try:
        result = c.chat.completions.create(
            model=active_model,
            messages=[
                {
                    "role": "system",
                    "content": "Generate safe, syntactically plausible Mermaid flowcharts for machine learning. Return Mermaid only.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        raw = result.choices[0].message.content if result.choices else ""
        cleaned = sanitize_mermaid(raw or "")
        if validate_mermaid(cleaned):
            return {
                "topic": topic_name,
                "level": level,
                "mermaid": cleaned,
                "source": provider,
            }
        logger.warning("AI returned invalid Mermaid; using fallback. provider=%s model=%s", provider, active_model)
    except Exception as exc:
        logger.warning(
            "Diagram generation failed; using fallback. provider=%s model=%s error=%s",
            provider, active_model, _sanitize_error_text(exc),
        )
    return {"topic": topic_name, "level": level, **fallback}
