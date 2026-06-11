# VINE: Cost-Aware View-Normalized Spatiotemporal Pattern Query Processing

This repository provides an initial review-oriented code release for the paper **"VINE: Cost-Aware View-Normalized Spatiotemporal Pattern Query Processing over Multi-Camera Video Databases"**.

The code focuses on the core workflow described in the paper:

1. transforming camera-specific object observations into view-normalized records;
2. constructing directed object-pair relation units;
3. building a Relation Unit Multilevel Index (RUMI);
4. planning and executing spatiotemporal pattern queries with relation selectivity statistics;
5. returning ranked temporal windows with lightweight source references.

The repository includes a compact runnable demo with synthetic sample data. Full benchmark datasets and large-scale processed annotations are not included because of dataset size, redistribution constraints, and review-stage artifact size control. The current release is intended to help reviewers inspect the implementation structure and run the end-to-end pipeline on a small example. A more complete release, including additional experiment drivers and processed metadata where redistribution is permitted, will be prepared after paper publication.

## Repository Structure

```text
VINE_Review_Release/
  README.md
  requirements.txt
  run_demo.py
  run_pipeline_with_paths.py
  configs/
    demo_config.yaml
    pipeline_config_template.yaml
  sample_data/
    camera_config.json
    mode_skeleton.json
    raw_tracks.json
    regions.json
    query_patterns.json
  src/
    data_schema.py
    io_utils.py
    view_normalization/
    indexing/
    query/
    evaluation/
  docs/
    METHOD_MAPPING.md
    INPUT_OUTPUT_SPEC.md
    REPRODUCIBILITY_SCOPE.md
    ARTIFACT_MANIFEST.md
```

## Installation

Python 3.9 or later is recommended.

```bash
pip install -r requirements.txt
```

The demo uses only lightweight Python dependencies listed in `requirements.txt`.

## Quick Start

Run the compact end-to-end demo:

```bash
python run_demo.py --config configs/demo_config.yaml
```

The demo performs the following steps:

1. loads two-camera sample tracks and semantic anchor configuration;
2. estimates a reference-plane mapping for each camera;
3. generates view-normalized object records;
4. builds a RUMI index over directed relation units;
5. executes two example spatiotemporal pattern queries;
6. prints candidate accesses, verified windows, query latency, and Top-K results.

Expected console output includes summary fields such as:

```text
normalized trajectory count
normalized point record count
relation unit count
index key count
posting count
candidate accesses
verified windows
query latency ms
Top-K result examples
```

Exact wall-clock latency may vary across machines.

## Method-to-Code Mapping

| Paper component | Code location |
|---|---|
| View-normalized representation | `src/view_normalization/` |
| Normalized object records and relation/query schemas | `src/data_schema.py` |
| Relation-unit generation and RUMI index | `src/indexing/` |
| Candidate generation and spatial/temporal verification | `src/query/candidate_generation.py`, `src/query/verifier.py`, `src/query/query_executor.py` |
| Cost-aware query planning | `src/query/query_planner.py` |
| Demo metrics and execution wrapper | `src/evaluation/` |

See `docs/METHOD_MAPPING.md` for additional details.

## Inputs and Outputs

The sample demo reads only files under `sample_data/`:

- `camera_config.json`: camera metadata and reference-plane mapping information;
- `mode_skeleton.json`: semantic anchors and skeleton correspondence information;
- `raw_tracks.json`: compact camera-specific object trajectories;
- `regions.json`: spatial cells/regions for RUMI keys;
- `query_patterns.json`: example 2-object and 3-object query patterns.

The demo prints results to the console and does not write large output artifacts by default. See `docs/INPUT_OUTPUT_SPEC.md` for the data-field definitions.

## Full-Data Experiments

This repository does not include full datasets, raw videos, large annotation files, or final paper result tables. To connect local datasets, edit:

```text
configs/pipeline_config_template.yaml
```

Then use:

```bash
python run_pipeline_with_paths.py --config configs/pipeline_config_template.yaml
```

This script only validates configured local paths. It intentionally does not launch a large-scale experiment.

## Notes on Reproducibility Scope

The included demo is designed to verify the algorithmic data flow and module interfaces. It is not intended to reproduce the full numerical results in the paper because the full experiments use complete multi-camera datasets, larger query workloads, and dataset-specific preprocessing. See `docs/REPRODUCIBILITY_SCOPE.md` for details.

## Citation

Citation metadata will be added after publication. Before then, please refer to the manuscript title above when discussing this repository.
