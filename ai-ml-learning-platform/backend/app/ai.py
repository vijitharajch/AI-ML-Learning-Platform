import os
import json
import logging
import re
# pyrefly: ignore[missing-import]
from openai import OpenAI

logger = logging.getLogger("learnml.ai")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"

LEVEL_GUIDANCE = {
    "beginner": (
        "Use everyday analogies, intuitive explanations first, and minimal jargon. "
        "Define any technical term you introduce and keep Python examples short and heavily commented."
    ),
    "intermediate": (
        "Balance intuition with core mathematical formulas, practical workflows, and trade-offs. "
        "Provide clean scikit-learn or NumPy examples with brief commentary on assumptions."
    ),
    "advanced": (
        "Focus on formal mathematical derivations, optimization behavior, bias-variance/generalization trade-offs, "
        "computational complexity, and production edge cases."
    ),
}

PREFERENCE_GUIDANCE = {
    "text": (
        "Prioritize clear markdown headings, structured explanations, real-world examples, "
        "and a concise key-takeaways summary."
    ),
    "code": (
        "Lead with a complete, runnable Python implementation with clear inline comments, "
        "followed by a concise step-by-step walkthrough of inputs, outputs, and common pitfalls."
    ),
    "visual": (
        "Include a concise Mermaid diagram inside a ```mermaid fenced code block (using flowchart TD or graph TD) "
        "to illustrate the concept or workflow, followed by a clear visual breakdown."
    ),
    "audio": (
        "Write in a natural, conversational spoken style suitable for text-to-speech playback: "
        "use short clear sentences, smooth transitions, and avoid dense ASCII tables or heavy symbol notation."
    ),
}

