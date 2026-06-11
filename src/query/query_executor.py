"""Planner, candidate generation, verification, and Top-K query execution."""

from __future__ import annotations

import time
from typing import Dict, List, Tuple

from src.data_schema import QueryPattern, QueryResult, QueryStats
from src.indexing.rumi_index import RUMIIndex
from src.query.candidate_generation import generate_candidates
from src.query.query_planner import PLANNER_STRATEGIES, QueryPlanner
from src.query.verifier import verify_temporal_windows


class QueryExecutor:
    def __init__(self, index: RUMIIndex) -> None:
        self.index = index
        self.planner = QueryPlanner(index)

    def execute(self, pattern: QueryPattern, strategy: str = "CostAware") -> Tuple[List[QueryResult], QueryStats]:
        t0 = time.perf_counter()
        plan = self.planner.plan(pattern, strategy)
        candidate_output = generate_candidates(self.index, plan)
        stats = QueryStats(
            strategy=strategy,
            planning_time_ms=plan.planning_time_ms,
            candidate_accesses=candidate_output.relation_accesses,
            candidate_frame_mappings=len(candidate_output.candidates),
            reference_relation_id=plan.reference_relation_id,
            support_relation_order=[relation.relation_id for relation in plan.ordered_relations[1:]],
        )
        results = verify_temporal_windows(self.index, pattern, candidate_output.candidates, stats)
        stats.query_latency_ms = (time.perf_counter() - t0) * 1000.0
        for result in results:
            result.stats = stats
        return results, stats

    def compare_strategies(
        self,
        pattern: QueryPattern,
        strategies: List[str] | None = None,
    ) -> Dict[str, QueryStats]:
        selected = strategies or PLANNER_STRATEGIES
        comparison: Dict[str, QueryStats] = {}
        for strategy in selected:
            _, stats = self.execute(pattern, strategy)
            comparison[strategy] = stats
        return comparison

