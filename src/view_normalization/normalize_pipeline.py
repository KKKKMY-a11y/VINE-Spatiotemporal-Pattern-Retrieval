"""End-to-end cross-view coordinate normalization pipeline."""

from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

import numpy as np

from src.data_schema import CameraConfig, NormalizedRecord, RawTrackPoint, SourceReference
from src.io_utils import read_json, resolve_path
from src.view_normalization.homography_estimator import estimate_transform, transform_points
from src.view_normalization.residual_refinement import (
    apply_grid_residual,
    apply_residual_offset,
    estimate_mean_residual,
)
from src.view_normalization.skeleton_loader import load_skeleton
from src.view_normalization.tracklet_association import TrackletAssociation, associate_tracklets


def load_camera_config(path: str | Path) -> Dict[str, CameraConfig]:
    payload = read_json(path)
    cameras = {}
    for item in payload.get("cameras", []):
        cameras[str(item["camera_id"])] = CameraConfig(
            camera_id=str(item["camera_id"]),
            width=int(item["width"]),
            height=int(item["height"]),
            is_reference=bool(item.get("is_reference", False)),
            homography_to_reference=item.get("homography_to_reference"),
            metadata={k: v for k, v in item.items() if k not in {"camera_id", "width", "height", "is_reference", "homography_to_reference"}},
        )
    return cameras


def _motion_points(track: Dict[str, Any]) -> Iterable[RawTrackPoint]:
    model = track["motion_model"]
    frame_start = int(model.get("frame_start", 0))
    frame_end = int(model.get("frame_end", 0))
    phase = float(model.get("phase", 0.0))
    wobble_x = float(model.get("wobble_x", 0.0))
    wobble_y = float(model.get("wobble_y", 0.0))
    for frame in range(frame_start, frame_end + 1):
        dt = frame - frame_start
        x = float(model["x0"]) + float(model.get("vx", 0.0)) * dt + wobble_x * math.sin(dt / 5.0 + phase)
        y = float(model["y0"]) + float(model.get("vy", 0.0)) * dt + wobble_y * math.cos(dt / 6.0 + phase)
        yield RawTrackPoint(
            camera_id=str(track["camera_id"]),
            track_id=str(track["track_id"]),
            category=str(track["category"]),
            frame_id=frame,
            x=x,
            y=y,
            confidence=float(track.get("confidence", 1.0)),
        )


def load_raw_track_points(path: str | Path) -> List[RawTrackPoint]:
    payload = read_json(path)
    points: List[RawTrackPoint] = []
    for track in payload.get("tracks", []):
        if "motion_model" in track:
            points.extend(_motion_points(track))
            continue
        for point in track.get("points", []):
            points.append(
                RawTrackPoint(
                    camera_id=str(track["camera_id"]),
                    track_id=str(track["track_id"]),
                    category=str(track["category"]),
                    frame_id=int(point["frame_id"]),
                    x=float(point["x"]),
                    y=float(point["y"]),
                    confidence=float(point.get("confidence", track.get("confidence", 1.0))),
                    attributes=dict(point.get("attributes", {})),
                )
            )
    return points


def _group_tracks(points: Iterable[RawTrackPoint]) -> List[Dict[str, Any]]:
    grouped: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for point in points:
        key = (point.camera_id, point.track_id)
        grouped.setdefault(
            key,
            {
                "camera_id": point.camera_id,
                "track_id": point.track_id,
                "category": point.category,
                "raw_points": [],
            },
        )
        grouped[key]["raw_points"].append((point.frame_id, point.x, point.y))
    tracks = []
    for track in grouped.values():
        track["raw_points"].sort(key=lambda item: item[0])
        tracks.append(track)
    return tracks


def _matrix_from_config(camera: CameraConfig) -> np.ndarray | None:
    if camera.homography_to_reference is None:
        return None
    return np.asarray(camera.homography_to_reference, dtype=float)


def estimate_camera_transforms(
    camera_config_path: str | Path,
    skeleton_path: str | Path,
    method: str = "ransac",
) -> Tuple[str, Dict[str, np.ndarray]]:
    cameras = load_camera_config(camera_config_path)
    skeleton = load_skeleton(str(skeleton_path))
    reference_camera_id = next((cam.camera_id for cam in cameras.values() if cam.is_reference), skeleton.reference_camera_id)
    reference_anchors = skeleton.anchor_map(reference_camera_id)

    transforms: Dict[str, np.ndarray] = {}
    for camera_id, camera in cameras.items():
        if camera_id == reference_camera_id:
            transforms[camera_id] = np.eye(3)
            continue
        configured = _matrix_from_config(camera)
        if configured is not None:
            transforms[camera_id] = configured
            continue
        transforms[camera_id] = estimate_transform(skeleton.anchor_map(camera_id), reference_anchors, method=method)
    return reference_camera_id, transforms


def _transform_track(track: Dict[str, Any], matrix: np.ndarray) -> Dict[str, Any]:
    raw_points = track["raw_points"]
    xy = [(x, y) for _, x, y in raw_points]
    mapped_xy = transform_points(xy, matrix)
    trajectory = [
        (int(frame), float(mapped[0]), float(mapped[1]))
        for (frame, _, _), mapped in zip(raw_points, mapped_xy)
    ]
    copied = dict(track)
    copied["trajectory"] = trajectory
    return copied


