"""Compare BSP gameplay invariants against an approved GoldSrc map baseline."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any


class BspGameplayAuditError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BspGameplayAuditError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise BspGameplayAuditError(f"{path} must contain a JSON object")
    return value


def _count(report: dict, key: str) -> int:
    try:
        value = report[key]
    except KeyError as exc:
        raise BspGameplayAuditError(f"BSP report is missing {key}") from exc
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise BspGameplayAuditError(f"BSP report {key} must be a non-negative integer")
    return value


def _vec3(value: Any, label: str) -> list[float]:
    if not isinstance(value, list) or len(value) != 3:
        raise BspGameplayAuditError(f"{label} must be a three-number array")
    result = []
    for number in value:
        if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number):
            raise BspGameplayAuditError(f"{label} contains a non-finite or non-numeric coordinate")
        result.append(float(number))
    return result


def _class_counts(report: dict) -> dict[str, int]:
    summary = report.get("entity_summary")
    if not isinstance(summary, dict) or not isinstance(summary.get("class_counts"), dict):
        raise BspGameplayAuditError("BSP report has no entity class_counts")
    result = {}
    for key, value in summary["class_counts"].items():
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise BspGameplayAuditError(f"Invalid entity count for {key!r}")
        result[str(key)] = value
    return result


def _actual_counts(report: dict) -> dict[str, int]:
    geometry = report.get("geometry_summary")
    entities = report.get("entity_summary")
    if not isinstance(geometry, dict) or not isinstance(entities, dict):
        raise BspGameplayAuditError("BSP report lacks geometry_summary or entity_summary")
    classes = _class_counts(report)
    spawns = entities.get("player_spawns")
    bomb_targets = entities.get("bomb_targets")
    buy_zones = entities.get("buy_zones")
    if not all(isinstance(value, list) for value in (spawns, bomb_targets, buy_zones)):
        raise BspGameplayAuditError("BSP report has malformed gameplay entity arrays")
    return {
        "ct_spawns": classes.get("info_player_start", 0),
        "t_spawns": classes.get("info_player_deathmatch", 0),
        "bomb_targets": len(bomb_targets),
        "buy_zones": len(buy_zones),
        "bsp_models": _count(geometry, "bsp_model_count"),
        "faces": _count(geometry, "face_count"),
        "vertices": _count(geometry, "vertex_count"),
        "texture_slots": _count(report, "texture_count"),
        "embedded_texture_slots": _count(report, "embedded_texture_count"),
        "external_texture_slots": _count(report, "external_texture_slots"),
    }


def _match_points(source: list, candidate: list, tolerance: float, label: str) -> dict:
    if len(source) != len(candidate):
        return {"passed": False, "status": "count_mismatch", "source_count": len(source),
                "candidate_count": len(candidate), "max_distance": None}
    remaining = set(range(len(candidate)))
    distances = []
    for index, item in enumerate(source):
        if not isinstance(item, dict) or not isinstance(item.get("origin"), list):
            raise BspGameplayAuditError(f"{label} source item {index} has no origin")
        point = _vec3(item["origin"], f"{label} source origin")
        best = None
        for candidate_index in remaining:
            other_item = candidate[candidate_index]
            if not isinstance(other_item, dict) or other_item.get("classname") != item.get("classname"):
                continue
            other = _vec3(other_item.get("origin"), f"{label} candidate origin")
            distance = math.sqrt(sum((point[axis] - other[axis]) ** 2 for axis in range(3)))
            if best is None or distance < best[0]:
                best = (distance, candidate_index)
        if best is None:
            return {"passed": False, "status": "identity_mismatch", "item_index": index,
                    "max_distance": max(distances) if distances else None}
        distances.append(best[0])
        remaining.remove(best[1])
    maximum = max(distances, default=0.0)
    return {"passed": maximum <= tolerance, "status": "compared", "count": len(source),
            "max_distance": maximum, "tolerance": tolerance}


def _spatial_entities(report: dict, field: str) -> list[dict]:
    items = report["entity_summary"][field]
    model_count = _count(report.get("geometry_summary", {}), "bsp_model_count")
    result = []
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not isinstance(item.get("brush_model"), dict):
            raise BspGameplayAuditError(f"{field}[{index}] has no resolved brush_model bounds")
        brush = item["brush_model"]
        minimum = _vec3(brush.get("bounds_min"), f"{field}[{index}] bounds_min")
        maximum = _vec3(brush.get("bounds_max"), f"{field}[{index}] bounds_max")
        if any(minimum[axis] > maximum[axis] for axis in range(3)):
            raise BspGameplayAuditError(f"{field}[{index}] has inverted brush bounds")
        model_index = brush.get("model_index")
        if (isinstance(model_index, bool) or not isinstance(model_index, int) or
            model_index <= 0 or model_index >= model_count):
            raise BspGameplayAuditError(f"{field}[{index}] does not reference a valid submodel")
        origin = item.get("origin")
        result.append({"classname": item.get("classname"), "min": minimum, "max": maximum,
                       "origin": _vec3(origin, f"{field}[{index}] origin") if origin is not None else None})
    return result


def _match_brushes(source: list[dict], candidate: list[dict], tolerance: float) -> dict:
    if len(source) != len(candidate):
        return {"passed": False, "status": "count_mismatch", "source_count": len(source),
                "candidate_count": len(candidate)}
    remaining = set(range(len(candidate)))
    max_delta = 0.0
    for item in source:
        best = None
        center = [(item["min"][i] + item["max"][i]) / 2 for i in range(3)]
        for index in remaining:
            other = candidate[index]
            if item["classname"] != other["classname"]:
                continue
            other_center = [(other["min"][i] + other["max"][i]) / 2 for i in range(3)]
            distance = math.sqrt(sum((center[i] - other_center[i]) ** 2 for i in range(3)))
            if best is None or distance < best[0]:
                best = (distance, index)
        if best is None:
            return {"passed": False, "status": "identity_mismatch"}
        other = candidate[best[1]]
        remaining.remove(best[1])
        deltas = [abs(item[edge][axis] - other[edge][axis])
                  for edge in ("min", "max") for axis in range(3)]
        if item["origin"] is not None and other["origin"] is not None:
            deltas.extend(abs(item["origin"][axis] - other["origin"][axis]) for axis in range(3))
        elif item["origin"] != other["origin"]:
            return {"passed": False, "status": "origin_metadata_mismatch"}
        max_delta = max(max_delta, *deltas)
    return {"passed": max_delta <= tolerance, "status": "compared", "count": len(source),
            "max_coordinate_delta": max_delta, "tolerance": tolerance}


def compare_bsp_gameplay(baseline: dict, candidate: dict, manifest: dict) -> dict:
    approved = manifest.get("approved_baseline")
    if not isinstance(approved, dict):
        raise BspGameplayAuditError("Manifest has no approved_baseline object")
    expected_hash = approved.get("source_sha256")
    if (not isinstance(expected_hash, str) or len(expected_hash) != 64 or
        any(char not in "0123456789abcdef" for char in expected_hash.lower())):
        raise BspGameplayAuditError("Manifest must declare the approved baseline SHA-256")
    if approved.get("bsp_version") != 30:
        raise BspGameplayAuditError("Approved baseline manifest must target BSP version 30")
    if baseline.get("source_sha256") != expected_hash:
        raise BspGameplayAuditError("Baseline BSP report SHA-256 does not match the approved map")
    if baseline.get("bsp_version") != 30 or candidate.get("bsp_version") != 30:
        raise BspGameplayAuditError("Both maps must be GoldSrc BSP version 30")
    expected_counts = approved.get("expected_counts")
    if not isinstance(expected_counts, dict):
        raise BspGameplayAuditError("Manifest has no expected_counts object")
    baseline_counts, candidate_counts = _actual_counts(baseline), _actual_counts(candidate)
    for key, value in expected_counts.items():
        if key not in baseline_counts or isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise BspGameplayAuditError(f"Manifest expected count {key!r} is invalid")
    baseline_checks = {key: {"expected": value, "actual": baseline_counts.get(key),
                             "passed": baseline_counts.get(key) == value}
                       for key, value in expected_counts.items()}
    count_deltas = {key: {"baseline": baseline_counts[key], "candidate": candidate_counts[key],
                          "matches": baseline_counts[key] == candidate_counts[key]}
                    for key in ("ct_spawns", "t_spawns", "bomb_targets", "buy_zones")}

    raw_tolerance = approved.get("gameplay_coordinate_tolerance", 0.01)
    if isinstance(raw_tolerance, bool) or not isinstance(raw_tolerance, (int, float)):
        raise BspGameplayAuditError("Invalid gameplay_coordinate_tolerance")
    tolerance = float(raw_tolerance)
    if not math.isfinite(tolerance) or tolerance < 0:
        raise BspGameplayAuditError("Invalid gameplay_coordinate_tolerance")
    source_spawns = baseline["entity_summary"]["player_spawns"]
    candidate_spawns = candidate["entity_summary"]["player_spawns"]
    world_bounds = candidate.get("geometry_summary", {}).get("world_bounds_from_faces")
    if not isinstance(world_bounds, dict):
        raise BspGameplayAuditError("Candidate BSP report has no world bounds")
    world_min = _vec3(world_bounds.get("min"), "candidate world bounds min")
    world_max = _vec3(world_bounds.get("max"), "candidate world bounds max")
    spawn_checks = {}
    for classname in ("info_player_start", "info_player_deathmatch"):
        left = [item for item in source_spawns if item.get("classname") == classname]
        right = [item for item in candidate_spawns if item.get("classname") == classname]
        spawn_checks[classname] = _match_points(left, right, tolerance, classname)
        seen = []
        duplicate = False
        for item in right:
            point = _vec3(item.get("origin"), f"{classname} spawn")
            if any(math.dist(point, old) <= tolerance for old in seen):
                duplicate = True
            seen.append(point)
        outside = any(
            any(point[axis] < world_min[axis] - tolerance or point[axis] > world_max[axis] + tolerance
                for axis in range(3))
            for point in seen
        )
        spawn_checks[classname]["no_duplicate_positions"] = not duplicate
        spawn_checks[classname]["inside_world_bounds"] = not outside
        spawn_checks[classname]["passed"] = (
            spawn_checks[classname]["passed"] and not duplicate and not outside
        )

    brush_checks = {}
    for field in ("bomb_targets", "buy_zones"):
        brush_checks[field] = _match_brushes(
            _spatial_entities(baseline, field), _spatial_entities(candidate, field), tolerance
        )

    left_bounds = baseline.get("geometry_summary", {}).get("world_bounds_from_faces")
    right_bounds = candidate.get("geometry_summary", {}).get("world_bounds_from_faces")
    if not isinstance(left_bounds, dict) or not isinstance(right_bounds, dict):
        raise BspGameplayAuditError("Both BSP reports must include world_bounds_from_faces")
    world_delta = [abs(a - b) for edge in ("min", "max")
                   for a, b in zip(_vec3(left_bounds.get(edge), "baseline world bounds"),
                                   _vec3(right_bounds.get(edge), "candidate world bounds"))]
    world_check = {"passed": max(world_delta, default=0.0) <= tolerance,
                   "max_coordinate_delta": max(world_delta, default=0.0), "tolerance": tolerance}

    checks = [
        {"name": "approved baseline identity and expected source counts",
         "passed": all(item["passed"] for item in baseline_checks.values()), "details": baseline_checks},
        {"name": "CT/T spawn counts", "passed": all(
            count_deltas[key]["matches"] for key in ("ct_spawns", "t_spawns")), "details": count_deltas},
        {"name": "spawn positions and uniqueness", "passed": all(
            item["passed"] for item in spawn_checks.values()), "details": spawn_checks},
        {"name": "bombsite and buy-zone brush volumes", "passed": all(
            item["passed"] for item in brush_checks.values()), "details": brush_checks},
        {"name": "world bounds", **world_check},
    ]
    return {
        "status": "passed" if all(item["passed"] for item in checks) else "rejected",
        "approved_baseline_sha256": expected_hash,
        "candidate_sha256": candidate.get("source_sha256"),
        "checks": checks,
        "diagnostics": {"baseline_counts": baseline_counts, "candidate_counts": candidate_counts,
                        "face_count_is_diagnostic_only": True,
                        "vertex_count_is_diagnostic_only": True,
                        "texture_slot_count_is_diagnostic_only": True},
        "tolerance_model_units": tolerance,
        "note": "This gate protects spawn positions, bombsite/buy-zone brush bounds, and world extents. It does not replace navigation, line-of-sight, collision, or in-game playtesting."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare BSP gameplay invariants against the approved map baseline.")
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    result = compare_bsp_gameplay(_load(args.baseline), _load(args.candidate), _load(args.manifest))
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    print(rendered)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(rendered + "\n", encoding="utf-8")
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
