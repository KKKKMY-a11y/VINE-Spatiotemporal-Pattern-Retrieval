#!/usr/bin/env python
"""Show how full dataset paths are configured without launching a full run."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.io_utils import read_yaml, resolve_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate configured full-data paths.")
    parser.add_argument("--config", default="configs/pipeline_config_template.yaml")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config_path = Path(args.config).resolve()
    config = read_yaml(config_path)
    base_dir = config_path.parent
    print("Full-dataset path template check")
    print("=" * 34)
    print("This script does not launch the large-scale experiment.")
    print()

    datasets = config.get("datasets", {})
    missing = []
    for name, item in datasets.items():
        root_value = item.get("root", "")
        root = resolve_path(root_value, base_dir)
        exists = root.exists()
        print(f"{name:<12} root={root} exists={exists}")
        if not exists:
            missing.append(name)

    if missing:
        print()
        print("Missing dataset paths:", ", ".join(missing))
        print("Edit configs/pipeline_config_template.yaml with local LUMPI, MTID, WILDTRACK, or TUMTraf paths.")
        print("After paths are valid, the modules under src/ can be wired into the full experiment driver.")
    else:
        print()
        print("All configured roots exist. The template is ready for an explicit full-pipeline driver.")


if __name__ == "__main__":
    main()

