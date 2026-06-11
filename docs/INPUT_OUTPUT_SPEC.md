# Input Output Spec

## camera_config.json

```json
{
  "reference_camera_id": "cam_ref",
  "cameras": [
    {
      "camera_id": "cam_ref",
      "width": 800,
      "height": 500,
      "is_reference": true,
      "homography_to_reference": [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    }
  ]
}
```

## mode_skeleton.json

Contains a reference camera ID, semantic anchors, skeleton points, and per-camera anchor maps. The demo uses static structured anchors. A full experiment can replace this with detector or semantic-extractor output.

## raw_tracks.json

The loader accepts explicit `points` or compact `motion_model` tracks. The demo uses compact tracks:

```json
{
  "tracks": [
    {
      "track_id": "ref_car_01",
      "camera_id": "cam_ref",
      "category": "car",
      "motion_model": {
        "frame_start": 0,
        "frame_end": 44,
        "x0": 120,
        "y0": 170,
        "vx": 2.4,
        "vy": 0.8
      }
    }
  ]
}
```

Expanded raw points match `RawTrackPoint` fields: camera ID, track ID, category, frame ID, x, y, confidence, and attributes.

## normalized_records

Generated in memory as `NormalizedRecord`:

```json
{
  "record_id": 1,
  "category": "car",
  "trajectory": [{"frame_id": 0, "x": 120.0, "y": 170.0}],
  "source_refs": [],
  "camera_ids": ["cam_ref", "cam_oblique"],
  "original_track_ids": ["ref_car_01", "src_car_01"]
}
```

## regions.json

```json
{
  "plane": {"width": 800, "height": 500, "diagonal": 943.398},
  "regions": [
    {"region_id": 0, "x_min": 0, "y_min": 0, "x_max": 200, "y_max": 166.67}
  ]
}
```

## query_patterns.json

```json
{
  "queries": [
    {
      "query_id": "q_two_object_following",
      "time_window": 8,
      "top_k": 3,
      "objects": [{"id": "v0", "category": "car"}],
      "relations": [
        {
          "id": "r0",
          "src": "v0",
          "dst": "v1",
          "distance_min": 70,
          "distance_max": 125,
          "angle_min_deg": -20,
          "angle_max_deg": 20
        }
      ]
    }
  ]
}
```

## query result

Each result contains query ID, rank, score, frame window, matched record IDs by query vertex, matched categories, source references, and query statistics.

