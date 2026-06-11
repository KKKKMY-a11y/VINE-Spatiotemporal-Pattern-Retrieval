"""Shared data contracts for the VINE implementation artifact.

The structures describe camera-specific tracks, view-normalized records,
RUMI relation units, query patterns, ranked temporal windows, and runtime
statistics.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class CameraConfig:
    camera_id: str
    width: int
    height: int
    is_reference: bool = False
    homography_to_reference: Optional[List[List[float]]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RawTrackPoint:
    camera_id: str
    track_id: str
    category: str
    frame_id: int
    x: float
    y: float
    confidence: float = 1.0
    attributes: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SourceReference:
    camera_id: str
    original_track_id: str
    frame_start: int
    frame_end: int
    role: str = "single_view"


@dataclass
class NormalizedRecord:
    record_id: int
    category: str
    trajectory: List[Tuple[int, float, float]]
    source_refs: List[SourceReference] = field(default_factory=list)
    camera_ids: List[str] = field(default_factory=list)
    original_track_ids: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def point_at(self, frame_id: int) -> Optional[Tuple[float, float]]:
        for frame, x, y in self.trajectory:
            if int(frame) == int(frame_id):
                return float(x), float(y)
        return None

    @property
    def frame_start(self) -> int:
        return min(int(frame) for frame, _, _ in self.trajectory)

    @property
    def frame_end(self) -> int:
        return max(int(frame) for frame, _, _ in self.trajectory)


@dataclass
class Region:
    region_id: int
    x_min: float
    y_min: float
    x_max: float
    y_max: float
    label: str = ""
    reliability: float = 1.0

    def contains(self, x: float, y: float) -> bool:
        return self.x_min <= float(x) <= self.x_max and self.y_min <= float(y) <= self.y_max

    @property
    def diagonal(self) -> float:
        dx = self.x_max - self.x_min
        dy = self.y_max - self.y_min
        return (dx * dx + dy * dy) ** 0.5


@dataclass
class RelationUnit:
    unit_id: int
    frame_id: int
    interval_id: str
    src_id: int
    dst_id: int
    src_category: str
    dst_category: str
    category_pair: str
    region_id: int
    distance: float
    distance_bucket: int
    angle_deg: float
    source_refs: List[SourceReference] = field(default_factory=list)


@dataclass
class QueryObject:
    object_id: str
    category: str
    region_id: Optional[int] = None


@dataclass
class QueryRelation:
    relation_id: str
    src: str
    dst: str
    category_pair: Optional[str] = None
    region_id: Optional[int] = None
    distance_min: Optional[float] = None
    distance_max: Optional[float] = None
    distance_bucket: Optional[int] = None
    angle_min_deg: Optional[float] = None
    angle_max_deg: Optional[float] = None
    time_window: Optional[int] = None


@dataclass
class QueryPattern:
    query_id: str
    objects: List[QueryObject]
    relations: List[QueryRelation]
    time_window: int = 5
    top_k: int = 5
    expected_record_ids: List[int] = field(default_factory=list)
    description: str = ""


@dataclass
class QueryStats:
    strategy: str
    planning_time_ms: float = 0.0
    query_latency_ms: float = 0.0
    candidate_accesses: int = 0
    candidate_frame_mappings: int = 0
    verified_windows: int = 0
    reference_relation_id: str = ""
    support_relation_order: List[str] = field(default_factory=list)


@dataclass
class QueryResult:
    query_id: str
    rank: int
    score: float
    frame_start: int
    frame_end: int
    matched_records: Dict[str, int]
    matched_categories: Dict[str, str]
    source_refs: List[SourceReference] = field(default_factory=list)
    stats: Optional[QueryStats] = None


def source_ref_to_dict(ref: SourceReference) -> Dict[str, Any]:
    return {
        "camera_id": ref.camera_id,
        "original_track_id": ref.original_track_id,
        "frame_start": ref.frame_start,
        "frame_end": ref.frame_end,
        "role": ref.role,
    }


def source_ref_from_dict(payload: Dict[str, Any]) -> SourceReference:
    return SourceReference(
        camera_id=str(payload["camera_id"]),
        original_track_id=str(payload["original_track_id"]),
        frame_start=int(payload.get("frame_start", payload.get("start_frame", 0))),
        frame_end=int(payload.get("frame_end", payload.get("end_frame", 0))),
        role=str(payload.get("role", "single_view")),
    )


def record_to_dict(record: NormalizedRecord) -> Dict[str, Any]:
    return {
        "record_id": record.record_id,
        "object_id": record.record_id,
        "category": record.category,
        "trajectory": [
            {"frame_id": int(frame), "x": float(x), "y": float(y)}
            for frame, x, y in record.trajectory
        ],
        "source_refs": [source_ref_to_dict(ref) for ref in record.source_refs],
        "camera_ids": list(record.camera_ids),
        "original_track_ids": list(record.original_track_ids),
        "metadata": dict(record.metadata),
    }


def relation_to_dict(unit: RelationUnit) -> Dict[str, Any]:
    return {
        "unit_id": unit.unit_id,
        "frame_id": unit.frame_id,
        "interval_id": unit.interval_id,
        "source_object_id": unit.src_id,
        "target_object_id": unit.dst_id,
        "src_id": unit.src_id,
        "dst_id": unit.dst_id,
        "source_category": unit.src_category,
        "target_category": unit.dst_category,
        "category_pair": unit.category_pair,
        "region_id": unit.region_id,
        "distance": unit.distance,
        "distance_bin": unit.distance_bucket,
        "distance_bucket": unit.distance_bucket,
        "angle_deg": unit.angle_deg,
        "source_refs": [source_ref_to_dict(ref) for ref in unit.source_refs],
    }