TOPIC_SAMPLE_QUESTIONS = {
    "introduction to machine learning": [
        {
            "question": "Which statement best describes supervised learning?",
            "options": [
                "Learning a mapping from input features to known target labels",
                "Grouping unlabeled records without any target variable",
                "Hardcoding every decision rule manually",
                "Deleting validation data before training",
            ],
            "answer": 0,
            "explanation": "Supervised learning trains on labeled examples where inputs are paired with target outputs.",
        },
        {
            "question": "Why is a dataset split into training, validation, and test sets?",
            "options": [
                "To tune choices on validation data and measure final generalization on unseen test data",
                "To increase the size of the training set threefold",
                "To guarantee zero prediction error in production",
                "To eliminate the need for data cleaning",
            ],
            "answer": 0,
            "explanation": "Separating tuning (validation) from final evaluation (test) prevents optimistic bias.",
        },
    ],
    "linear regression": [
        {
            "question": "What does Ordinary Least Squares linear regression minimize during training?",
            "options": [
                "The sum of squared residuals between predicted and actual values",
                "The number of decision tree splits",
                "The cosine distance between cluster centroids",
                "The count of support vectors",
            ],
            "answer": 0,
            "explanation": "Linear regression fits coefficients by minimizing squared prediction errors (residuals).",
        },
        {
            "question": "Which metric is commonly used to evaluate a regression model?",
            "options": ["RMSE (Root Mean Squared Error)", "Confusion matrix", "ROC-AUC", "Gini impurity"],
            "answer": 0,
            "explanation": "RMSE measures average prediction error magnitude in the same units as the continuous target.",
        },
    ],
    "logistic regression": [
        {
            "question": "What is the role of the sigmoid function in binary logistic regression?",
            "options": [
                "It maps a linear score to a predicted probability between 0 and 1",
                "It partitions unlabeled data into k clusters",
                "It prunes deep branches from a tree",
                "It standardizes input features to unit variance",
            ],
            "answer": 0,
            "explanation": "The logistic sigmoid squashes any real-valued linear combination into (0, 1).",
        },
        {
            "question": "When classes are heavily imbalanced in classification, why is accuracy alone misleading?",
            "options": [
                "Predicting only the majority class can still yield high accuracy while missing minority cases",
                "Accuracy cannot be computed for binary targets",
                "Accuracy requires unlabeled data",
                "Accuracy ignores true negatives",
            ],
            "answer": 0,
            "explanation": "Precision, recall, F1-score, and ROC-AUC better reflect minority-class performance.",
        },
    ],
    "decision trees": [
        {
            "question": "What do Gini impurity and entropy measure when building a classification tree?",
            "options": [
                "How mixed the class labels are within a node",
                "The learning rate of gradient descent",
                "The Euclidean distance to the nearest neighbor",
                "The number of hidden neural layers",
            ],
            "answer": 0,
            "explanation": "Splits are chosen to maximize purity (reduce Gini impurity or entropy) in child nodes.",
        },
        {
            "question": "Which hyperparameter directly helps prevent a decision tree from overfitting?",
            "options": ["Limiting max_depth", "Removing the validation set", "Increasing polynomial degree", "Disabling pruning"],
            "answer": 0,
            "explanation": "Restricting tree depth or requiring minimum samples per leaf limits memorization of noise.",
        },
    ],
    "random forest": [
        {
            "question": "How does a Random Forest reduce variance compared with a single deep decision tree?",
            "options": [
                "By averaging predictions across trees trained on bootstrap samples and random feature subsets",
                "By training one very deep tree on all features without sampling",
                "By replacing all categorical features with zeros",
                "By removing non-linear splits",
            ],
            "answer": 0,
            "explanation": "Bagging plus random feature selection decorrelates trees so their errors average out.",
        },
    ],
    "k-nearest neighbors": [
        {
            "question": "Why is feature scaling especially important for K-Nearest Neighbors (KNN)?",
            "options": [
                "Features with larger numeric ranges can dominate distance calculations",
                "KNN uses gradient backpropagation that diverges without scaling",
                "Scaling turns KNN into a clustering algorithm",
                "KNN cannot accept numeric inputs without one-hot encoding",
            ],
            "answer": 0,
            "explanation": "Distance metrics like Euclidean distance are heavily skewed by unscaled large-magnitude features.",
        },
    ],
    "support vector machines": [
        {
            "question": "What does a linear Support Vector Machine optimize when separating classes?",
            "options": [
                "Maximizing the margin between the decision boundary and the closest support vectors",
                "Minimizing the number of clusters in unlabeled data",
                "Maximizing tree depth for every training point",
                "Minimizing the number of features to exactly one",
            ],
            "answer": 0,
            "explanation": "SVMs seek a maximum-margin hyperplane governed by the boundary support vectors.",
        },
    ],
    "k-means clustering": [
        {
            "question": "What happens in each iteration of K-Means clustering?",
            "options": [
                "Points are assigned to the nearest centroid, then centroids are updated to the mean of assigned points",
                "Labels are predicted using a sigmoid probability threshold",
                "Decision trees vote on the majority class",
                "Weights are updated using labeled cross-entropy loss",
            ],
            "answer": 0,
            "explanation": "K-Means alternates assignment to nearest centroids and centroid recomputation until convergence.",
        },
    ],
    "neural networks": [
        {
            "question": "Why do neural networks use nonlinear activation functions between layers?",
            "options": [
                "Without nonlinearity, stacked linear layers collapse into a single linear transformation",
                "Activations remove the need for training data",
                "Activations convert supervised tasks into unsupervised clustering",
                "Activations guarantee global convexity of the loss surface",
            ],
            "answer": 0,
            "explanation": "Nonlinearities such as ReLU allow multi-layer networks to represent complex nonlinear functions.",
        },
    ],
    "model evaluation": [
        {
            "question": "What causes data leakage during preprocessing?",
            "options": [
                "Fitting scalers or encoders on the entire dataset before splitting into train and test sets",
                "Saving model weights after training finishes",
                "Using cross-validation on the training fold only",
                "Evaluating accuracy on a held-out test set",
            ],
            "answer": 0,
            "explanation": "Information from validation/test samples leaks into training when statistics are fit on all data.",
        },
    ],
    "overfitting and regularization": [
        {
            "question": "What is the primary goal of L1 or L2 regularization?",
            "options": [
                "To penalize overly large model weights and reduce overfitting",
                "To force training error to exactly zero",
                "To increase model variance on noisy features",
                "To skip cross-validation",
            ],
            "answer": 0,
            "explanation": "Regularization constrains parameter magnitude/complexity so models generalize better to unseen data.",
        },
    ],
}


def _clean_env(name, default=""):
    raw = os.getenv(name, default)
    if not isinstance(raw, str):
        return default
    return raw.strip().strip('"').strip("'").strip()


def _sanitize_error_text(exc):
    text = f"{type(exc).__name__}: {exc}"
    text = re.sub(r"\b(?:gsk_|sk-)[A-Za-z0-9_-]{8,}\b", "[REDACTED_KEY]", text)
    return text[:240]


