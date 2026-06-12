"""Kaggle Credit Card Fraud Detection pipeline.

Reproduces the classic benchmark on the Kaggle ULB dataset
(https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud):
  - Data cleaning + scaling of Amount/Time
  - Stratified split
  - SMOTE balancing
  - Logistic Regression / Random Forest / XGBoost
  - Comparison on Precision / Recall / F1 / ROC-AUC
  - Saves the best model + metrics report

Place ``creditcard.csv`` in ``ml/data/`` then run:
    python train_kaggle.py --data ../data/creditcard.csv --out ../models_kaggle
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

try:
    from xgboost import XGBClassifier

    _HAS_XGB = True
except Exception:
    _HAS_XGB = False


def load_and_clean(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df.drop_duplicates()
    # Scale Amount and Time; V1..V28 are already PCA components.
    scaler = StandardScaler()
    df["scaled_amount"] = scaler.fit_transform(df[["Amount"]])
    df["scaled_time"] = scaler.fit_transform(df[["Time"]])
    df = df.drop(columns=["Amount", "Time"])
    return df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="../data/creditcard.csv")
    parser.add_argument("--out", default="../models_kaggle")
    args = parser.parse_args()

    if not os.path.exists(args.data):
        raise SystemExit(
            f"Dataset not found at {args.data}. Download it from Kaggle "
            "(mlg-ulb/creditcardfraud) and place creditcard.csv in ml/data/."
        )
    os.makedirs(args.out, exist_ok=True)

    print("📊 Loading + cleaning dataset...")
    df = load_and_clean(args.data)
    feature_cols = [c for c in df.columns if c != "Class"]
    X = df[feature_cols].to_numpy()
    y = df["Class"].to_numpy()
    print(f"   rows={len(df)}  fraud_rate={y.mean():.4%}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    print("⚖️  Applying SMOTE...")
    try:
        from imblearn.over_sampling import SMOTE

        X_train, y_train = SMOTE(random_state=42).fit_resample(X_train, y_train)
    except Exception:
        print("   imbalanced-learn missing; proceeding with class weights.")

    models = {
        "logistic_regression": LogisticRegression(max_iter=1000, class_weight="balanced"),
        "random_forest": RandomForestClassifier(
            n_estimators=200, max_depth=12, n_jobs=-1, class_weight="balanced", random_state=42
        ),
    }
    if _HAS_XGB:
        models["xgboost"] = XGBClassifier(
            n_estimators=400, max_depth=6, learning_rate=0.1, eval_metric="aucpr",
            tree_method="hist", random_state=42
        )

    results, trained = {}, {}
    for name, model in models.items():
        print(f"🤖 Training {name}...")
        model.fit(X_train, y_train)
        proba = model.predict_proba(X_test)[:, 1]
        preds = (proba >= 0.5).astype(int)
        results[name] = {
            "precision": round(precision_score(y_test, preds, zero_division=0), 4),
            "recall": round(recall_score(y_test, preds, zero_division=0), 4),
            "f1": round(f1_score(y_test, preds, zero_division=0), 4),
            "roc_auc": round(roc_auc_score(y_test, proba), 4),
        }
        trained[name] = model
        print(f"   {results[name]}")
        print(classification_report(y_test, preds, digits=4))

    best = max(results, key=lambda k: results[k]["roc_auc"])
    print(f"🏆 Best: {best}")
    joblib.dump(trained[best], os.path.join(args.out, "fraud_model_kaggle.joblib"))
    with open(os.path.join(args.out, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(
            {"best_model": best, "results": results,
             "feature_order": feature_cols,
             "trained_at": datetime.now(timezone.utc).isoformat()},
            fh, indent=2,
        )
    print(f"💾 Saved to {args.out}")


if __name__ == "__main__":
    main()
