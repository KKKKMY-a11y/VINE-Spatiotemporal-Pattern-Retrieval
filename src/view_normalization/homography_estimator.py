"""Homography and affine-like transform estimation from paired anchors."""

from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

import numpy as np


PointMap = Dict[str, Tuple[float, float]]


def _common_points(source_anchors: PointMap, reference_anchors: PointMap) -> Tuple[np.ndarray, np.ndarray]:
    names = sorted(set(source_anchors) & set(reference_anchors))
    if len(names) < 3:
        raise ValueError("At least three common anchors are required for a transform.")
    src = np.asarray([source_anchors[name] for name in names], dtype=float)
    dst = np.asarray([reference_anchors[name] for name in names], dtype=float)
    return src, dst


def estimate_affine(source_anchors: PointMap, reference_anchors: PointMap) -> np.ndarray:
    src, dst = _common_points(source_anchors, reference_anchors)
    rows: List[List[float]] = []
    values: List[float] = []
    for (x, y), (u, v) in zip(src, dst):
        rows.append([x, y, 1.0, 0.0, 0.0, 0.0])
        rows.append([0.0, 0.0, 0.0, x, y, 1.0])
        values.extend([u, v])
    params, *_ = np.linalg.lstsq(np.asarray(rows), np.asarray(values), rcond=None)
    a, b, c, d, e, f = params
    return np.asarray([[a, b, c], [d, e, f], [0.0, 0.0, 1.0]], dtype=float)


def estimate_homography(source_anchors: PointMap, reference_anchors: PointMap) -> np.ndarray:
    src, dst = _common_points(source_anchors, reference_anchors)
    if len(src) < 4:
        return estimate_affine(source_anchors, reference_anchors)

    rows: List[List[float]] = []
    for (x, y), (u, v) in zip(src, dst):
        rows.append([-x, -y, -1.0, 0.0, 0.0, 0.0, u * x, u * y, u])
        rows.append([0.0, 0.0, 0.0, -x, -y, -1.0, v * x, v * y, v])
    _, _, vt = np.linalg.svd(np.asarray(rows, dtype=float))
    h = vt[-1].reshape(3, 3)
    if abs(h[2, 2]) > 1e-12:
        h = h / h[2, 2]
    return h


def estimate_transform(
    source_anchors: PointMap,
    reference_anchors: PointMap,
    method: str = "ransac",
) -> np.ndarray:
    """Return a 3x3 transform.

    The public artifact exposes a RANSAC-compatible argument. The demo uses all
    anchors deterministically; larger experiments can replace this function with a
    robust estimator without changing the pipeline interface.
    """

    if method in {"affine", "least_squares_affine"}:
        return estimate_affine(source_anchors, reference_anchors)
    return estimate_homography(source_anchors, reference_anchors)


def transform_points(points: Iterable[Tuple[float, float]], matrix: np.ndarray) -> List[Tuple[float, float]]:
    result: List[Tuple[float, float]] = []
    h = np.asarray(matrix, dtype=float)
    for x, y in points:
        vec = h @ np.asarray([float(x), float(y), 1.0])
        scale = vec[2] if abs(vec[2]) > 1e-12 else 1.0
        result.append((float(vec[0] / scale), float(vec[1] / scale)))
    return result

