# Reproducibility Scope

## Purpose of This Release

This repository is an initial review release for inspecting the implementation structure of VINE and running a compact end-to-end example. It contains the core modules for view-normalized record generation, RUMI construction, query planning, candidate generation, verification, and metric reporting.

## What the Demo Covers

The demo uses a small two-camera sample dataset with compact object tracks and hand-sized query patterns. It verifies the following workflow:

1. load camera-specific tracks and semantic anchors;
2. generate normalized object records;
3. build RUMI relation-unit index;
4. plan and execute spatiotemporal pattern queries;
5. return ranked temporal windows and query statistics.

## What the Demo Does Not Claim

The demo is not a full benchmark run. It does not include complete LUMPI, TUMTraf, WILDTRACK, MTID, or synthetic benchmark data. It does not reproduce the final paper figures or tables. Its purpose is to make the implementation path transparent and runnable in a lightweight setting.

## Full Experiments

Full benchmark reproduction requires local dataset copies, processed annotations, dataset-specific preprocessing, and larger query workloads. The file `configs/pipeline_config_template.yaml` documents the expected path wiring for full-data experiments, while `run_pipeline_with_paths.py` checks whether configured local paths exist.

Additional experiment drivers and processed metadata that can be redistributed will be prepared after paper publication.

## Timing Notes

The demo reports wall-clock latency for the small sample workload. These timings are intended for sanity checking only and can vary with hardware, Python environment, and system load. Full paper-scale query latency and storage measurements should be obtained from the corresponding full-data experiment configuration.
