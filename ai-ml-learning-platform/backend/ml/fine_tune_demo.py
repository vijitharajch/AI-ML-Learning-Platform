"""Lightweight Fine-Tuning Demonstration on a Trainable Open-Source Model.

IMPORTANT: Groq-hosted LLM endpoints (e.g. llama-3.3-70b-versatile) are used
strictly for inference and are NOT claimed to be fine-tuned.
This script demonstrates task-specific fine-tuning on a local trainable model
(TF-IDF + SGDClassifier with partial_fit / warm-start epochs) for ML question
difficulty classification (beginner vs intermediate vs advanced).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from ml.mlflow_tracking import log_experiment  # noqa: E402

DATASET: List[Tuple[str, str]] = [
    ("What is supervised learning in simple words?", "beginner"),
    ("Explain linear regression using a house price analogy", "beginner"),
    ("What is a training set and test set?", "beginner"),
    ("How does k-nearest neighbors classify a new point?", "beginner"),
    ("What is overfitting in machine learning?", "beginner"),
    ("Explain decision trees with everyday examples", "beginner"),
    ("What does a confusion matrix show?", "beginner"),
    ("Why do we normalize features before clustering?", "beginner"),
    ("Compare L1 Lasso and L2 Ridge regularization penalties", "intermediate"),
    ("How do Gini impurity and entropy differ in decision tree splits?", "intermediate"),
    ("Explain precision recall tradeoff and F1 score on imbalanced data", "intermediate"),
    ("How does gradient descent update weights using learning rate?", "intermediate"),
    ("Why does Random Forest use bootstrap sampling and max_features?", "intermediate"),
    ("Explain k-means++ initialization and silhouette score evaluation", "intermediate"),
    ("How does sigmoid map logits to probabilities in logistic regression?", "intermediate"),
    ("Preventing data leakage inside cross-validation pipelines", "intermediate"),
    ("Derive the closed-form normal equation and SVD conditioning", "advanced"),
    ("Analyze bias-variance decomposition and VC dimension bounds", "advanced"),
    ("Compare dual Lagrangian formulation and kernel trick in SVMs", "advanced"),
    ("Explain reverse-mode autodiff, gradient clipping, and Adam moments", "advanced"),
    ("Derive cost-complexity pruning alpha parameter in CART trees", "advanced"),
    ("Analyze homoscedasticity and multicollinearity via VIF diagnostics", "advanced"),
    ("Compare out-of-bag error convergence with permutation importance", "advanced"),
    ("Diagnose vanishing gradients in deep residual architectures", "advanced"),
]


def run_fine_tuning_demo() -> Dict[str, object]:
    texts = [t for t, _ in DATASET]
    labels = [y for _, y in DATASET]
    classes = ["beginner", "intermediate", "advanced"]

    X_train_txt, X_test_txt, y_train, y_test = train_test_split(
        texts, labels, test_size=0.25, random_state=42, stratify=labels
    )

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=300)
    X_train = vectorizer.fit_transform(X_train_txt)
    X_test = vectorizer.transform(X_test_txt)

    # Step 1: Initial / pre-fine-tuning baseline (1 partial_fit epoch on small subset)
    model = SGDClassifier(loss="log_loss", learning_rate="optimal", random_state=42)
    model.partial_fit(X_train[:6], y_train[:6], classes=classes)
    base_preds = model.predict(X_test)
    base_acc = round(float(accuracy_score(y_test, base_preds)), 4)
    base_f1 = round(float(f1_score(y_test, base_preds, average="weighted")), 4)

    # Step 2: Task-specific fine-tuning over multiple epochs on full domain dataset
    for _epoch in range(15):
        model.partial_fit(X_train, y_train)

    ft_preds = model.predict(X_test)
    ft_acc = round(float(accuracy_score(y_test, ft_preds)), 4)
    ft_f1 = round(float(f1_score(y_test, ft_preds, average="weighted")), 4)

    summary = {
        "trainable_model": "TF-IDF + SGDClassifier (log_loss, partial_fit)",
        "note": "Groq-hosted LLMs are used strictly for inference and are not fine-tuned.",
        "before_fine_tuning": {"accuracy": base_acc, "f1_weighted": base_f1},
        "after_fine_tuning": {"accuracy": ft_acc, "f1_weighted": ft_f1},
        "epochs": 15,
    }

    log_experiment(
        experiment_name="learnml-difficulty-finetune-demo",
        run_name="tfidf-sgd-finetune",
        params={"model": "SGDClassifier", "epochs": 15, "ngram_range": "(1, 2)"},
        metrics={
            "base_accuracy": base_acc,
            "base_f1": base_f1,
            "finetuned_accuracy": ft_acc,
            "finetuned_f1": ft_f1,
        },
    )
    return summary


if __name__ == "__main__":
    print(json.dumps(run_fine_tuning_demo(), indent=2))
