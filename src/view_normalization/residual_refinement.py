"""Lightweight residual correction hooks."""

from __future__ import annotations

from typing import Dict, Iterable, List, Tuple


Trajectory = List[Tuple[int, float, float]]


def estimate_mean_residual(source_points: Trajectory, reference_points: Trajectory) -> Tuple[float, float]:
    src = {int(frame): (float(x), float(y)) for frame, x, y in source_points}
    ref = {int(frame): (float(x), float(y)) for frame, x, y in reference_points}
    common = sorted(set(src) & set(ref))
    if not common:
        return 0.0, 0.0
    dx = sum(ref[frame][0] - src[frame][0] for frame in common) / len(common)
    dy = sum(ref[frame][1] - src[frame][1] for frame in common) / len(common)
    return float(dx), float(dy)


def apply_residual_offset(points: Trajectory, offset: Tuple[float, float]) -> Trajectory:
    dx, dy = offset
    return [(int(frame), float(x) + dx, float(y) + dy) for frame, x, y in points]


def apply_grid_residual(
    points: Iterable[Tuple[int, float, float]],
    residual_field: Dict[str, object] | None,
) -> Trajectory:
    """Apply a simple local residual field.

    The demo config uses an empty field. A full experiment can pass cells shaped
    as {"x_min", "y_min", "x_max", "y_max", "dx", "dy"}.
    """

    cells = list((residual_field or {}).get("cells", [])) if residual_field else []
    refined: Trajectory = []
    for frame, x, y in points:
        rx, ry = float(x), float(y)
        for cell in cells:
            if (
                float(cell["x_min"]) <= rx <= float(cell["x_max"])
                and float(cell["y_min"]) <= ry <= float(cell["y_max"])
            ):
                rx += float(cell.get("dx", 0.0))
                ry += float(cell.get("dy", 0.0))
                break
        refined.append((int(frame), rx, ry))
    return refined