def _groq_base_url():
    raw = _clean_env("GROQ_BASE_URL") or GROQ_BASE_URL
    raw = raw.rstrip("/")
    if raw.endswith("/chat/completions"):
        raw = raw[: -len("/chat/completions")]
    return raw or GROQ_BASE_URL


def ai_provider():
    if _clean_env("GROQ_API_KEY"):
        return "groq"
    if _clean_env("OPENAI_API_KEY"):
        return "openai"
    return "demo"


def is_ai_configured():
    return ai_provider() != "demo"


def _model_name():
    if ai_provider() == "openai":
        return _clean_env("OPENAI_MODEL") or "gpt-4.1-mini"
    return _clean_env("GROQ_MODEL") or DEFAULT_GROQ_MODEL


def model_name():
    return _model_name()


def client():
    provider = ai_provider()

    if provider == "groq":
        key = _clean_env("GROQ_API_KEY")
        base_url = _groq_base_url()
        try:
            return OpenAI(api_key=key, base_url=base_url)
        except Exception as exc:
            logger.warning(
                "Failed to initialize Groq OpenAI client: base_url=%s error=%s",
                base_url,
                _sanitize_error_text(exc),
            )
            return None

    if provider == "openai":
        key = _clean_env("OPENAI_API_KEY")
        try:
            return OpenAI(api_key=key)
        except Exception as exc:
            logger.warning(
                "Failed to initialize OpenAI client: error=%s",
                _sanitize_error_text(exc),
            )
            return None

    return None


def normalize_level(level, default="beginner"):
    lvl = (level or default).strip().lower()
    return lvl if lvl in LEVEL_GUIDANCE else default


def _lookup_topic_score(topic_averages, topic):
    if not isinstance(topic_averages, dict) or not topic:
        return None
    if topic in topic_averages:
        return topic_averages[topic]
    target = topic.strip().lower()
    for key, value in topic_averages.items():
        if str(key).strip().lower() == target:
            return value
    return None


def _format_learner_profile(learner_profile):
    if not isinstance(learner_profile, dict):
        return ""
    parts = []
    weak = learner_profile.get("weak_topics") or []
    strong = learner_profile.get("strong_topics") or []
    preferred = learner_profile.get("preferred_format")
    low_rated = learner_profile.get("low_rated_topics") or []
    avg = learner_profile.get("overall_average")
    if avg is not None:
        parts.append(f"Overall quiz average: {avg}%.")
    if weak:
        parts.append("Topics needing reinforcement (<60%): " + ", ".join(weak[:3]) + ".")
    if strong:
        parts.append("Stronger topics (>=80%): " + ", ".join(strong[:3]) + ".")
    if low_rated:
        parts.append("Topics with lower learner satisfaction ratings: " + ", ".join(low_rated[:3]) + ".")
    if preferred:
        parts.append(f"Highest-rated learning format from feedback: {preferred}.")
    return " ".join(parts)


def _demo_tutor(message, level, preference, context="", learner_profile=None):
    pref = (preference or "text").lower()
    lvl = normalize_level(level)
    level_note = {
        "beginner": "Focus on core intuition, everyday analogies, and simple terminology.",
        "intermediate": "Connect intuition to key formulas, scikit-learn workflows, and trade-offs.",
        "advanced": "Examine formal mathematical assumptions, optimization behavior, and failure modes.",
    }[lvl]
    lines = [
        f"## Demo explanation: {message}",
        "",
        f"This is a local demonstration at **{lvl}** level tailored for **{pref}** learning. {level_note}",
    ]
    if pref == "code":
        lines.extend([
            "",
            "```python",
            "# Example ML workflow scaffold (demo mode)",
            "from sklearn.model_selection import train_test_split",
            "",
            "X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)",
            "# Fit preprocessing and model on X_train only, then evaluate on X_test",
            "```",
        ])
    elif pref == "visual":
        diagram_info = _fallback_mermaid(message, lvl)
        lines.extend([
            "",
            "```mermaid",
            diagram_info["mermaid"],
            "```",
        ])
    elif pref == "audio":
        lines.extend([
            "",
            f"Let us walk through {message} step by step. Start with the intuition, "
            "look at how the model learns from training examples, and always verify performance on unseen data.",
        ])
    if context:
        excerpt = context.split("\n\n")[0][:280]
        lines.extend(["", f"**Course reference:** {excerpt}"])
    profile_note = _format_learner_profile(learner_profile)
    if profile_note:
        lines.extend(["", f"**Personalization context:** {profile_note}"])
    lines.extend([
        "",
        "Add GROQ_API_KEY to backend/.env and restart the backend for live AI answers.",
    ])
    return "\n".join(lines)


