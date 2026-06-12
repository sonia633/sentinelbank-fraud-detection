"""Train and compare fraud-detection models, then persist the best one.

Pipeline:
  1. Load data (synthetic banking features by default; ``--kaggle`` to use the
     Kaggle creditcard.csv via train_kaggle preprocessing).
  2. Train/test split (stratified).
  3. Balance the training set with SMOTE.
  4. Train Logistic Regression, Random Forest, and XGBoost.
  5. Compare on Precision / Recall / F1 / ROC-AUC.
  6. Save the best model (joblib) + versioned metadata to MODEL_DIR.

Usage:
    python train.py                 # synthetic data
    python train.py --out ../models # custom output dir
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from features import FEATURE_ORDER
from synthetic import generate

try:
    from xgboost import XGBClassifier

    _HAS_XGB = True
except Exception:  # pragma: no cover
    _HAS_XGB = False


def _smote(X: np.ndarray, y: np.ndarray):
    try:
        from imblearn.over_sampling import SMOTE

        return SMOTE(random_state=42).fit_resample(X, y)
    except Exception:
        print("⚠️  imbalanced-learn not installed; using class weights instead of SMOTE.")
        return X, y


def build_models() -> dict[str, Pipeline]:
    models: dict[str, Pipeline] = {
        "logistic_regression": Pipeline(
            [("scaler", StandardScaler()),
             ("clf", LogisticRegression(max_iter=1000, class_weight="balanced"))]
        ),
        "random_forest": Pipeline(
            [("clf", RandomForestClassifier(
                n_estimators=200, max_depth=12, class_weight="balanced",
                n_jobs=-1, random_state=42))]
        ),
    }
    if _HAS_XGB:
        models["xgboost"] = Pipeline(
            [("clf", XGBClassifier(
                n_estimators=300, max_depth=6, learning_rate=0.1,
                subsample=0.9, colsample_bytree=0.9, eval_metric="aucpr",
                tree_method="hist", random_state=42))]
        )
    return models


def evaluate(model, X_test, y_test) -> dict[str, float]:
    proba = model.predict_proba(X_test)[:, 1]
    preds = (proba >= 0.5).astype(int)
    return {
        "precision": round(precision_score(y_test, preds, zero_division=0), 4),
        "recall": round(recall_score(y_test, preds, zero_division=0), 4),
        "f1": round(f1_score(y_test, preds, zero_division=0), 4),
        "roc_auc": round(roc_auc_score(y_test, proba), 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=os.getenv("MODEL_DIR", "../models"))
    parser.add_argument("--n", type=int, default=50_000)
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)

    print("📊 Generating training data...")
    df = generate(n=args.n)
    X = df[FEATURE_ORDER].to_numpy()
    y = df["is_fraud"].to_numpy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )
    print(f"   train={len(X_train)}  test={len(X_test)}  fraud_rate={y.mean():.3%}")

    print("⚖️  Balancing training data with SMOTE...")
    X_train_bal, y_train_bal = _smote(X_train, y_train)

    results: dict[str, dict] = {}
    trained: dict[str, Pipeline] = {}
    for name, model in build_models().items():
        print(f"🤖 Training {name}...")
        model.fit(X_train_bal, y_train_bal)
        metrics = evaluate(model, X_test, y_test)
        results[name] = metrics
        trained[name] = model
        print(f"   {name}: {metrics}")

    best_name = max(results, key=lambda k: results[k]["roc_auc"])
    best_model = trained[best_name]
    print(f"🏆 Best model: {best_name} (ROC-AUC={results[best_name]['roc_auc']})")

    version = datetime.now(timezone.utc).strftime("%Y%m%d.%H%M%S")
    model_path = os.path.join(args.out, "fraud_model.joblib")
    meta_path = os.path.join(args.out, "model_metadata.json")
    joblib.dump(best_model, model_path)

    metadata = {
        "model_name": best_name,
        "version": version,
        "feature_order": FEATURE_ORDER,
        "metrics": results[best_name],
        "all_results": results,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "n_samples": int(args.n),
    }
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2)

    print(f"💾 Saved model -> {model_path}")
    print(f"💾 Saved metadata -> {meta_path}")


if __name__ == "__main__":
    main()