def _merge_pair(
    record_id: int,
    ref_track: Dict[str, Any],
    src_track: Dict[str, Any],
    association: TrackletAssociation,
) -> NormalizedRecord:
    ref_by_frame = {int(frame): (float(x), float(y)) for frame, x, y in ref_track["trajectory"]}
    src_by_frame = {int(frame): (float(x), float(y)) for frame, x, y in src_track["trajectory"]}
    frames = sorted(set(ref_by_frame) | set(src_by_frame))
    merged = []
    for frame in frames:
        if frame in ref_by_frame:
            x, y = ref_by_frame[frame]
        else:
            x, y = src_by_frame[frame]
        merged.append((frame, x, y))
    return NormalizedRecord(
        record_id=record_id,
        category=str(ref_track["category"]),
        trajectory=merged,
        source_refs=[
            SourceReference(
                camera_id=str(ref_track["camera_id"]),
                original_track_id=str(ref_track["track_id"]),
                frame_start=min(ref_by_frame),
                frame_end=max(ref_by_frame),
                role="reference",
            ),
            SourceReference(
                camera_id=str(src_track["camera_id"]),
                original_track_id=str(src_track["track_id"]),
                frame_start=min(src_by_frame),
                frame_end=max(src_by_frame),
                role="source_mapped",
            ),
        ],
        camera_ids=[str(ref_track["camera_id"]), str(src_track["camera_id"])],
        original_track_ids=[str(ref_track["track_id"]), str(src_track["track_id"])],
        metadata={
            "association_mean_distance": association.mean_distance,
            "association_direction_cosine": association.direction_cosine,
        },
    )


def _single_record(record_id: int, track: Dict[str, Any], role: str) -> NormalizedRecord:
    trajectory = [(int(frame), float(x), float(y)) for frame, x, y in track["trajectory"]]
    return NormalizedRecord(
        record_id=record_id,
        category=str(track["category"]),
        trajectory=trajectory,
        source_refs=[
            SourceReference(
                camera_id=str(track["camera_id"]),
                original_track_id=str(track["track_id"]),
                frame_start=min(frame for frame, _, _ in trajectory),
                frame_end=max(frame for frame, _, _ in trajectory),
                role=role,
            )
        ],
        camera_ids=[str(track["camera_id"])],
        original_track_ids=[str(track["track_id"])],
    )


def normalize_tracks(config: Dict[str, Any], config_dir: str | Path | None = None) -> Tuple[List[NormalizedRecord], Dict[str, Any]]:
    data_dir = resolve_path(config["sample_data_dir"], config_dir)
    normalization_cfg = config.get("normalization", {})
    camera_config_path = data_dir / config.get("camera_config", "camera_config.json")
    skeleton_path = data_dir / config.get("mode_skeleton", "mode_skeleton.json")
    raw_tracks_path = data_dir / config.get("raw_tracks", "raw_tracks.json")

    reference_camera_id, transforms = estimate_camera_transforms(
        camera_config_path,
        skeleton_path,
        method=str(normalization_cfg.get("homography_method", "ransac")),
    )
    raw_points = load_raw_track_points(raw_tracks_path)
    raw_tracks = _group_tracks(raw_points)
    transformed = [_transform_track(track, transforms[str(track["camera_id"])]) for track in raw_tracks]

    residual_field = normalization_cfg.get("residual_field", {})
    for track in transformed:
        track["trajectory"] = apply_grid_residual(track["trajectory"], residual_field)

    reference_tracks = [track for track in transformed if str(track["camera_id"]) == reference_camera_id]
    source_tracks = [track for track in transformed if str(track["camera_id"]) != reference_camera_id]
    associations = associate_tracklets(
        source_tracks,
        reference_tracks,
        max_mean_distance=float(normalization_cfg.get("association_max_mean_distance", 24.0)),
        min_overlap_frames=int(normalization_cfg.get("association_min_overlap_frames", 8)),
        min_direction_cosine=float(normalization_cfg.get("association_min_direction_cosine", 0.70)),
    )

    ref_by_id = {str(track["track_id"]): track for track in reference_tracks}
    src_by_id = {str(track["track_id"]): track for track in source_tracks}

    for assoc in associations:
        src = src_by_id[assoc.source_track_id]
        ref = ref_by_id[assoc.reference_track_id]
        offset = estimate_mean_residual(src["trajectory"], ref["trajectory"])
        src["trajectory"] = apply_residual_offset(src["trajectory"], offset)

    records: List[NormalizedRecord] = []
    used_ref = set()
    used_src = set()
    next_id = 1
    for assoc in associations:
        ref_track = ref_by_id[assoc.reference_track_id]
        src_track = src_by_id[assoc.source_track_id]
        records.append(_merge_pair(next_id, ref_track, src_track, assoc))
        used_ref.add(assoc.reference_track_id)
        used_src.add(assoc.source_track_id)
        next_id += 1

    for track in reference_tracks:
        if str(track["track_id"]) not in used_ref:
            records.append(_single_record(next_id, track, "reference"))
            next_id += 1
    for track in source_tracks:
        if str(track["track_id"]) not in used_src:
            records.append(_single_record(next_id, track, "source_mapped"))
            next_id += 1

    stats = {
        "raw_point_count": len(raw_points),
        "raw_track_count": len(raw_tracks),
        "normalized_record_count": len(records),
        "normalized_trajectory_count": len(records),
        "normalized_point_record_count": sum(len(record.trajectory) for record in records),
        "association_count": len(associations),
        "reference_camera_id": reference_camera_id,
        "camera_count": len(transforms),
    }
    return records, stats
