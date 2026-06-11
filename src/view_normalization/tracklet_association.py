"""Local tracklet association for cross-view normalization."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple


Trajectory = List[Tuple[int, float, float]]


@dataclass
class TrackletAssociation:
    source_camera_id: str
    source_track_id: str
    reference_track_id: str
    overlap_frames: int
    mean_distance: float
    direction_cosine: float
    score: float


def _by_frame(points: Trajectory) -> Dict[int, Tuple[float, float]]:
    return {int(frame): (float(x), float(y)) for frame, x, y in points}


def _direction(points: Trajectory) -> Tuple[float, float]:
    ordered = sorted(points)
    if len(ordered) < 2:
        return 0.0, 0.0
    _, x0, y0 = ordered[0]
    _, x1, y1 = ordered[-1]
    return float(x1 - x0), float(y1 - y0)


def _direction_cosine(a: Trajectory, b: Trajectory) -> float:
    ax, ay = _direction(a)
    bx, by = _direction(b)
    denom = math.hypot(ax, ay) * math.hypot(bx, by)
    if denom <= 1e-9:
        return 1.0
    return (ax * bx + ay * by) / denom


def associate_tracklets(
    source_tracks: List[Dict[str, object]],
    reference_tracks: List[Dict[str, object]],
    *,
    max_mean_distance: float = 25.0,
    min_overlap_frames: int = 8,
    min_direction_cosine: float = 0.70,
) -> List[TrackletAssociation]:
    candidates: List[TrackletAssociation] = []
    ref_by_id = {str(track["track_id"]): track for track in reference_tracks}

    for src in source_tracks:
        src_points = src["trajectory"]  # type: ignore[index]
        src_frames = _by_frame(src_points)  # type: ignore[arg-type]
        for ref in reference_tracks:
            if str(src["category"]) != str(ref["category"]):
                continue
            ref_points = ref["trajectory"]  # type: ignore[index]
            ref_frames = _by_frame(ref_points)  # type: ignore[arg-type]
            overlap = sorted(set(src_frames) & set(ref_frames))
            if len(overlap) < min_overlap_frames:
                continue
            distances = [
                math.hypot(src_frames[frame][0] - ref_frames[frame][0], src_frames[frame][1] - ref_frames[frame][1])
                for frame in overlap
            ]
            mean_distance = sum(distances) / len(distances)
            direction_cosine = _direction_cosine(src_points, ref_points)  # type: ignore[arg-type]
            if mean_distance > max_mean_distance or direction_cosine < min_direction_cosine:
                continue
            score = mean_distance + (1.0 - direction_cosine) * max_mean_distance
            candidates.append(
                TrackletAssociation(
                    source_camera_id=str(src["camera_id"]),
                    source_track_id=str(src["track_id"]),
                    reference_track_id=str(ref["track_id"]),
                    overlap_frames=len(overlap),
                    mean_distance=mean_distance,
                    direction_cosine=direction_cosine,
                    score=score,
                )
            )

    used_src = set()
    used_ref = set()
    selected: List[TrackletAssociation] = []
    for cand in sorted(candidates, key=lambda item: item.score):
        if cand.source_track_id in used_src or cand.reference_track_id in used_ref:
            continue
        if cand.reference_track_id not in ref_by_id:
            continue
        selected.append(cand)
        used_src.add(cand.source_track_id)
        used_ref.add(cand.reference_track_id)
    return selected

