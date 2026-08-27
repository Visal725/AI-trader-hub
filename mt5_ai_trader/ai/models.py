"""
Wraps the classifier used to predict {-1: down, 0: flat, 1: up}. Supports
xgboost, random_forest, and logistic regression as interchangeable backends,
selected via config.MODEL_TYPE, plus save/load to disk.
"""
import os
import logging

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
from sklearn.preprocessing import StandardScaler

import config

logger = logging.getLogger("mt5_ai_trader.model")


def _build_backend(model_type: str, params: dict | None = None):
    params = params or {}
    if model_type == "xgboost":
        from xgboost import XGBClassifier
        defaults = dict(
            n_estimators=300, max_depth=5, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8, objective="multi:softprob",
            num_class=3, eval_metric="mlogloss", n_jobs=-1,
        )
        defaults.update(params)
        return XGBClassifier(**defaults)
    elif model_type == "random_forest":
        defaults = dict(n_estimators=400, max_depth=8, n_jobs=-1, class_weight="balanced")
        defaults.update(params)
        return RandomForestClassifier(**defaults)
    elif model_type == "logistic":
        defaults = dict(max_iter=1000, class_weight="balanced")
        defaults.update(params)
        return LogisticRegression(**defaults)
    else:
        raise ValueError(f"Unknown MODEL_TYPE: {model_type}")


class AITradingModel:
    """
    Labels are {-1, 0, 1}. Internally remapped to {0, 1, 2} for backends
    (like xgboost) that require non-negative class labels.
    """
    LABEL_MAP = {-1: 0, 0: 1, 1: 2}
    INV_LABEL_MAP = {v: k for k, v in LABEL_MAP.items()}

    def __init__(self, model_type: str = None, params: dict | None = None):
        self.model_type = model_type or config.MODEL_TYPE
        self.model = _build_backend(self.model_type, params)
        self.scaler = StandardScaler()
        self.feature_names: list[str] = []
        self.is_fitted = False

    def train(self, X: pd.DataFrame, y: pd.Series, test_size: float = 0.2, verbose: bool = True):
        self.feature_names = list(X.columns)
        y_mapped = y.map(self.LABEL_MAP)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y_mapped, test_size=test_size, shuffle=False  # preserve time order
        )

        X_train_s = self.scaler.fit_transform(X_train)
        X_test_s = self.scaler.transform(X_test)

        self.model.fit(X_train_s, y_train)
        self.is_fitted = True

        preds = self.model.predict(X_test_s)
        acc = accuracy_score(y_test, preds)
        if verbose:
            logger.info("Model trained (%s). Test accuracy: %.4f", self.model_type, acc)
            logger.info("\n%s", classification_report(y_test, preds, zero_division=0))
        return {"accuracy": acc, "report": classification_report(y_test, preds, zero_division=0, output_dict=True)}

    def predict(self, X: pd.DataFrame) -> tuple[int, float]:
        """Returns (signal, confidence) for the LAST row of X."""
        if not self.is_fitted:
            raise RuntimeError("Model is not trained/loaded yet.")
        X = X[self.feature_names]
        X_s = self.scaler.transform(X)
        proba = self.model.predict_proba(X_s)[-1]
        pred_class = int(np.argmax(proba))
        confidence = float(proba[pred_class])
        signal = self.INV_LABEL_MAP[pred_class]
        return signal, confidence

    def save(self, path: str = None):
        path = path or os.path.join(config.MODEL_DIR, f"{self.model_type}_model.joblib")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        joblib.dump({
            "model": self.model,
            "scaler": self.scaler,
            "feature_names": self.feature_names,
            "model_type": self.model_type,
        }, path)
        logger.info("Model saved to %s", path)

    def load(self, path: str = None):
        path = path or os.path.join(config.MODEL_DIR, f"{self.model_type}_model.joblib")
        bundle = joblib.load(path)
        self.model = bundle["model"]
        self.scaler = bundle["scaler"]
        self.feature_names = bundle["feature_names"]
        self.model_type = bundle["model_type"]
        self.is_fitted = True
        logger.info("Model loaded from %s", path)
        return self
