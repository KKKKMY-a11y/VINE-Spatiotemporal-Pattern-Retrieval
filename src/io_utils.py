"""Path-safe JSON/YAML helpers used by the VINE demo and path checker."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import yaml  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - exercised only without PyYAML
    yaml = None


def resolve_path(path: str | Path, base_dir: Optional[str | Path] = None) -> Path:
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    root = Path(base_dir) if base_dir is not None else Path.cwd()
    return (root / candidate).resolve()


def read_json(path: str | Path, base_dir: Optional[str | Path] = None) -> Any:
    resolved = resolve_path(path, base_dir)
    with resolved.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: str | Path, payload: Any, base_dir: Optional[str | Path] = None) -> Path:
    resolved = resolve_path(path, base_dir)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    tmp = resolved.with_suffix(resolved.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    tmp.replace(resolved)
    return resolved


def read_yaml(path: str | Path, base_dir: Optional[str | Path] = None) -> Dict[str, Any]:
    resolved = resolve_path(path, base_dir)
    with resolved.open("r", encoding="utf-8") as f:
        text = f.read()
    if yaml is not None:
        payload = yaml.safe_load(text) or {}
    else:
        payload = _simple_yaml_load(text)
    if not isinstance(payload, dict):
        raise TypeError(f"YAML config must be a mapping: {resolved}")
    return payload


def project_path(*parts: str | Path) -> Path:
    return Path(__file__).resolve().parents[1].joinpath(*parts)


def ensure_dir(path: str | Path, base_dir: Optional[str | Path] = None) -> Path:
    resolved = resolve_path(path, base_dir)
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def log(message: str) -> None:
    print(f"[VINE] {message}")


def _parse_scalar(value: str) -> Any:
    value = value.strip()
    if value == "":
        return ""
    lowered = value.lower()
    if value == "[]":
        return []
    if value == "{}":
        return {}
    if lowered in {"true", "false"}:
        return lowered == "true"
    if lowered in {"null", "none"}:
        return None
    try:
        if "." in value:
            return float(value)
        return int(value)
    except ValueError:
        return value.strip("'\"")


def _simple_yaml_load(text: str) -> Dict[str, Any]:
    """Small fallback parser for the simple review-package YAML files."""

    prepared = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        line = raw.split(" #", 1)[0].rstrip()
        prepared.append((len(line) - len(line.lstrip(" ")), line.lstrip(" ")))

    def parse_block(index: int, indent: int) -> tuple[Any, int]:
        if index >= len(prepared):
            return {}, index
        if prepared[index][1].startswith("- "):
            values = []
            while index < len(prepared):
                cur_indent, content = prepared[index]
                if cur_indent != indent or not content.startswith("- "):
                    break
                values.append(_parse_scalar(content[2:]))
                index += 1
            return values, index

        result: Dict[str, Any] = {}
        while index < len(prepared):
            cur_indent, content = prepared[index]
            if cur_indent < indent:
                break
            if cur_indent > indent:
                break
            if ":" not in content:
                raise ValueError(f"Unsupported YAML line: {content}")
            key, raw_value = content.split(":", 1)
            key = key.strip()
            raw_value = raw_value.strip()
            index += 1
            if raw_value:
                result[key] = _parse_scalar(raw_value)
                continue
            if index < len(prepared) and prepared[index][0] > cur_indent:
                child, index = parse_block(index, prepared[index][0])
                result[key] = child
            else:
                result[key] = {}
        return result, index

    parsed, _ = parse_block(0, 0)
    return parsed if isinstance(parsed, dict) else {}