def tutor_with_meta(message, level, preference, context, history, learner_profile=None):
    provider = ai_provider()
    active_model = model_name()
    c = client()
    lvl = normalize_level(level)
    pref = (preference or "text").strip().lower()
    if pref not in PREFERENCE_GUIDANCE:
        pref = "text"
    if not c:
        logger.info("Tutor running in demo mode (provider=%s)", provider)
        return {
            "answer": _demo_tutor(message, lvl, pref, context, learner_profile),
            "source": "demo",
            "provider": provider,
            "model": active_model if provider != "demo" else "demo",
            "is_demo": True,
            "fallback_reason": "No API key configured or client initialization failed" if provider != "demo" else None,
        }

    level_hint = LEVEL_GUIDANCE.get(lvl, LEVEL_GUIDANCE["beginner"])
    pref_hint = PREFERENCE_GUIDANCE.get(pref, PREFERENCE_GUIDANCE["text"])
    system_prompt = (
        f"You are LearnML, an accurate and encouraging Machine Learning tutor. "
        f"Target difficulty: {lvl}. {level_hint} "
        f"Preferred presentation format: {pref}. {pref_hint} "
        "Never claim code was executed. Use supplied course context when relevant."
    )
    msgs = [{"role": "system", "content": system_prompt}]

    profile_note = _format_learner_profile(learner_profile)
    if profile_note:
        msgs.append({
            "role": "system",
            "content": (
                "Learner personalization profile (adapt analogies and bridge concepts accordingly): "
                + profile_note
            ),
        })

    if context:
        msgs.append({"role": "system", "content": "Retrieved course material:\n" + context})

    for item in (history or [])[-8:]:
        if item.get("role") in ("user", "assistant") and isinstance(item.get("content"), str):
            msgs.append({"role": item["role"], "content": item["content"][:3000]})

    msgs.append({"role": "user", "content": message})
    try:
        result = c.chat.completions.create(model=active_model, messages=msgs, temperature=0.4)
        content = result.choices[0].message.content or "No response generated."
        logger.info("Tutor completion succeeded: provider=%s model=%s", provider, active_model)
        return {
            "answer": content,
            "source": provider,
            "provider": provider,
            "model": active_model,
            "is_demo": False,
            "fallback_reason": None,
        }
    except Exception as exc:
        reason = _sanitize_error_text(exc)
        logger.warning(
            "Tutor completion failed, returning fallback: provider=%s model=%s error=%s",
            provider,
            active_model,
            reason,
        )
        return {
            "answer": _demo_tutor(message, lvl, pref, context, learner_profile),
            "source": "fallback",
            "provider": provider,
            "model": active_model,
            "is_demo": True,
            "fallback_reason": reason,
        }


def tutor(message, level, preference, context, history, learner_profile=None):
    return tutor_with_meta(
        message,
        level,
        preference,
        context,
        history,
        learner_profile=learner_profile,
    )["answer"]


def sample_quiz(topic, count, level="beginner"):
    lvl = normalize_level(level)
    general_questions = [
        {"question": f"What is a good first step when learning {topic} at a {lvl} level?", "options": ["Understand its purpose and assumptions", "Ignore the data", "Always maximize model complexity", "Skip evaluation"], "answer": 0, "explanation": "Understand the problem, assumptions and intended use."},
        {"question": "Why should a model be evaluated on unseen data?", "options": ["To estimate generalization", "To guarantee 100% accuracy", "To avoid preprocessing", "To increase training rows"], "answer": 0, "explanation": "Unseen data gives a better estimate of performance on new examples."},
        {"question": "What is data leakage?", "options": ["Using information unavailable at prediction time", "Saving a data backup", "Plotting a chart", "Scaling training features"], "answer": 0, "explanation": "Leakage makes evaluation results misleadingly optimistic."},
        {"question": "Why establish a baseline model?", "options": ["To create a comparison point", "To avoid testing", "To guarantee success", "To remove labels"], "answer": 0, "explanation": "A baseline helps determine whether a complex model adds value."},
        {"question": "What should you do when validation performance is poor?", "options": ["Inspect data, features and assumptions", "Hide the result", "Delete the test set", "Always add more layers"], "answer": 0, "explanation": "Diagnose the workflow before changing model complexity."},
    ]
    normalized = (topic or "").strip().lower()
    topic_specific = []
    for key, items in TOPIC_SAMPLE_QUESTIONS.items():
        if key in normalized or normalized in key:
            topic_specific.extend(items)

    pool = topic_specific + general_questions
    target_count = max(3, min(count, len(pool)))
    return {"questions": pool[:target_count]}


