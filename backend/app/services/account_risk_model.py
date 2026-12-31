"""Optional demonstrative account-level risk model using scikit-learn.

IMPORTANT:
- Kept strictly separate from message-risk checking.
- Trained deterministically on a small SYNTHETIC dataset — NOT production-ready.
- Never invents metrics: reports actual held-out evaluation on the synthetic split.
- Avoids sensitive personal attributes (uses only behavioral account flow features).
- Gracefully degrades if scikit-learn or numpy are unavailable.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import random

try:
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler

    _SKLEARN_AVAILABLE = True
except Exception:  # pragma: no cover - fallback when optional dependency missing
    _SKLEARN_AVAILABLE = False


FEATURE_NAMES = [
    "account_age_days",
    "median_exit_hours",
    "distinct_unrelated_senders",
    "pass_through_ratio",
]


def _generate_synthetic_dataset(seed: int = 42, n_samples: int = 240) -> tuple[list[list[float]], list[int]]:
    """Generate labeled synthetic flow-behavior examples (documented class balance 50/50)."""
    rng = random.Random(seed)
    features: list[list[float]] = []
    labels: list[int] = []
    half = n_samples // 2

    # Class 0: synthetic ordinary recipient / merchant-like behavior
    for _ in range(half):
        age = rng.uniform(180, 1800)
        exit_h = rng.uniform(24, 240)
        senders = rng.randint(1, 8)
        pass_through = rng.uniform(0.05, 0.55)
        features.append([age, exit_h, float(senders), pass_through])
        labels.append(0)

    # Class 1: synthetic rapid pass-through mule-like behavior (with realistic overlap/noise)
    for _ in range(half):
        age = rng.uniform(5, 220)
        exit_h = rng.uniform(0.1, 18)
        senders = rng.randint(4, 22)
        pass_through = rng.uniform(0.65, 1.0)
        features.append([age, exit_h, float(senders), pass_through])
        labels.append(1)

    return features, labels


@lru_cache(maxsize=1)
def _load_demo_model() -> dict[str, Any]:
    if not _SKLEARN_AVAILABLE:
        return {
            "available": False,
            "reason": "scikit-learn is not installed in this environment; rule-based workflow remains fully active.",
        }

    raw_x, raw_y = _generate_synthetic_dataset(seed=42, n_samples=240)
    x_arr = np.array(raw_x, dtype=float)
    y_arr = np.array(raw_y, dtype=int)

    x_train, x_test, y_train, y_test = train_test_split(
        x_arr, y_arr, test_size=0.25, random_state=42, stratify=y_arr
    )
    scaler = StandardScaler()
    x_train_s = scaler.fit_transform(x_train)
    x_test_s = scaler.transform(x_test)

    clf = LogisticRegression(random_state=42)
    clf.fit(x_train_s, y_train)
    preds = clf.predict(x_test_s)

    return {
        "available": True,
        "scaler": scaler,
        "model": clf,
        "dataset_info": {
            "source": "synthetic_generated_in_memory",
            "total_samples": int(len(raw_y)),
            "train_samples": int(len(y_train)),
            "test_samples": int(len(y_test)),
            "class_balance": {
                "ordinary_synthetic_0": int(np.sum(y_arr == 0)),
                "rapid_passthrough_synthetic_1": int(np.sum(y_arr == 1)),
            },
            "features": FEATURE_NAMES,
        },
        "held_out_metrics": {
            "accuracy": round(float(accuracy_score(y_test, preds)), 3),
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 3),
            "recall": round(float(recall_score(y_test, preds, zero_division=0)), 3),
            "f1": round(float(f1_score(y_test, preds, zero_division=0)), 3),
        },
    }


def score_account_behavior(
    *,
    account_id: str,
    account_age_days: float,
    median_exit_hours: float,
    distinct_unrelated_senders: int,
    pass_through_ratio: float,
) -> dict[str, Any]:
    """Return an optional synthetic ML flow-pattern score with transparent contributions."""
    bundle = _load_demo_model()
    disclaimer = (
        "DEMO MODEL ONLY: Trained solely on 240 synthetic examples. Not production-ready, "
        "not proof of guilt, and never used to automatically freeze an account."
    )
    if not bundle["available"]:
        return {
            "account_id": account_id,
            "available": False,
            "message": bundle["reason"],
            "disclaimer": disclaimer,
        }

    raw_vec = [
        float(max(0.0, account_age_days)),
        float(max(0.0, median_exit_hours)),
        float(max(0, distinct_unrelated_senders)),
        float(min(1.0, max(0.0, pass_through_ratio))),
    ]
    scaled = bundle["scaler"].transform([raw_vec])[0]
    coefs = bundle["model"].coef_[0]
    prob = float(bundle["model"].predict_proba([scaled])[0][1])

    feature_labels = {
        "account_age_days": "Account age (days)",
        "median_exit_hours": "Hours funds stayed before exit",
        "distinct_unrelated_senders": "Unrelated senders count",
        "pass_through_ratio": "Share of incoming funds passed onward",
    }

    contributions = []
    for name, raw_val, sc_val, coef in zip(FEATURE_NAMES, raw_vec, scaled, coefs):
        contrib = float(sc_val * coef)
        contributions.append(
            {
                "feature": name,
                "label": feature_labels[name],
                "value": round(raw_val, 2),
                "contribution": round(contrib, 3),
                "direction": "increases_review_priority" if contrib > 0 else "lowers_review_priority",
            }
        )
    contributions.sort(key=lambda item: -abs(item["contribution"]))

    return {
        "account_id": account_id,
        "available": True,
        "model_type": "LogisticRegression (synthetic demo)",
        "pattern_score": round(prob * 100),
        "raw_probability_synthetic": round(prob, 3),
        "contributions": contributions,
        "dataset_info": bundle["dataset_info"],
        "held_out_metrics": bundle["held_out_metrics"],
        "disclaimer": disclaimer,
        "limitations": (
            "Synthetic classes are cleaner than real banking data. Do NOT rely on held-out "
            "synthetic metrics as real-world fraud detection accuracy. Never infer guilt from "
            "account age or transaction speed alone."
        ),
    }
