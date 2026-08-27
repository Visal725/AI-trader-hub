"""
Optuna-based hyperparameter search for the trading model. Uses a
time-respecting split (no shuffling) since this is financial time series.
"""
import logging

import optuna
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from sklearn.preprocessing import StandardScaler

import config
from ai.models import AITradingModel, _build_backend

logger = logging.getLogger("mt5_ai_trader.tuning")
optuna.logging.set_verbosity(optuna.logging.WARNING)


def _objective_xgboost(trial, X_train, y_train, X_val, y_val):
    params = {
        "n_estimators": trial.suggest_int("n_estimators", 100, 500, step=50),
        "max_depth": trial.suggest_int("max_depth", 3, 9),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
        "subsample": trial.suggest_float("subsample", 0.6, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
        "objective": "multi:softprob",
        "num_class": 3,
        "eval_metric": "mlogloss",
        "n_jobs": -1,
    }
    model = _build_backend("xgboost", params)
    model.fit(X_train, y_train)
    preds = model.predict(X_val)
    return accuracy_score(y_val, preds)


def _objective_random_forest(trial, X_train, y_train, X_val, y_val):
    params = {
        "n_estimators": trial.suggest_int("n_estimators", 100, 600, step=50),
        "max_depth": trial.suggest_int("max_depth", 3, 15),
        "min_samples_split": trial.suggest_int("min_samples_split", 2, 20),
        "class_weight": "balanced",
        "n_jobs": -1,
    }
    model = _build_backend("random_forest", params)
    model.fit(X_train, y_train)
    preds = model.predict(X_val)
    return accuracy_score(y_val, preds)


OBJECTIVES = {
    "xgboost": _objective_xgboost,
    "random_forest": _objective_random_forest,
}


def tune_hyperparameters(X: pd.DataFrame, y: pd.Series, model_type: str = None,
                          n_trials: int = 40) -> dict:
    model_type = model_type or config.MODEL_TYPE
    if model_type not in OBJECTIVES:
        raise ValueError(f"No tuning objective defined for model_type={model_type}")

    y_mapped = y.map(AITradingModel.LABEL_MAP)
    X_train, X_val, y_train, y_val = train_test_split(X, y_mapped, test_size=0.2, shuffle=False)

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_val_s = scaler.transform(X_val)

    objective_fn = OBJECTIVES[model_type]
    study = optuna.create_study(direction="maximize")
    study.optimize(
        lambda trial: objective_fn(trial, X_train_s, y_train, X_val_s, y_val),
        n_trials=n_trials,
        show_progress_bar=False,
    )

    logger.info("Best params for %s: %s (accuracy=%.4f)",
                model_type, study.best_params, study.best_value)
    return {"best_params": study.best_params, "best_accuracy": study.best_value}
