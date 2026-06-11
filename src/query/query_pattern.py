"""Query pattern loading and construction."""

from __future__ import annotations

from typing import Any, Dict, List

from src.data_schema import QueryObject, QueryPattern, QueryRelation
from src.io_utils import read_json


def pattern_from_dict(payload: Dict[str, Any]) -> QueryPattern:
    objects = [
        QueryObject(
            object_id=str(item["id"]),
            category=str(item["category"]),
            region_id=item.get("region_id"),
        )
        for item in payload.get("objects", [])
    ]
    category_by_id = {obj.object_id: obj.category for obj in objects}
    relations: List[QueryRelation] = []
    for idx, item in enumerate(payload.get("relations", []), 1):
        src = str(item["src"])
        dst = str(item["dst"])
        category_pair = item.get("category_pair")
        if category_pair is None:
            category_pair = f"{category_by_id[src]}->{category_by_id[dst]}"
        relations.append(
            QueryRelation(
                relation_id=str(item.get("id", f"r{idx}")),
                src=src,
                dst=dst,
                category_pair=str(category_pair),
                region_id=item.get("region_id"),
                distance_min=item.get("distance_min"),
                distance_max=item.get("distance_max"),
                distance_bucket=item.get("distance_bucket"),
                angle_min_deg=item.get("angle_min_deg"),
                angle_max_deg=item.get("angle_max_deg"),
                time_window=item.get("time_window"),
            )
        )
    return QueryPattern(
        query_id=str(payload["query_id"]),
        objects=objects,
        relations=relations,
        time_window=int(payload.get("time_window", 5)),
        top_k=int(payload.get("top_k", 5)),
        expected_record_ids=[int(value) for value in payload.get("expected_record_ids", [])],
        description=str(payload.get("description", "")),
    )


def load_query_patterns(path: str) -> List[QueryPattern]:
    payload = read_json(path)
    return [pattern_from_dict(item) for item in payload.get("queries", [])]

