"""RUMI multi-level index implementation."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional

from src.data_schema import NormalizedRecord, QueryRelation, Region, RelationUnit, relation_to_dict
from src.indexing.relation_unit import (
    angle_in_range,
    build_frame_map,
    distance_bucket,
    locate_region,
    relation_from_points,
)


class RUMIIndex:
    """Category-pair, region, and distance-bucket index."""

    def __init__(self, distance_bin_count: int = 8, plane_diagonal: Optional[float] = None) -> None:
        self.distance_bin_count = int(distance_bin_count)
        self.plane_diagonal = float(plane_diagonal) if plane_diagonal else 1.0
        self.records: Dict[int, NormalizedRecord] = {}
        self.regions: List[Region] = []
        self.units: List[RelationUnit] = []
        self.index: Dict[str, Dict[str, Dict[str, List[RelationUnit]]]] = defaultdict(
            lambda: defaultdict(lambda: defaultdict(list))
        )
        self.frame_points: Dict[int, Dict[int, tuple[float, float]]] = {}

    def build(
        self,
        records: Iterable[NormalizedRecord],
        regions: Iterable[Region],
        config: Optional[Dict[str, Any]] = None,
    ) -> "RUMIIndex":
        cfg = config or {}
        self.records = {int(record.record_id): record for record in records}
        self.regions = list(regions)
        self.distance_bin_count = int(cfg.get("distance_bin_count", self.distance_bin_count))
        self.plane_diagonal = float(cfg.get("plane_diagonal", self._infer_plane_diagonal()))
        self.frame_points = build_frame_map(self.records.values())
        self.units = []
        self.index = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))

        unit_id = 1
        for frame_id in sorted(self.frame_points):
            frame_objects = self.frame_points[frame_id]
            object_ids = sorted(frame_objects)
            for src_id in object_ids:
                src_record = self.records[src_id]
                src_xy = frame_objects[src_id]
                region = locate_region(src_xy[0], src_xy[1], self.regions)
                if region is None:
                    continue
                for dst_id in object_ids:
                    if src_id == dst_id:
                        continue
                    dst_record = self.records[dst_id]
                    dst_xy = frame_objects[dst_id]
                    unit = relation_from_points(
                        unit_id,
                        frame_id,
                        src_record,
                        dst_record,
                        src_xy,
                        dst_xy,
                        region,
                        self.plane_diagonal,
                        self.distance_bin_count,
                    )
                    self.units.append(unit)
                    self.index[unit.category_pair][str(unit.region_id)][str(unit.distance_bucket)].append(unit)
                    unit_id += 1
        return self

    def _infer_plane_diagonal(self) -> float:
        if not self.regions:
            return 1.0
        x_min = min(region.x_min for region in self.regions)
        y_min = min(region.y_min for region in self.regions)
        x_max = max(region.x_max for region in self.regions)
        y_max = max(region.y_max for region in self.regions)
        return ((x_max - x_min) ** 2 + (y_max - y_min) ** 2) ** 0.5

    def relation_bucket_range(self, relation: QueryRelation) -> range:
        if relation.distance_bucket is not None:
            center = int(relation.distance_bucket)
            return range(max(0, center - 1), min(self.distance_bin_count - 1, center + 1) + 1)
        dmin = 0.0 if relation.distance_min is None else float(relation.distance_min)
        dmax = self.plane_diagonal if relation.distance_max is None else float(relation.distance_max)
        bmin = distance_bucket(max(0.0, dmin), self.plane_diagonal, self.distance_bin_count)
        bmax = distance_bucket(max(dmin, dmax), self.plane_diagonal, self.distance_bin_count)
        return range(max(0, bmin - 1), min(self.distance_bin_count - 1, bmax + 1) + 1)

    def lookup(self, relation: QueryRelation) -> List[RelationUnit]:
        category_pair = relation.category_pair
        if category_pair is None:
            src_cat, dst_cat = relation.src, relation.dst
            category_pair = f"{src_cat}->{dst_cat}"
        by_region = self.index.get(str(category_pair), {})
        region_ids = [str(relation.region_id)] if relation.region_id is not None else list(by_region.keys())
        result: List[RelationUnit] = []
        for region_id in region_ids:
            by_bin = by_region.get(str(region_id), {})
            for bucket in self.relation_bucket_range(relation):
                for unit in by_bin.get(str(bucket), []):
                    if relation.distance_min is not None and unit.distance < float(relation.distance_min):
                        continue
                    if relation.distance_max is not None and unit.distance > float(relation.distance_max):
                        continue
                    if not angle_in_range(unit.angle_deg, relation.angle_min_deg, relation.angle_max_deg):
                        continue
                    result.append(unit)
        return result

    def lookup_count(self, relation: QueryRelation) -> int:
        return len(self.lookup(relation))

    def stats(self) -> Dict[str, Any]:
        key_count = 0
        posting_count = 0
        for by_region in self.index.values():
            for by_bucket in by_region.values():
                key_count += len(by_bucket)
                for units in by_bucket.values():
                    posting_count += len(units)
        return {
            "record_count": len(self.records),
            "frame_count": len(self.frame_points),
            "relation_unit_count": len(self.units),
            "key_count": key_count,
            "posting_count": posting_count,
            "distance_bin_count": self.distance_bin_count,
            "plane_diagonal": self.plane_diagonal,
        }

    def to_bundle(self) -> Dict[str, Any]:
        nested: Dict[str, Dict[str, Dict[str, List[Dict[str, Any]]]]] = {}
        for category_pair, by_region in self.index.items():
            nested[category_pair] = {}
            for region_id, by_bucket in by_region.items():
                nested[category_pair][region_id] = {}
                for bucket_id, units in by_bucket.items():
                    nested[category_pair][region_id][bucket_id] = [relation_to_dict(unit) for unit in units]
        return {
            "index": nested,
            "distance_bin_count": self.distance_bin_count,
            "plane_diagonal": self.plane_diagonal,
            "stats": self.stats(),
        }

