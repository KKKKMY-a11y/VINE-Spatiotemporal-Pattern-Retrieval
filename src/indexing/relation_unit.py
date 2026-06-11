"""Relation-unit construction utilities for the RUMI index."""

from __future__ import annotations

import math
from typing import Iterable, List

from src.data_schema import NormalizedRecord, Region, RelationUnit


def compute_distance(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.hypot(float(x2) - float(x1), float(y2) - float(y1))


def compute_angle_deg(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.degrees(math.atan2(float(y2) - float(y1), float(x2) - float(x1)))


def angle_in_range(angle: float, angle_min: float | None, angle_max: float | None) -> bool:
    if angle_min is None and angle_max is None:
        return True
    amin = -180.0 if angle_min is None else float(angle_min)
    amax = 180.0 if angle_max is None else float(angle_max)
    value = ((float(angle) + 180.0) % 360.0) - 180.0
    if amin <= amax:
        return amin <= value <= amax
    return value >= amin or value <= amax


def distance_bucket(distance: float, plane_diagonal: float, bucket_count: int) -> int:
    if bucket_count <= 0:
        raise ValueError("bucket_count must be positive.")
    diagonal = max(float(plane_diagonal), 1e-9)
    return min(int((float(distance) / diagonal) * bucket_count), bucket_count - 1)


def locate_region(x: float, y: float, regions: Iterable[Region]) -> Region | None:
    for region in regions:
        if region.contains(x, y):
            return region
    return None


def relation_from_points(
    unit_id: int,
    frame_id: int,
    src_record: NormalizedRecord,
    dst_record: NormalizedRecord,
    src_xy: tuple[float, float],
    dst_xy: tuple[float, float],
    region: Region,
    plane_diagonal: float,
    bucket_count: int,
) -> RelationUnit:
    distance = compute_distance(src_xy[0], src_xy[1], dst_xy[0], dst_xy[1])
    bucket = distance_bucket(distance, plane_diagonal, bucket_count)
    category_pair = f"{src_record.category}->{dst_record.category}"
    return RelationUnit(
        unit_id=unit_id,
        frame_id=int(frame_id),
        interval_id=f"{frame_id}:{src_record.record_id}->{dst_record.record_id}",
        src_id=int(src_record.record_id),
        dst_id=int(dst_record.record_id),
        src_category=src_record.category,
        dst_category=dst_record.category,
        category_pair=category_pair,
        region_id=int(region.region_id),
        distance=distance,
        distance_bucket=bucket,
        angle_deg=compute_angle_deg(src_xy[0], src_xy[1], dst_xy[0], dst_xy[1]),
        source_refs=list(src_record.source_refs) + list(dst_record.source_refs),
    )


def build_frame_map(records: Iterable[NormalizedRecord]) -> dict[int, dict[int, tuple[float, float]]]:
    frame_map: dict[int, dict[int, tuple[float, float]]] = {}
    for record in records:
        for frame, x, y in record.trajectory:
            frame_map.setdefault(int(frame), {})[int(record.record_id)] = (float(x), float(y))
    return frame_map

