"""Feature alignment and numeric flattening helpers."""

from __future__ import annotations

from typing import Any

import numpy as np


def flatten_numeric_payload(payload: Any) -> list[float]:
    """Extract numeric leaves from nested feature payloads in encounter order."""
    values: list[float] = []

    if isinstance(payload, dict):
        for value in payload.values():
            values.extend(flatten_numeric_payload(value))
        return values

    if isinstance(payload, list):
        for item in payload:
            values.extend(flatten_numeric_payload(item))
        return values

    if isinstance(payload, (int, float)) and not isinstance(payload, bool):
        values.append(float(payload))

    return values


def build_aligned_feature_matrix(feature_payloads: list[dict[str, Any] | list[Any]]) -> np.ndarray:
    """Convert heterogeneous payloads into a dense row-aligned matrix."""
    rows = [np.asarray(flatten_numeric_payload(payload), dtype=float) for payload in feature_payloads]
    if not rows:
        return np.empty((0, 0), dtype=float)

    max_width = max(row.shape[0] for row in rows)
    matrix = np.zeros((len(rows), max_width), dtype=float)
    for row_index, row in enumerate(rows):
        matrix[row_index, : row.shape[0]] = row
    return matrix