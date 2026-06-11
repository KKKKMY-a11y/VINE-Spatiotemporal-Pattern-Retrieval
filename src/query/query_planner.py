"""Query planner variants used by the VINE sample workflow."""

from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Dict, List

from src.data_schema import QueryPattern, QueryRelation
from src.indexing.rumi_index import RUMIIndex


PLANNER_STRATEGIES = ["FixedFirst", "RandomPlan", "NoOrder", "CostAware", "ApproxOracle"]


@dataclass
class QueryPlan:
    strategy: str
    ordered_relations: List[QueryRelation]
    reference_relation_id: str
    planning_time_ms: float
    relation_costs: Dict[str, int]
    diagnostic_only: bool = False


class QueryPlanner:
    def __init__(self, index: RUMIIndex, seed: int = 7) -> None:
        self.index = index
        self.rng = random.Random(seed)

    def plan(self, pattern: QueryPattern, strategy: str = "CostAware") -> QueryPlan:
        if strategy not in PLANNER_STRATEGIES:
            raise ValueError(f"Unknown planner strategy: {strategy}")
        t0 = time.perf_counter()
        relations = list(pattern.relations)
        relation_costs = {relation.relation_id: self.index.lookup_count(relation) for relation in relations}

        if strategy == "NoOrder":
            best_idx = min(
                range(len(relations)),
                key=lambda idx: (relation_costs[relations[idx].relation_id], idx),
            )
            reference = relations[best_idx]
            support = [relation for idx, relation in enumerate(relations) if idx != best_idx]
            ordered = [reference] + support
        elif strategy == "FixedFirst":
            ordered = relations
        elif strategy == "RandomPlan":
            ordered = relations[:]
            self.rng.shuffle(ordered)
        elif strategy == "CostAware":
            ordered = sorted(relations, key=lambda rel: (relation_costs[rel.relation_id], rel.relation_id))
        elif strategy == "ApproxOracle":
            ordered = sorted(
                relations,
                key=lambda rel: (
                    relation_costs[rel.relation_id],
                    _object_span(rel),
                    rel.relation_id,
                ),
            )
        else:
            ordered = relations

        elapsed = (time.perf_counter() - t0) * 1000.0
        return QueryPlan(
            strategy=strategy,
            ordered_relations=ordered,
            reference_relation_id=ordered[0].relation_id if ordered else "",
            planning_time_ms=elapsed,
            relation_costs=relation_costs,
            diagnostic_only=(strategy == "ApproxOracle"),
        )


def _object_span(relation: QueryRelation) -> int:
    return abs(_vertex_index(relation.src) - _vertex_index(relation.dst))


def _vertex_index(vertex_id: str) -> int:
    digits = "".join(ch for ch in vertex_id if ch.isdigit())
    return int(digits or 0)
