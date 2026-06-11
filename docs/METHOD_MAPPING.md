# Method Mapping

This document maps the main components of VINE to the released code modules.

## 1. View-Normalized Representation

Code:

- `src/view_normalization/skeleton_loader.py`
- `src/view_normalization/homography_estimator.py`
- `src/view_normalization/tracklet_association.py`
- `src/view_normalization/residual_refinement.py`
- `src/view_normalization/normalize_pipeline.py`

Role:

- loads camera and semantic-anchor configuration;
- estimates camera-to-reference-plane mappings;
- optionally applies lightweight residual corrections;
- converts camera-specific track observations into normalized object records;
- keeps source references for result recovery.

## 2. Normalized Object Records

Code:

- `src/data_schema.py`
- `src/view_normalization/normalize_pipeline.py`

Role:

- defines `NormalizedRecord`, `SourceReference`, and related dataclasses;
- stores category, trajectory, source camera IDs, original track IDs, and optional metadata;
- provides the object-record representation consumed by relation-unit indexing.

## 3. RUMI Relation-Unit Index

Code:

- `src/indexing/relation_unit.py`
- `src/indexing/rumi_index.py`
- `src/indexing/index_stats.py`

Role:

- materializes directed object-pair relation units;
- organizes relation units using category pair, spatial region, and distance bucket keys;
- maintains posting statistics for planning;
- estimates compact storage size for the demo.

## 4. Query Planning

Code:

- `src/query/query_planner.py`

Planner variants implemented in the release:

- `FixedFirst`: keeps the first query relation as the reference relation;
- `RandomPlan`: randomizes relation order with a fixed seed for repeatable demo behavior;
- `NoOrder`: selects the lowest estimated-cost relation as the reference relation and keeps remaining support relations in query order;
- `CostAware`: selects the reference relation and orders support relations using RUMI statistics;
- `ApproxOracle`: diagnostic strategy used for comparison in the sample workflow.

## 5. Candidate Generation and Verification

Code:

- `src/query/candidate_generation.py`
- `src/query/verifier.py`
- `src/query/query_executor.py`

Role:

- retrieves reference-relation candidates from RUMI;
- joins/verifies support relations;
- checks spatial predicates and temporal windows;
- ranks candidate windows and returns Top-K results.

## 6. Demo and Metrics

Code:

- `src/evaluation/metrics.py`
- `src/evaluation/experiment_runner.py`
- `run_demo.py`

Role:

- runs the compact end-to-end example;
- reports relation-unit counts, index statistics, candidate accesses, verified windows, query latency, and example ranked results.
