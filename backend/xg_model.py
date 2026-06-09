"""
xg_model.py
Train / load / predict with an XGBoost xG model built on StatsBomb World Cup data.
"""

import pickle
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import cross_val_score
from xgboost import XGBClassifier

MODEL_PATH = Path(__file__).parent / "cache" / "wc_xg_model.pkl"

NUM_FEATS = ["distance", "angle", "minute", "x", "y"]
CAT_FEATS = ["shot_body_part", "shot_technique", "shot_type"]


# ── Training ───────────────────────────────────────────────────────────────────
def train(df: pd.DataFrame) -> dict | None:
    required = NUM_FEATS + CAT_FEATS + ["goal"]
    df_clean = df[[c for c in required if c in df.columns]].dropna()
    if len(df_clean) < 200:
        print("[xg_model] Not enough data to train.")
        return None

    num_f = [f for f in NUM_FEATS if f in df_clean.columns]
    cat_f = [f for f in CAT_FEATS if f in df_clean.columns]
    X = df_clean[num_f + cat_f]
    y = df_clean["goal"]

    pre = ColumnTransformer([
        ("num", "passthrough", num_f),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_f),
    ])

    ratio = (y == 0).sum() / max((y == 1).sum(), 1)
    clf = XGBClassifier(
        n_estimators=300, max_depth=5, learning_rate=0.04,
        subsample=0.8, colsample_bytree=0.8,
        scale_pos_weight=ratio,
        eval_metric="logloss", random_state=42, n_jobs=-1,
    )

    pipe = Pipeline([("pre", pre), ("clf", clf)])
    pipe.fit(X, y)

    cv_auc = cross_val_score(pipe, X, y, cv=5, scoring="roc_auc").mean()
    print(f"[xg_model] Trained on {len(df_clean):,} shots  |  5-fold AUC = {cv_auc:.4f}")

    model_data = {
        "pipeline":  pipe,
        "num_feats": num_f,
        "cat_feats": cat_f,
        "n_shots":   len(df_clean),
        "cv_auc":    float(cv_auc),
        "goal_rate": float(y.mean()),
    }
    MODEL_PATH.parent.mkdir(exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model_data, f)

    return model_data


def load() -> dict | None:
    if MODEL_PATH.exists():
        with open(MODEL_PATH, "rb") as f:
            return pickle.load(f)
    return None


# ── Prediction ─────────────────────────────────────────────────────────────────
def predict(model_data: dict, shot: dict) -> float:
    pipe  = model_data["pipeline"]
    num_f = model_data["num_feats"]
    cat_f = model_data["cat_feats"]
    row   = {f: 0.0 for f in num_f}
    row.update({f: "" for f in cat_f})
    row.update(shot)
    X = pd.DataFrame([row])[num_f + cat_f]
    return float(pipe.predict_proba(X)[0][1])


def fallback_xg(distance: float, angle: float) -> float:
    """Simple formula-based xG when model is unavailable."""
    d_factor = max(0, 1 - (distance - 4) / 32) * 0.38
    a_factor = (angle / 90) * 0.20
    return float(np.clip(0.08 + d_factor + a_factor, 0.02, 0.95))
