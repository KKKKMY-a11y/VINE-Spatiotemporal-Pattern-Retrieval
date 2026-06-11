# Artifact Manifest

## Included Code

- `run_demo.py`: compact runnable demo.
- `run_pipeline_with_paths.py`: local dataset path checker.
- `src/data_schema.py`: shared dataclasses for cameras, tracks, records, relation units, query patterns, query results, and statistics.
- `src/io_utils.py`: JSON/YAML loading, path resolution, and lightweight logging helpers.
- `src/view_normalization/`: view-normalized record construction modules.
- `src/indexing/`: relation-unit generation, RUMI index, and index statistics.
- `src/query/`: query-pattern loading, planner variants, candidate generation, spatial/temporal verification, and execution.
- `src/evaluation/`: metric helpers and demo runner.

## Included Configuration and Sample Data

- `configs/demo_config.yaml`: sample-demo configuration.
- `configs/pipeline_config_template.yaml`: local full-data path template.
- `sample_data/camera_config.json`: two-camera sample setup.
- `sample_data/mode_skeleton.json`: semantic-anchor sample.
- `sample_data/raw_tracks.json`: compact sample tracks.
- `sample_data/regions.json`: spatial-region grid.
- `sample_data/query_patterns.json`: sample query patterns.

## Included Documentation

- `README.md`
- `docs/METHOD_MAPPING.md`
- `docs/INPUT_OUTPUT_SPEC.md`
- `docs/REPRODUCIBILITY_SCOPE.md`
- `docs/ARTIFACT_MANIFEST.md`
- `docs/CODE_REVIEW_NOTES.md`

## Not Included

- Full benchmark datasets.
- Raw video/image sequences.
- Large processed annotation archives.
- Paper figures, manuscript files, notebooks, virtual environments, and generated `output/` directories.
