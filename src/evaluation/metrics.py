"""Basic evaluation metrics for demo and review runs."""

from __future__ import annotations

from typing import Iterable, List

from src.data_schema import QueryResult, QueryStats


def latency_ms(stats: QueryStats, mode: str = "wall_clock") -> float:
    if mode == "cost_model":
        return float(stats.candidate_accesses) * 0.002 + float(stats.verified_windows) * 0.01
    return float(stats.query_latency_ms)


def candidate_accesses(stats: QueryStats) -> int:
    return int(stats.candidate_accesses)


def verified_windows(stats: QueryStats) -> int:
    return int(stats.verified_windows)


def hit_at_k(results: List[QueryResult], expected_record_ids: Iterable[int], k: int = 5) -> int:
    expected = set(int(value) for value in expected_record_ids)
    if not expected:
        return 0
    for result in results[:k]:
        if expected.issubset(set(int(value) for value in result.matched_records.values())):
            return 1
    return 0

