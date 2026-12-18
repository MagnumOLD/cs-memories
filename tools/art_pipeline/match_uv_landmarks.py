"""Map normalized texture landmarks onto the BSP faces that sample those UV regions."""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any


class LandmarkMatchError(ValueError):
    pass


def _polygon_area(points: list[tuple[float, float]]) -> float:
    if len(points) < 3:
        return 0.0
    return abs(sum(
        points[index][0] * points[(index + 1) % len(points)][1]
        - points[(index + 1) % len(points)][0] * points[index][1]
        for index in range(len(points))
    )) * 0.5


def _clip_edge(points: list[tuple[float, float]], axis: int,
               bound: float, keep_greater: bool) -> list[tuple[float, float]]:
    if not points:
        return []
    output: list[tuple[float, float]] = []
    previous = points[-1]
    previous_inside = previous[axis] >= bound if keep_greater else previous[axis] <= bound
    for current in points:
        current_inside = current[axis] >= bound if keep_greater else current[axis] <= bound
        if current_inside != previous_inside:
            denominator = current[axis] - previous[axis]
            if denominator != 0:
                ratio = (bound - previous[axis]) / denominator
                intersection = (
                    previous[0] + ratio * (current[0] - previous[0]),
                    previous[1] + ratio * (current[1] - previous[1]),
                )
                output.append(intersection)
        if current_inside:
            output.append(current)
        previous, previous_inside = current, current_inside
    return output


def _clip_polygon(points: list[tuple[float, float]],
                  rect: tuple[float, float, float, float]) -> list[tuple[float, float]]:
    u0, v0, u1, v1 = rect
    clipped = _clip_edge(points, 0, u0, True)
    clipped = _clip_edge(clipped, 0, u1, False)
    clipped = _clip_edge(clipped, 1, v0, True)
    clipped = _clip_edge(clipped, 1, v1, False)
    return clipped


def _face_world_bounds(face: dict[str, Any]) -> dict[str, list[float]] | None:
    positions = [vertex.get("position") for vertex in face.get("vertices", [])]
    if not positions or any(not isinstance(p, list) or len(p) != 3 for p in positions):
        return None
    if any(not all(isinstance(v, (int, float)) and math.isfinite(v) for v in p) for p in positions):
        return None
    return {
        "min": [min(float(p[i]) for p in positions) for i in range(3)],
        "max": [max(float(p[i]) for p in positions) for i in range(3)],
    }


