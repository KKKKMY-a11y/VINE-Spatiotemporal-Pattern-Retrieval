"""Candidate generation from a RUMI query plan."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from src.data_schema import RelationUnit
from src.indexing.rumi_index import RUMIIndex
from src.query.query_planner import QueryPlan


@dataclass
class CandidateFrameMapping:
    frame_id: int
    matched_records: Dict[str, int]
    relation_unit_ids: List[int] = field(default_factory=list)


@dataclass
class CandidateGenerationOutput:
    candidates: List[CandidateFrameMapping]
    relation_accesses: int
    relation_lookup_counts: Dict[str, int]


def _extend_mapping(
    mapping: Dict[str, int],
    relation_src: str,
    relation_dst: str,
    unit: RelationUnit,
) -> Dict[str, int] | None:
    next_mapping = dict(mapping)
    checks = [(relation_src, unit.src_id), (relation_dst, unit.dst_id)]
    used = {obj_id: vertex for vertex, obj_id in next_mapping.items()}
    for vertex_id, object_id in checks:
        if vertex_id in next_mapping and next_mapping[vertex_id] != object_id:
            return None
        owner = used.get(object_id)
        if owner is not None and owner != vertex_id:
            return None
        next_mapping[vertex_id] = object_id
        used[object_id] = vertex_id
    return next_mapping


def generate_candidates(index: RUMIIndex, plan: QueryPlan) -> CandidateGenerationOutput:
    partials: List[Tuple[int | None, Dict[str, int], List[int]]] = [(None, {}, [])]
    relation_accesses = 0
    relation_lookup_counts: Dict[str, int] = {}

    for relation in plan.ordered_relations:
        units = index.lookup(relation)
        relation_lookup_counts[relation.relation_id] = len(units)
        next_partials: List[Tuple[int | None, Dict[str, int], List[int]]] = []
        for frame_id, mapping, unit_ids in partials:
            for unit in units:
                relation_accesses += 1
                if frame_id is not None and int(unit.frame_id) != int(frame_id):
                    continue
                extended = _extend_mapping(mapping, relation.src, relation.dst, unit)
                if extended is None:
                    continue
                next_partials.append((int(unit.frame_id), extended, unit_ids + [unit.unit_id]))
        partials = next_partials
        if not partials:
            break

    candidates = [
        CandidateFrameMapping(frame_id=int(frame_id), matched_records=mapping, relation_unit_ids=unit_ids)
        for frame_id, mapping, unit_ids in partials
        if frame_id is not None
    ]
    return CandidateGenerationOutput(
        candidates=candidates,
        relation_accesses=relation_accesses,
        relation_lookup_counts=relation_lookup_counts,
    )

