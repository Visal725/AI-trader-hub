"""
Incremental learning using `river` so the bot can keep adapting between
full retrains, learning from each closed trade's realized outcome
(profitable / not) without needing to retrain on the full history each time.
"""
import logging
import os

import joblib
from river import linear_model, preprocessing, metrics, compose

import config

logger = logging.getLogger("mt5_ai_trader.online")


class OnlineLearner:
    def __init__(self):
        self.model = compose.Pipeline(
            preprocessing.StandardScaler(),
            linear_model.LogisticRegression(),
        )
        self.metric = metrics.Accuracy()
        self.n_updates = 0

    def predict_one(self, features: dict) -> float:
        """Returns probability of the 'profitable' class (1)."""
        proba = self.model.predict_proba_one(features)
        return proba.get(1, 0.5)

    def learn_one(self, features: dict, outcome_label: int):
        """
        outcome_label: 1 if the trade that these features preceded was
        profitable, 0 otherwise. Call this when a position closes.
        """
        pred = self.model.predict_one(features)
        if pred is not None:
            self.metric.update(outcome_label, pred)
        self.model.learn_one(features, outcome_label)
        self.n_updates += 1
        if self.n_updates % 20 == 0:
            logger.info("Online learner updated (%d samples). Running accuracy: %.3f",
                        self.n_updates, self.metric.get())

    def save(self, path: str = None):
        path = path or os.path.join(config.MODEL_DIR, "online_learner.joblib")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        joblib.dump(self.model, path)

    def load(self, path: str = None):
        path = path or os.path.join(config.MODEL_DIR, "online_learner.joblib")
        if os.path.exists(path):
            self.model = joblib.load(path)
            logger.info("Online learner state loaded from %s", path)
        return self