def match_uv_landmarks(bsp_report: dict[str, Any],
                       landmark_manifests: list[dict[str, Any]],
                       *, max_tile_intersections: int = 4096) -> dict[str, Any]:
    faces_by_texture: dict[str, list[dict[str, Any]]] = defaultdict(list)
    slots_by_texture: dict[str, dict[str, Any]] = {}
    for slot in bsp_report.get("textures", []):
        name = slot.get("name")
        if isinstance(name, str) and name:
            slots_by_texture[name.casefold()] = slot
    for face in bsp_report.get("face_texture_mappings", []):
        name = face.get("texture_name")
        if isinstance(name, str) and name:
            faces_by_texture[name.casefold()].append(face)

    results = []
    for manifest in landmark_manifests:
        texture_name = manifest.get("texture_name")
        dimensions = manifest.get("source_dimensions")
        if not isinstance(texture_name, str) or not texture_name:
            raise LandmarkMatchError("Landmark manifest texture_name must be a non-empty string")
        if (not isinstance(dimensions, list) or len(dimensions) != 2 or
            any(isinstance(v, bool) or not isinstance(v, int) or v <= 0 for v in dimensions)):
            raise LandmarkMatchError(f"{texture_name}: source_dimensions must be two positive integers")
        width, height = dimensions
        normalized_name = texture_name.casefold()
        faces = faces_by_texture.get(normalized_name, [])
        slot = slots_by_texture.get(normalized_name)
        if slot is None and faces:
            slot = {"index": None, "face_reference_count": len(faces)}
        slot_face_count = int(slot.get("face_reference_count", len(faces)) or 0) if slot else 0
        for landmark in manifest.get("landmarks", []):
            bbox = landmark.get("source_uv_bbox")
            if (not isinstance(bbox, list) or len(bbox) != 4 or
                not all(isinstance(v, (int, float)) and math.isfinite(v) for v in bbox) or
                not (0 <= bbox[0] < bbox[2] <= 1 and 0 <= bbox[1] < bbox[3] <= 1)):
                raise LandmarkMatchError(f"{texture_name}/{landmark.get('id')}: invalid source_uv_bbox")
            u0, v0, u1, v1 = map(float, bbox)
            matches = []
            skipped_faces = 0
            for face in faces:
                vertices = face.get("vertices", [])
                uv_points = []
                for vertex in vertices:
                    s, t = vertex.get("texture_s"), vertex.get("texture_t")
                    if (isinstance(s, bool) or isinstance(t, bool) or
                        not isinstance(s, (int, float)) or not isinstance(t, (int, float)) or
                        not math.isfinite(s) or not math.isfinite(t)):
                        uv_points = []
                        break
                    uv_points.append((float(s) / width, float(t) / height))
                if len(uv_points) < 3:
                    skipped_faces += 1
                    continue
                face_uv_area = _polygon_area(uv_points)
                if face_uv_area <= 1e-12:
                    skipped_faces += 1
                    continue
                min_u, max_u = min(p[0] for p in uv_points), max(p[0] for p in uv_points)
                min_v, max_v = min(p[1] for p in uv_points), max(p[1] for p in uv_points)
                tile_u_min, tile_u_max = math.floor(min_u - u1), math.ceil(max_u - u0)
                tile_v_min, tile_v_max = math.floor(min_v - v1), math.ceil(max_v - v0)
                tile_count = (tile_u_max - tile_u_min + 1) * (tile_v_max - tile_v_min + 1)
                if tile_count > max_tile_intersections:
                    raise LandmarkMatchError(
                        f"{texture_name}/{landmark.get('id')}: face {face.get('face_index')} "
                        f"requires {tile_count} repeat-tile checks"
                    )
                for tile_u in range(tile_u_min, tile_u_max + 1):
                    for tile_v in range(tile_v_min, tile_v_max + 1):
                        rect = (u0 + tile_u, v0 + tile_v, u1 + tile_u, v1 + tile_v)
                        intersection = _clip_polygon(uv_points, rect)
                        intersection_area = _polygon_area(intersection)
                        if intersection_area <= 1e-12:
                            continue
                        matches.append({
                            "face_index": face.get("face_index"),
                            "tile_offset": [tile_u, tile_v],
                            "intersection_uv_area": intersection_area,
                            "face_uv_area": face_uv_area,
                            "overlap_fraction": intersection_area / face_uv_area,
                            "landmark_coverage": intersection_area / ((u1 - u0) * (v1 - v0)),
                            "world_vertex_average": face.get("polygon_vertex_average"),
                            "world_bounds": _face_world_bounds(face),
                        })
            unique_faces = sorted({item["face_index"] for item in matches if item["face_index"] is not None})
            if slot is None:
                status = "texture_not_referenced"
            elif slot_face_count == 0:
                status = "texture_slot_unused"
            elif not faces:
                status = "face_mappings_missing"
            else:
                status = "matched" if matches else "no_face_uses_landmark_region"
            results.append({
                "texture_name": texture_name,
                "bsp_texture_slot_index": slot.get("index") if slot else None,
                "bsp_slot_face_reference_count": slot_face_count if slot else 0,
                "landmark_id": landmark.get("id"),
                "source_uv_bbox": bbox,
                "texture_face_count": len(faces),
                "matched_face_count": len(unique_faces),
                "tile_intersection_count": len(matches),
                "skipped_face_count": skipped_faces,
                "matched_face_indices": unique_faces,
                "matches": matches,
                "status": status,
            })

    return {
        "source_bsp_sha256": bsp_report.get("source_sha256"),
        "bsp_version": bsp_report.get("bsp_version"),
        "landmark_count": len(results),
        "matched_landmark_count": sum(item["status"] == "matched" for item in results),
        "unreferenced_texture_landmark_count": sum(item["status"] == "texture_not_referenced" for item in results),
        "unused_texture_slot_landmark_count": sum(item["status"] == "texture_slot_unused" for item in results),
        "missing_face_mapping_count": sum(item["status"] == "face_mappings_missing" for item in results),
        "unmatched_region_count": sum(item["status"] == "no_face_uses_landmark_region" for item in results),
        "landmarks": results,
        "coordinate_note": (
            "Landmark UV boxes use normalized top-left image coordinates. BSP texture_s/texture_t "
            "coordinates are normalized by the source texture dimensions and repeated by integer UV tiles. "
            "Matches identify BSP faces sampling the marked UV region; they are not a rendered visibility test."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Map source UV landmarks onto BSP face surfaces")
    parser.add_argument("bsp_report", type=Path)
    parser.add_argument("--manifest", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    bsp_report = json.loads(args.bsp_report.read_text(encoding="utf-8"))
    manifests = [json.loads(path.read_text(encoding="utf-8")) for path in args.manifest]
    result = match_uv_landmarks(bsp_report, manifests)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "landmark_count": result["landmark_count"],
        "matched_landmark_count": result["matched_landmark_count"],
        "unreferenced_texture_landmark_count": result["unreferenced_texture_landmark_count"],
        "unused_texture_slot_landmark_count": result["unused_texture_slot_landmark_count"],
        "missing_face_mapping_count": result["missing_face_mapping_count"],
        "unmatched_region_count": result["unmatched_region_count"],
        "output": str(args.out),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
