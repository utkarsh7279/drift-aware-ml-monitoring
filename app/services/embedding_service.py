"""Embedding generation utilities for feature vectors."""

from __future__ import annotations

import numpy as np

from app.config import settings


class EmbeddingService:
    """Generates fixed-size embeddings from raw numeric feature vectors."""

    def build_embedding(self, features: list[float]) -> list[float]:
        """Create a deterministic fixed-size embedding from feature values.

        Args:
            features: Raw numeric feature vector.

        Returns:
            list[float]: Embedding vector sized to EMBEDDING_DIM.
        """
        feature_array = np.asarray(features, dtype=float)
        if feature_array.size == 0:
            return [0.0] * settings.embedding_dim

        if feature_array.size >= settings.embedding_dim:
            return feature_array[: settings.embedding_dim].astype(float).tolist()

        # Pad short vectors with their mean to maintain stable representation size.
        padded = np.pad(
            feature_array,
            (0, settings.embedding_dim - feature_array.size),
            mode="constant",
            constant_values=float(feature_array.mean()),
        )
        return padded.astype(float).tolist()
