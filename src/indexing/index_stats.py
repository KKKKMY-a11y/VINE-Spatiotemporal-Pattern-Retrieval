"""Index statistics for review and demo output."""

from __future__ import annotations

from typing import Any, Dict

from src.indexing.rumi_index import RUMIIndex


def estimate_compact_storage_bytes(index: RUMIIndex) -> int:
    stats = index.stats()
    # Compact-path estimate: fixed-width relation reference plus per-key header.
    return int(stats["relation_unit_count"]) * 56 + int(stats["key_count"]) * 64


def summarize_index(index: RUMIIndex) -> Dict[str, Any]:
    stats = index.stats()
    stats["estimated_storage_bytes"] = estimate_compact_storage_bytes(index)
    stats["storage_estimate_note"] = (
        "Estimated compact index path, not Python pickle or JSON file size."
    )
    return stats