def extract_json_dict(text):
    cleaned = (text or "").strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object.")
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
    return extract_json_dict(result.choices[0].message.content)


MAX_QUIZ_ATTEMPTS = 3


def quiz(topic, level, count, learner_profile=None, context=""):
    lvl = normalize_level(level)
    c = client()
    if not c:
        return sample_quiz(topic, count, level=lvl)

    personalization_note = ""
    if isinstance(learner_profile, dict):
        topic_avg = _lookup_topic_score(learner_profile.get("topic_averages"), topic)
        if topic_avg is not None:
            if topic_avg < 60:
                personalization_note = (
                    f" Note: the learner averaged {topic_avg}% on {topic} previously; "
                    "emphasize core concepts, common misconceptions, and diagnostic intuition."
                )
            elif topic_avg >= 80:
                personalization_note = (
                    f" Note: the learner averaged {topic_avg}% on {topic} previously; "
                    "include deeper applied scenarios, edge cases, and trade-offs."
                )

    context_note = f" Course reference: {context[:600]}" if context else ""
    valid = []
    seen_questions = set()

    for _attempt in range(MAX_QUIZ_ATTEMPTS):
        remaining = count - len(valid)
        if remaining <= 0:
            break
        prompt = (
            f'Create {remaining} {lvl} multiple-choice questions about {topic}.{personalization_note}{context_note} '
            'Return JSON only: {"questions":[{"question":"...","options":["A","B","C","D"],"answer":0,"explanation":"..."}]}. '
            "Exactly four options; answer is integer index 0-3; every question must have a non-empty explanation."
        )
        try:
            raw = chat_json(
                "Create accurate educational ML quizzes. Return strict JSON only.",
                prompt,
                temperature=0.3,
            )
        except Exception:
            if _attempt == MAX_QUIZ_ATTEMPTS - 1 and not valid:
                return sample_quiz(topic, count, level=lvl)
            continue

        if not raw:
            continue

        for q in raw.get("questions", []):
            q_text = str(q.get("question", "")).strip()
            options = q.get("options", [])
            answer = q.get("answer")
            explanation = str(q.get("explanation", "")).strip()
            if (
                q_text
                and q_text not in seen_questions
                and isinstance(options, list)
                and len(options) == 4
                and not isinstance(answer, bool)
                and answer in (0, 1, 2, 3)
                and explanation
            ):
                seen_questions.add(q_text)
                valid.append({
                    "question": q_text,
                    "options": [str(x) for x in options],
                    "answer": answer,
                    "explanation": explanation,
                })
                if len(valid) >= count:
                    break

    if len(valid) < count:
        raise RuntimeError(f"Could not generate {count} valid unique quiz questions")

    return {"questions": valid[:count]}


