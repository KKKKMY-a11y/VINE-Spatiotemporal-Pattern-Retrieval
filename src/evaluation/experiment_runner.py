"""Demo-level experiment runner."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from src.data_schema import Region, record_to_dict
from src.evaluation.metrics import hit_at_k
from src.indexing.index_stats import summarize_index
from src.indexing.rumi_index import RUMIIndex
from src.io_utils import read_json, read_yaml, resolve_path
from src.query.query_executor import QueryExecutor
from src.query.query_pattern import load_query_patterns
from src.view_normalization.normalize_pipeline import normalize_tracks


def load_regions(path: str | Path) -> tuple[List[Region], Dict[str, Any]]:
    payload = read_json(path)
    regions = [
        Region(
            region_id=int(item["region_id"]),
            x_min=float(item["x_min"]),
            y_min=float(item["y_min"]),
            x_max=float(item["x_max"]),
            y_max=float(item["y_max"]),
            label=str(item.get("label", "")),
            reliability=float(item.get("reliability", 1.0)),
        )
        for item in payload.get("regions", [])
    ]
    return regions, dict(payload.get("plane", {}))


def run_demo_experiment(config_path: str | Path) -> Dict[str, Any]:
    config_path = Path(config_path).resolve()
    config = read_yaml(config_path)
    config_dir = config_path.parent
    data_dir = resolve_path(config["sample_data_dir"], config_dir)

    records, normalization_stats = normalize_tracks(config, config_dir=config_dir)
    regions, plane = load_regions(data_dir / config.get("regions", "regions.json"))
    index_cfg = dict(config.get("index", {}))
    if plane.get("diagonal"):
        index_cfg.setdefault("plane_diagonal", float(plane["diagonal"]))
    index = RUMIIndex(distance_bin_count=int(index_cfg.get("distance_bin_count", 8))).build(
        records,
        regions,
        index_cfg,
    )

    query_path = data_dir / config.get("query_patterns", "query_patterns.json")
    patterns = load_query_patterns(str(query_path))
    executor = QueryExecutor(index)
    primary_strategy = str(config.get("query", {}).get("primary_strategy", "CostAware"))
    strategies = list(config.get("query", {}).get("compare_strategies", []))

    query_runs = []
    for pattern in patterns:
        results, stats = executor.execute(pattern, primary_strategy)
        comparison = executor.compare_strategies(pattern, strategies) if strategies else {}
        query_runs.append(
            {
                "query_id": pattern.query_id,
                "description": pattern.description,
                "primary_strategy": primary_strategy,
                "stats": stats,
                "results": results,
                "hit_at_top_k": hit_at_k(results, pattern.expected_record_ids, pattern.top_k),
                "strategy_comparison": comparison,
            }
        )

    return {
        "config_path": str(config_path),
        "normalization_stats": normalization_stats,
        "normalized_records": [record_to_dict(record) for record in records],
        "index_stats": summarize_index(index),
        "queries": query_runs,
    }

