"""Load structured scene skeletons and semantic anchors."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

from src.io_utils import read_json


@dataclass
class Skeleton:
    reference_camera_id: str
    cameras: Dict[str, Dict[str, Any]]
    semantic_anchors: Dict[str, Tuple[float, float]] = field(default_factory=dict)
    skeleton_points: Dict[str, List[Tuple[float, float]]] = field(default_factory=dict)
    regions: List[Dict[str, Any]] = field(default_factory=list)

    def anchor_map(self, camera_id: str) -> Dict[str, Tuple[float, float]]:
        camera = self.cameras.get(camera_id, {})
        anchors = camera.get("anchors", {})
        return {
            str(name): (float(value[0]), float(value[1]))
            for name, value in anchors.items()
        }


def load_skeleton(path: str) -> Skeleton:
    payload = read_json(path)
    cameras = {str(item["camera_id"]): item for item in payload.get("cameras", [])}
    semantic = {
        str(name): (float(value[0]), float(value[1]))
        for name, value in payload.get("semantic_anchors", {}).items()
    }
    skeleton_points = {
        str(name): [(float(x), float(y)) for x, y in points]
        for name, points in payload.get("skeleton_points", {}).items()
    }
    return Skeleton(
        reference_camera_id=str(payload["reference_camera_id"]),
        cameras=cameras,
        semantic_anchors=semantic,
        skeleton_points=skeleton_points,
        regions=list(payload.get("regions", [])),
    )