TOPIC_MERMAID_FALLBACKS = {
    "linear regression": {
        "beginner": (
            "flowchart TD\n"
            "    A[Input Features X] --> B[Multiply by Weights and Add Bias]\n"
            "    B --> C[Predicted Value y_hat]\n"
            "    C --> D[Compare with Actual Target y]\n"
            "    D --> E[Squared Error Loss]\n"
            "    E --> F[Adjust Weights to Reduce Error]"
        ),
        "intermediate": (
            "flowchart TD\n"
            "    A[Train Split Features X] --> B[Linear Hypothesis y_hat = Xw + b]\n"
            "    B --> C[Compute Residuals y - y_hat]\n"
            "    C --> D[Minimize MSE / OLS Objective]\n"
            "    D --> E{Solver Choice}\n"
            "    E -->|Closed Form| F[Normal Equation]\n"
            "    E -->|Iterative| G[Gradient Descent Updates]\n"
            "    F --> H[Evaluate RMSE and R-squared on Test Set]\n"
            "    G --> H"
        ),
        "advanced": (
            "flowchart TD\n"
            "    A[Design Matrix X] --> B[Check Collinearity and Conditioning]\n"
            "    B --> C[Linear Predictor y_hat = Xw]\n"
            "    C --> D[MSE Objective + Optional L1/L2 Penalty]\n"
            "    D --> E[QR/SVD Closed Form or Stochastic Gradient Descent]\n"
            "    E --> F[Residual Diagnostics: Homoscedasticity & Normality]\n"
            "    F --> G[Generalization Check on Held-Out Fold]"
        ),
    },
    "decision trees": {
        "beginner": (
            "flowchart TD\n"
            "    A[All Training Examples] --> B[Pick Best Feature Split]\n"
            "    B --> C{Condition True?}\n"
            "    C -->|Yes| D[Left Child Subset]\n"
            "    C -->|No| E[Right Child Subset]\n"
            "    D --> F[Repeat Until Leaf Node]\n"
            "    E --> F\n"
            "    F --> G[Predict Majority Class or Mean]"
        ),
        "intermediate": (
            "flowchart TD\n"
            "    A[Node Dataset] --> B[Evaluate Candidate Feature Thresholds]\n"
            "    B --> C[Compute Gini Impurity or Entropy Reduction]\n"
            "    C --> D{Stopping Criteria Met?}\n"
            "    D -->|max_depth or min_samples_leaf| E[Create Leaf Prediction]\n"
            "    D -->|No| F[Split into Left and Right Children]\n"
            "    F --> A\n"
            "    E --> G[Validate Complexity and Prune if Overfitting]"
        ),
        "advanced": (
            "flowchart TD\n"
            "    A[Current Partition R_m] --> B[Greedy Search over j, s for Impurity Gain]\n"
            "    B --> C[Compute Weighted Child Gini / Entropy / MSE]\n"
            "    C --> D{Gain > Threshold & Constraints Satisfied?}\n"
            "    D -->|No| E[Assign Terminal Leaf Estimate]\n"
            "    D -->|Yes| F[Recurse on R_left and R_right]\n"
            "    F --> G[Cost-Complexity Pruning alpha * |T|]\n"
            "    G --> H[Select Optimal Subtree via Cross-Validation]"
        ),
    },
    "neural networks": {
        "beginner": (
            "flowchart TD\n"
            "    A[Input Layer Features] --> B[Hidden Layer: Weighted Sum]\n"
            "    B --> C[Activation Function e.g. ReLU]\n"
            "    C --> D[Output Layer Prediction]\n"
            "    D --> E[Measure Prediction Loss]\n"
            "    E --> F[Backpropagation Updates Weights]\n"
            "    F --> B"
        ),
        "intermediate": (
            "flowchart TD\n"
            "    A[Mini-Batch Inputs X] --> B[Forward Pass: z = Wx + b]\n"
            "    B --> C[Nonlinear Activation a = ReLU or Sigmoid]\n"
            "    C --> D[Output Logits and Loss Function]\n"
            "    D --> E[Backpropagation: Compute Gradients dL/dW]\n"
            "    E --> F[Optimizer Step e.g. Adam / SGD]\n"
            "    F --> G{Validation Loss Improving?}\n"
            "    G -->|Yes| A\n"
            "    G -->|No| H[Early Stopping or Regularization]"
        ),
        "advanced": (
            "flowchart TD\n"
            "    A[Normalized Mini-Batch] --> B[Affine Transform + Normalization]\n"
            "    B --> C[Nonlinear Activation + Dropout Mask]\n"
            "    C --> D[Task Loss + L2 Weight Decay]\n"
            "    D --> E[Reverse-Mode Autodiff / Chain Rule]\n"
            "    E --> F[Gradient Clipping & Adaptive Optimizer Update]\n"
            "    F --> G[Monitor Train vs Validation Curves & Gradient Norms]"
        ),
    },
    "k-means": {
        "beginner": (
            "flowchart TD\n"
            "    A[Unlabeled Data Points] --> B[Choose Number of Clusters k]\n"
            "    B --> C[Place k Initial Centroids]\n"
            "    C --> D[Assign Each Point to Nearest Centroid]\n"
            "    D --> E[Move Centroids to Cluster Averages]\n"
            "    E --> F{Centroids Still Moving?}\n"
            "    F -->|Yes| D\n"
            "    F -->|No| G[Final Clusters]"
        ),
        "intermediate": (
            "flowchart TD\n"
            "    A[Standardize Features] --> B[Initialize k Centroids via k-means++]\n"
            "    B --> C[E-Step: Assign Points by Euclidean Distance]\n"
            "    C --> D[M-Step: Recompute Centroid Means]\n"
            "    D --> E{Assignments Unchanged or Tol Reached?}\n"
            "    E -->|No| C\n"
            "    E -->|Yes| F[Evaluate Inertia and Silhouette Score]"
        ),
        "advanced": (
            "flowchart TD\n"
            "    A[Scaled Feature Matrix X] --> B[k-means++ Probabilistic Seeding]\n"
            "    B --> C[Assign x_i to argmin_j ||x_i - mu_j||^2]\n"
            "    C --> D[Update mu_j = Mean of Cluster C_j]\n"
            "    D --> E[Check Within-Cluster Sum of Squares Delta]\n"
            "    E -->|Delta > eps| C\n"
            "    E -->|Converged| F[Compare Multiple Restarts & Silhouette across k]"
        ),
    },
    "random forest": {
        "beginner": (
            "flowchart TD\n"
            "    A[Training Dataset] --> B[Create Multiple Bootstrap Samples]\n"
            "    B --> C[Train Tree 1 with Random Features]\n"
            "    B --> D[Train Tree 2 with Random Features]\n"
            "    B --> E[Train Tree N with Random Features]\n"
            "    C --> F[Combine Predictions: Vote or Average]\n"
            "    D --> F\n"
            "    E --> F\n"
            "    F --> G[Final Ensemble Prediction]"
        ),
        "intermediate": (
            "flowchart TD\n"
            "    A[Training Data] --> B[Bootstrap Resampling with Replacement]\n"
            "    B --> C[Grow Unpruned Trees Using max_features Subsets]\n"
            "    C --> D[Out-of-Bag Samples Estimate Error]\n"
            "    C --> E[Aggregate Trees: Majority Vote or Mean]\n"
            "    E --> F[Reduced Variance Compared with Single Tree]"
        ),
        "advanced": (
            "flowchart TD\n"
            "    A[Dataset D of Size N] --> B[Draw B Bootstrap Samples D_b]\n"
            "    B --> C[At Each Split Sample m << p Features]\n"
            "    C --> D[Minimize Node Impurity to Decorrelate Trees]\n"
            "    D --> E[Aggregate B Estimators: Bagging Variance Reduction]\n"
            "    E --> F[Inspect OOB Error & Permutation Feature Importance]"
        ),
    },
    "logistic regression": {
        "beginner": (
            "flowchart TD\n"
            "    A[Input Features] --> B[Compute Weighted Sum]\n"
            "    B --> C[Apply Sigmoid Function]\n"
            "    C --> D[Probability Between 0 and 1]\n"
            "    D --> E{Probability >= Threshold?}\n"
            "    E -->|Yes| F[Predict Class 1]\n"
            "    E -->|No| G[Predict Class 0]"
        ),
    },
    "k-nearest neighbors": {
        "beginner": (
            "flowchart TD\n"
            "    A[Scale Numeric Features] --> B[Receive Query Point]\n"
            "    B --> C[Compute Distances to Training Points]\n"
            "    C --> D[Select k Closest Neighbors]\n"
            "    D --> E[Majority Vote or Mean Value]"
        ),
    },
    "support vector machines": {
        "beginner": (
            "flowchart TD\n"
            "    A[Labeled Training Points] --> B[Optional Kernel Mapping]\n"
            "    B --> C[Find Maximum-Margin Hyperplane]\n"
            "    C --> D[Identify Critical Support Vectors]\n"
            "    D --> E[Classify New Points by Side of Margin]"
        ),
    },
    "model evaluation": {
        "beginner": (
            "flowchart TD\n"
            "    A[Full Dataset] --> B[Split Train, Validation, and Test]\n"
            "    B --> C[Fit Preprocessing on Train Only]\n"
            "    C --> D[Train and Tune on Train/Validation]\n"
            "    D --> E[Final Evaluation on Untouched Test Set]"
        ),
    },
    "overfitting and regularization": {
        "beginner": (
            "flowchart TD\n"
            "    A[Compare Train vs Validation Error] --> B{Large Gap?}\n"
            "    B -->|Yes - Overfitting| C[Apply L1/L2 Regularization or Simplify]\n"
            "    B -->|No| D[Model Generalizes Well]\n"
            "    C --> E[Re-evaluate on Validation Data]"
        ),
    },
}

