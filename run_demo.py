#!/usr/bin/env python
"""Run the small review-package demo."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.evaluation.metrics import latency_ms
from src.evaluation.experiment_runner import run_demo_experiment


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the VINE sample demo.")
    parser.add_argument("--config", default="configs/demo_config.yaml")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    report = run_demo_experiment(Path(args.config))
    index_stats = report["index_stats"]
    norm_stats = report["normalization_stats"]

    print("VINE sample demo")
    print("=" * 16)
    print(f"normalized trajectory count: {norm_stats['normalized_trajectory_count']}")
    print(f"normalized point record count: {norm_stats['normalized_point_record_count']}")
    print(f"relation unit count: {index_stats['relation_unit_count']}")
    print(f"index key count: {index_stats['key_count']}")
    print(f"posting count: {index_stats['posting_count']}")
    print(f"estimated compact storage bytes: {index_stats['estimated_storage_bytes']}")
    print()

    for query_run in report["queries"]:
        stats = query_run["stats"]
        print(f"query: {query_run['query_id']} ({query_run['primary_strategy']})")
        print(f"candidate accesses: {stats.candidate_accesses}")
        print(f"verified windows: {stats.verified_windows}")
        print(f"query latency ms: {stats.query_latency_ms:.3f}")
        print(f"reference relation: {stats.reference_relation_id}")
        print("Top-K result examples:")
        if not query_run["results"]:
            print("  no result")
        for result in query_run["results"]:
            print(
                f"  rank={result.rank} score={result.score:.2f} "
                f"frames=[{result.frame_start},{result.frame_end}] "
                f"matches={result.matched_records}"
            )
        print("planner strategy interface check on toy data:")
        print(
            "Note: this toy demo checks planner interfaces only; it is not "
            "the planner-stress experiment used in the paper."
        )
        for strategy, cmp_stats in query_run["strategy_comparison"].items():
            print(
                f"  {strategy:<12} accesses={cmp_stats.candidate_accesses:<5} "
                f"verified={cmp_stats.verified_windows:<4} "
                f"wall_clock_latency_ms={cmp_stats.query_latency_ms:.3f} "
                f"cost_model_latency_ms={latency_ms(cmp_stats, mode='cost_model'):.3f}"
            )
        print()


if __name__ == "__main__":
    main()
