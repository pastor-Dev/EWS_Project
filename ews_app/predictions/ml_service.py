"""
predictions/ml_service.py
-------------------------
The bridge between Django and the trained Random Forest model.

Architectural pattern: SINGLETON SERVICE
    The model is loaded ONCE at server startup and reused for every
    prediction request. Loading a .pkl file takes ~1 second; doing
    it on every request would make the app feel sluggish.
"""

import logging
from typing import Dict, List, Tuple

import joblib
import pandas as pd
from django.conf import settings

logger = logging.getLogger(__name__)


class PredictionService:
    """
    Singleton service that loads the Random Forest model once and exposes
    a clean interface for making predictions on new data.
    """

    _instance = None
    _model = None
    _metadata = None

    def __new__(cls):
        """Singleton pattern: return the same instance every time."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_model()
        return cls._instance

    def _load_model(self):
        """Load the model and metadata from disk. Called once on first init."""
        try:
            self._model = joblib.load(settings.ML_MODEL_PATH)
            self._metadata = joblib.load(settings.ML_METADATA_PATH)
            logger.info(
                "ML model loaded successfully. Training accuracy: %.4f",
                self._metadata.get('training_accuracy', 0),
            )
        except FileNotFoundError as exc:
            logger.error("Model files not found: %s", exc)
            raise RuntimeError(
                f"Model artifacts missing. Expected at: "
                f"{settings.ML_MODEL_PATH}"
            ) from exc

    @property
    def feature_columns(self) -> List[str]:
        """Ordered list of feature names the model expects."""
        return self._metadata['feature_columns']

    @property
    def feature_importances(self) -> Dict[str, float]:
        """Map of {feature_name: importance_score}."""
        return self._metadata['feature_importances']

    @property
    def training_accuracy(self) -> float:
        return self._metadata.get('training_accuracy', 0)

    def predict_dataframe(self, df: pd.DataFrame) -> List[Tuple[str, float]]:
        """
        Run predictions on a cleaned DataFrame.

        Args:
            df: pandas DataFrame containing all feature columns.

        Returns:
            List of tuples: (predicted_label, confidence_score)

        Raises:
            ValueError if any required feature column is missing.
        """
        missing = set(self.feature_columns) - set(df.columns)
        if missing:
            raise ValueError(
                f"CSV is missing required columns: {sorted(missing)}"
            )

        # Re-order columns to match training order — critical for sklearn
        X = df[self.feature_columns].astype(float)

        labels = self._model.predict(X)
        probabilities = self._model.predict_proba(X)

        class_to_index = {c: i for i, c in enumerate(self._model.classes_)}
        results = []
        for label, probs in zip(labels, probabilities):
            confidence = float(probs[class_to_index[label]])
            results.append((str(label), confidence))

        return results


def get_prediction_service() -> PredictionService:
    """Return the singleton instance (creating it on first call)."""
    return PredictionService()