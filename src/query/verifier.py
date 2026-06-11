"""Spatial and temporal verification for candidate mappings."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, Iterable, List, Tuple

from src.data_schema import QueryPattern, QueryResult, QueryStats
from src.indexing.relation_unit import angle_in_range, compute_angle_deg, compute_distance
from src.indexing.rumi_index import RUMIIndex
from src.query.candidate_generation import CandidateFrameMapping


def _mapping_key(mapping: Dict[str, int]) -> Tuple[Tuple[str, int], ...]:
    return tuple(sorted((str(k), int(v)) for k, v in mapping.items()))


def verify_candidate_frame(index: RUMIIndex, pattern: QueryPattern, candidate: CandidateFrameMapping) -> bool:
    points = index.frame_points.get(int(candidate.frame_id), {})
    for relation in pattern.relations:
        src_id = candidate.matched_records.get(relation.src)
        dst_id = candidate.matched_records.get(relation.dst)
        if src_id is None or dst_id is None:
            return False
        src_xy = points.get(int(src_id))
        dst_xy = points.get(int(dst_id))
        if src_xy is None or dst_xy is None:
            return False
        distance = compute_distance(src_xy[0], src_xy[1], dst_xy[0], dst_xy[1])
        angle = compute_angle_deg(src_xy[0], src_xy[1], dst_xy[0], dst_xy[1])
        if relation.distance_min is not None and distance < float(relation.distance_min):
            return False
        if relation.distance_max is not None and distance > float(relation.distance_max):
            return False
        if not angle_in_range(angle, relation.angle_min_deg, relation.angle_max_deg):
            return False
    return True


def _segments(frames: Iterable[int]) -> List[Tuple[int, int]]:
    ordered = sorted(set(int(frame) for frame in frames))
    if not ordered:
        return []
    result: List[Tuple[int, int]] = []
    start = prev = ordered[0]
    for frame in ordered[1:]:
        if frame == prev + 1:
            prev = frame
            continue
        result.append((start, prev))
        start = prev = frame
    result.append((start, prev))
    return result


def verify_temporal_windows(
    index: RUMIIndex,
    pattern: QueryPattern,
    candidates: List[CandidateFrameMapping],
    stats: QueryStats,
) -> List[QueryResult]:
    valid_by_mapping: Dict[Tuple[Tuple[str, int], ...], List[int]] = defaultdict(list)
    mapping_lookup: Dict[Tuple[Tuple[str, int], ...], Dict[str, int]] = {}
    checked = 0
    for candidate in candidates:
        checked += 1
        if verify_candidate_frame(index, pattern, candidate):
            key = _mapping_key(candidate.matched_records)
            valid_by_mapping[key].append(int(candidate.frame_id))
            mapping_lookup[key] = dict(candidate.matched_records)

    results: List[QueryResult] = []
    min_len = max(1, int(pattern.time_window))
    for key, frames in valid_by_mapping.items():
        for start, end in _segments(frames):
            length = end - start + 1
            if length < min_len:
                continue
            window_start = start
            window_end = start + min_len - 1
            mapping = mapping_lookup[key]
            matched_categories = {
                vertex: index.records[record_id].category
                for vertex, record_id in mapping.items()
                if record_id in index.records
            }
            refs = []
            for record_id in sorted(set(mapping.values())):
                refs.extend(index.records[record_id].source_refs)
            results.append(
                QueryResult(
                    query_id=pattern.query_id,
                    rank=0,
                    score=float(min_len),
                    frame_start=window_start,
                    frame_end=window_end,
                    matched_records=mapping,
                    matched_categories=matched_categories,
                    source_refs=refs,
                    stats=stats,
                )
            )

    stats.verified_windows = checked
    ranked = sorted(results, key=lambda item: (-item.score, item.frame_start, sorted(item.matched_records.values())))
    for rank, result in enumerate(ranked[: pattern.top_k], 1):
        result.rank = rank
    return ranked[: pattern.top_k]