_UNSAFE_MERMAID_PATTERNS = (
    r"<\s*script",
    r"</\s*script",
    r"<\s*iframe",
    r"javascript\s*:",
    r"vbscript\s*:",
    r"data\s*:\s*text/html",
    r"\bon\w+\s*=",
    r"^\s*click\s+.*\bhref\b",
)


def _strip_mermaid_fences(text):
    cleaned = (text or "").strip()
    fence = re.search(r"```(?:mermaid)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()
    return cleaned


def sanitize_mermaid(text):
    """Strip markdown fences, remove unsafe directives/HTML, and normalize whitespace."""
    cleaned = _strip_mermaid_fences(text)
    if not cleaned:
        return ""
    safe_lines = []
    for raw_line in cleaned.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        if any(re.search(pat, line, flags=re.IGNORECASE) for pat in _UNSAFE_MERMAID_PATTERNS):
            continue
        # Strip any residual HTML tags that could interfere with strict Mermaid rendering
        line = re.sub(r"<[^>]+>", "", line).strip()
        if line:
            safe_lines.append(line)
    return "\n".join(safe_lines)


def validate_mermaid(mermaid_text):
    """Validate that text is a safe, syntactically plausible Mermaid flowchart."""
    if not mermaid_text or len(mermaid_text) > 6000:
        return False
    if any(re.search(pat, mermaid_text, flags=re.IGNORECASE | re.MULTILINE) for pat in _UNSAFE_MERMAID_PATTERNS):
        return False
    lines = [line.strip() for line in mermaid_text.splitlines() if line.strip()]
    if len(lines) < 2:
        return False
    header = lines[0]
    if not re.match(r"^(flowchart|graph)\s+(TD|TB|BT|RL|LR)\b", header):
        return False
    body = "\n".join(lines[1:])
    if not re.search(r"(-->|---|-\.->|==>|-->\|)", body):
        return False
    return True


def _fallback_mermaid(topic, level="beginner"):
    lvl = normalize_level(level)
    normalized = (topic or "").strip().lower()
    alias_map = {
        "k-means clustering": "k-means",
        "kmeans": "k-means",
        "k means": "k-means",
        "random forests": "random forest",
        "decision tree": "decision trees",
        "neural network": "neural networks",
    }
    lookup_key = alias_map.get(normalized, normalized)

    matched_entry = TOPIC_MERMAID_FALLBACKS.get(lookup_key)
    if matched_entry is None:
        for key, variants in TOPIC_MERMAID_FALLBACKS.items():
            if key in lookup_key or lookup_key in key:
                matched_entry = variants
                break

    if matched_entry is not None:
        diagram = matched_entry.get(lvl) or matched_entry.get("beginner") or next(iter(matched_entry.values()))
        return {"mermaid": diagram, "source": "fallback"}

    safe_topic = re.sub(r"[^A-Za-z0-9 _-]", "", (topic or "ML Concept").strip()) or "ML Concept"
    generic = (
        "flowchart TD\n"
        f"    A[Input Data for {safe_topic}] --> B[Preprocess on Train Split]\n"
        "    B --> C[Fit Model Parameters]\n"
        "    C --> D[Validate and Tune]\n"
        "    D --> E[Evaluate on Unseen Test Data]"
    )
    return {"mermaid": generic, "source": "fallback"}


def generate_mermaid_diagram(topic, level="beginner"):
    """Generate and validate a topic-specific Mermaid flowchart for an ML concept."""
    topic_name = (topic or "").strip() or "Machine Learning"
    lvl = normalize_level(level)
    fallback = _fallback_mermaid(topic_name, lvl)

    c = client()
    if not c:
        return {"topic": topic_name, "level": lvl, **fallback}

    level_hint = LEVEL_GUIDANCE.get(lvl, LEVEL_GUIDANCE["beginner"])
    prompt = (
        f"Create a concise, accurate Mermaid flowchart (`flowchart TD`) illustrating '{topic_name}' "
        f"at a {lvl} ML level. {level_hint} "
        "Rules: output ONLY valid Mermaid syntax starting with `flowchart TD`, 5 to 10 nodes, "
        "no markdown fences, no HTML tags, no `click` links, and use simple alphanumeric node IDs like A, B, C."
    )
    try:
        result = c.chat.completions.create(
            model=model_name(),
            messages=[
                {
                    "role": "system",
                    "content": "You generate clean, valid Mermaid flowcharts for Machine Learning concepts. Return Mermaid syntax only.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        raw = result.choices[0].message.content or ""
        cleaned = sanitize_mermaid(raw)
        if validate_mermaid(cleaned):
            return {"topic": topic_name, "level": lvl, "mermaid": cleaned, "source": "groq"}
    except Exception as exc:
        logger.warning(
            "Diagram generation failed, using fallback: provider=%s model=%s error=%s",
            ai_provider(),
            model_name(),
            _sanitize_error_text(exc),
        )

    return {"topic": topic_name, "level": lvl, **fallback}
