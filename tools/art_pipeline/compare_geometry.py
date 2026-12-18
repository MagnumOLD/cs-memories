"""Compare original and upgraded model geometry without rescaling either source."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


class GeometryComparisonError(ValueError):
    pass


def _load(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise GeometryComparisonError(f"Cannot read geometry JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise GeometryComparisonError(f"{path} must contain a JSON object")
    return value


def _vec3(value, label: str) -> list[float]:
    if not isinstance(value, list) or len(value) != 3:
        raise GeometryComparisonError(f"{label} must be a three-number array")
    result = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item):
            raise GeometryComparisonError(f"{label} contains a non-finite or non-numeric coordinate")
        result.append(float(item))
    return result


def _close(a: float, b: float, absolute: float, relative: float) -> bool:
    return abs(a - b) <= absolute + relative * max(abs(a), abs(b))


def _coordinate_policy(document: dict, label: str) -> dict:
    policy = document.get("coordinate_policy")
    if not isinstance(policy, dict):
        raise GeometryComparisonError(f"{label} geometry has no coordinate_policy metadata")
    units, space = policy.get("units"), policy.get("space")
    if not isinstance(units, str) or not units or not isinstance(space, str) or not space:
        raise GeometryComparisonError(f"{label} coordinate_policy must declare units and space")
    if policy.get("rescale_applied") is True:
        raise GeometryComparisonError(f"{label} geometry report declares that rescaling was applied")
    return {"units": units, "space": space}


def _models(document: dict, label: str) -> dict[str, dict]:
    bodyparts = document.get("bodyparts")
    if not isinstance(bodyparts, list):
        raise GeometryComparisonError(f"{label} geometry has no bodyparts array")
    result = {}
    for bp_index, bodypart in enumerate(bodyparts):
        if not isinstance(bodypart, dict) or not isinstance(bodypart.get("models"), list):
            raise GeometryComparisonError(f"{label} bodypart {bp_index} is malformed")
        bp_name = str(bodypart.get("name", ""))
        for model_index, model in enumerate(bodypart["models"]):
            if not isinstance(model, dict):
                raise GeometryComparisonError(f"{label} model record is malformed")
            model_name = str(model.get("name", ""))
            key = f"{bp_name}/{model_name}"
            if key in result:
                key = f"{key}#{bp_index}:{model_index}"
            bounds = model.get("vertex_bounds_model_space")
            if bounds is None:
                raise GeometryComparisonError(f"{label} model {key} has no vertex bounds")
            result[key] = {
                "min": _vec3(bounds.get("min"), f"{label} {key} bounds.min"),
                "max": _vec3(bounds.get("max"), f"{label} {key} bounds.max"),
            }
    if not result:
        raise GeometryComparisonError(f"{label} geometry contains no model vertex bounds")
    return result


def _bones(document: dict, label: str) -> dict[str, str | None]:
    raw = document.get("bones", [])
    if not isinstance(raw, list):
        raise GeometryComparisonError(f"{label} bones must be an array")
    result = {}
    for item in raw:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise GeometryComparisonError(f"{label} contains a malformed bone record")
        name = item["name"]
        parent_index = item.get("parent_index")
        if isinstance(parent_index, bool) or not isinstance(parent_index, int):
            raise GeometryComparisonError(f"{label} bone {name!r} has an invalid parent index")
        if name in result:
            raise GeometryComparisonError(f"{label} has duplicate bone name {name!r}")
        result[name] = parent_index
    names = {item["bone_index"]: item["name"] for item in raw}
    return {name: (None if parent == -1 else names.get(parent, f"<invalid:{parent}>"))
            for name, parent in result.items()}


def _hitboxes(document: dict, label: str) -> dict[str, dict]:
    raw = document.get("hitboxes", [])
    if not isinstance(raw, list):
        raise GeometryComparisonError(f"{label} hitboxes must be an array")
    result = {}
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise GeometryComparisonError(f"{label} hitbox {index} is malformed")
        key = f"{item.get('bone_name', '')}#{item.get('group', 0)}:{index}"
        result[key] = {
            "min": _vec3(item.get("min"), f"{label} hitbox {key}.min"),
            "max": _vec3(item.get("max"), f"{label} hitbox {key}.max"),
        }
    return result


def _named_records(document: dict, field: str, label: str) -> dict[str, dict]:
    raw = document.get(field, [])
    if not isinstance(raw, list):
        raise GeometryComparisonError(f"{label} {field} must be an array")
    result = {}
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise GeometryComparisonError(f"{label} {field} record {index} is malformed")
        identity = item.get("name", item.get("label"))
        if not isinstance(identity, str) or not identity:
            raise GeometryComparisonError(f"{label} {field} record {index} has no identity")
        if identity in result:
            raise GeometryComparisonError(f"{label} {field} contains duplicate identity {identity!r}")
        result[identity] = item
    return result


def _bounds_comparison(source: dict, derivative: dict, absolute: float, relative: float) -> dict:
    dimensions_source = [source["max"][i] - source["min"][i] for i in range(3)]
    dimensions_derivative = [derivative["max"][i] - derivative["min"][i] for i in range(3)]
    center_source = [(source["max"][i] + source["min"][i]) / 2 for i in range(3)]
    center_derivative = [(derivative["max"][i] + derivative["min"][i]) / 2 for i in range(3)]
    min_delta = [derivative["min"][i] - source["min"][i] for i in range(3)]
    max_delta = [derivative["max"][i] - source["max"][i] for i in range(3)]
    dimension_delta = [dimensions_derivative[i] - dimensions_source[i] for i in range(3)]
    axis_tolerances = [
        absolute + relative * max(abs(dimensions_source[i]), abs(dimensions_derivative[i]))
        for i in range(3)
    ]
    passed = (
        all(abs(source[edge][axis] - derivative[edge][axis]) <= axis_tolerances[axis]
            for edge in ("min", "max") for axis in range(3))
        and all(abs(dimension_delta[axis]) <= axis_tolerances[axis] for axis in range(3))
    )
    ratios = [
        (dimensions_derivative[i] / dimensions_source[i]) if dimensions_source[i] else None
        for i in range(3)
    ]
    return {
        "passed": passed,
        "source_dimensions": dimensions_source,
        "derivative_dimensions": dimensions_derivative,
        "dimension_delta": dimension_delta,
        "dimension_ratio": ratios,
        "axis_tolerance": axis_tolerances,
        "source_center": center_source,
        "derivative_center": center_derivative,
        "center_delta": [center_derivative[i] - center_source[i] for i in range(3)],
        "min_delta": min_delta,
        "max_delta": max_delta,
    }


def _landmark_results(path: Path | None, absolute: float) -> list[dict]:
    if path is None:
        return []
    raw = _load(path)
    landmarks = raw.get("landmarks")
    if not isinstance(landmarks, list):
        raise GeometryComparisonError("Landmark file must contain a 'landmarks' array")
    results = []
    for index, item in enumerate(landmarks):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise GeometryComparisonError(f"Landmark {index} is malformed")
        source = _vec3(item.get("source"), f"landmark {item['id']} source")
        derivative = _vec3(item.get("derivative"), f"landmark {item['id']} derivative")
        tolerance = item.get("tolerance", absolute)
        if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not math.isfinite(tolerance) or tolerance < 0:
            raise GeometryComparisonError(f"Landmark {item['id']} has invalid tolerance")
        delta = [derivative[i] - source[i] for i in range(3)]
        distance = math.sqrt(sum(value * value for value in delta))
        results.append({"id": item["id"], "source": source, "derivative": derivative,
                        "delta": delta, "distance": distance, "tolerance": float(tolerance),
                        "passed": distance <= tolerance})
    return results


def _animation_motion_comparison(left: dict, right: dict, absolute: float, relative: float) -> dict:
    left_anim, right_anim = left.get("animation"), right.get("animation")
    if left_anim is None or right_anim is None:
        return {"status": "not_present_in_report", "passed": True, "compared_samples": 0}
    left_status, right_status = left_anim.get("status"), right_anim.get("status")
    if left_status != right_status:
        return {"status": "animation_decode_status_mismatch", "passed": False,
                "source_status": left_status, "derivative_status": right_status,
                "compared_samples": 0}
    if left_status == "external_sequence_group":
        return {"status": "external_sequence_group_unresolved", "passed": False,
                "sequence_group": left_anim.get("sequence_group"), "compared_samples": 0}
    if left_status == "no_frame_bone_animation":
        return {"status": "static_or_empty", "passed": True, "compared_samples": 0}
    if left_status != "decoded":
        return {"status": "animation_not_decoded", "passed": False,
                "source_status": left_status, "compared_samples": 0}
    left_blends, right_blends = left_anim.get("decoded_blends"), right_anim.get("decoded_blends")
    if not isinstance(left_blends, list) or not isinstance(right_blends, list) or len(left_blends) != len(right_blends):
        return {"status": "blend_count_mismatch", "passed": False, "compared_samples": 0}
    compared, maximum, squared_sum, passed = 0, 0.0, 0.0, True
    for blend_index, (left_blend, right_blend) in enumerate(zip(left_blends, right_blends)):
        left_bones, right_bones = left_blend.get("bones"), right_blend.get("bones")
        if not isinstance(left_bones, list) or not isinstance(right_bones, list) or len(left_bones) != len(right_bones):
            return {"status": "bone_track_count_mismatch", "passed": False, "blend_index": blend_index,
                    "compared_samples": compared}
        for bone_index, (left_bone, right_bone) in enumerate(zip(left_bones, right_bones)):
            if left_bone.get("bone_name") != right_bone.get("bone_name"):
                return {"status": "bone_track_identity_mismatch", "passed": False,
                        "blend_index": blend_index, "bone_index": bone_index,
                        "compared_samples": compared}
            for channel_group in ("position", "rotation"):
                a_group, b_group = left_bone.get(channel_group), right_bone.get(channel_group)
                if not isinstance(a_group, list) or not isinstance(b_group, list) or len(a_group) != 3 or len(b_group) != 3:
                    raise GeometryComparisonError(f"Animation {channel_group} must contain three channels")
                for axis, (a_values, b_values) in enumerate(zip(a_group, b_group)):
                    if not isinstance(a_values, list) or not isinstance(b_values, list) or len(a_values) != len(b_values):
                        return {"status": "frame_track_length_mismatch", "passed": False,
                                "blend_index": blend_index, "bone_index": bone_index,
                                "channel_group": channel_group, "axis": axis,
                                "compared_samples": compared}
                    for a, b in zip(a_values, b_values):
                        if (isinstance(a, bool) or isinstance(b, bool) or
                            not isinstance(a, (int, float)) or not isinstance(b, (int, float)) or
                            not math.isfinite(a) or not math.isfinite(b)):
                            raise GeometryComparisonError("Animation tracks must contain finite numeric samples")
                        delta = abs(float(a) - float(b))
                        tolerance = absolute + relative * max(abs(float(a)), abs(float(b)))
                        maximum = max(maximum, delta)
                        squared_sum += delta * delta
                        compared += 1
                        if delta > tolerance:
                            passed = False
    return {"status": "compared", "passed": passed, "compared_samples": compared,
            "max_absolute_error": maximum,
            "rms_error": math.sqrt(squared_sum / compared) if compared else 0.0}


def compare_geometry(source_path: Path, derivative_path: Path, *,
                     absolute_tolerance: float = 0.01,
                     relative_tolerance: float = 0.001,
                     landmarks_path: Path | None = None) -> dict:
    if absolute_tolerance < 0 or relative_tolerance < 0:
        raise GeometryComparisonError("Tolerances must be non-negative")
    source_doc, derivative_doc = _load(source_path), _load(derivative_path)
    source_policy = _coordinate_policy(source_doc, "Source")
    derivative_policy = _coordinate_policy(derivative_doc, "Derivative")
    coordinate_policy_matches = source_policy == derivative_policy
    source_models = _models(source_doc, "Source")
    derivative_models = _models(derivative_doc, "Derivative")
    source_keys, derivative_keys = set(source_models), set(derivative_models)
    model_results = {}
    for key in sorted(source_keys & derivative_keys):
        model_results[key] = _bounds_comparison(
            source_models[key], derivative_models[key], absolute_tolerance, relative_tolerance)
    missing_models = sorted(source_keys - derivative_keys)
    added_models = sorted(derivative_keys - source_keys)

    source_bones, derivative_bones = _bones(source_doc, "Source"), _bones(derivative_doc, "Derivative")
    missing_bones = sorted(set(source_bones) - set(derivative_bones))
    added_bones = sorted(set(derivative_bones) - set(source_bones))
    changed_parents = sorted(
        name for name in set(source_bones) & set(derivative_bones)
        if source_bones[name] != derivative_bones[name]
    )

    source_hitboxes, derivative_hitboxes = _hitboxes(source_doc, "Source"), _hitboxes(derivative_doc, "Derivative")
    missing_hitboxes = sorted(set(source_hitboxes) - set(derivative_hitboxes))
    added_hitboxes = sorted(set(derivative_hitboxes) - set(source_hitboxes))
    hitbox_results = {
        key: _bounds_comparison(source_hitboxes[key], derivative_hitboxes[key],
                                absolute_tolerance, relative_tolerance)
        for key in sorted(set(source_hitboxes) & set(derivative_hitboxes))
    }
    landmark_results = _landmark_results(landmarks_path, absolute_tolerance)

    source_attachments = _named_records(source_doc, "attachments", "Source")
    derivative_attachments = _named_records(derivative_doc, "attachments", "Derivative")
    missing_attachments = sorted(set(source_attachments) - set(derivative_attachments))
    added_attachments = sorted(set(derivative_attachments) - set(source_attachments))
    attachment_results = {}
    for name in sorted(set(source_attachments) & set(derivative_attachments)):
        left, right = source_attachments[name], derivative_attachments[name]
        left_origin = _vec3(left.get("origin"), f"Source attachment {name}.origin")
        right_origin = _vec3(right.get("origin"), f"Derivative attachment {name}.origin")
        left_vectors, right_vectors = left.get("vectors"), right.get("vectors")
        if not isinstance(left_vectors, list) or not isinstance(right_vectors, list) or len(left_vectors) != 3 or len(right_vectors) != 3:
            raise GeometryComparisonError(f"Attachment {name!r} must contain three orientation vectors")
        left_vectors = [_vec3(v, f"Source attachment {name}.vectors") for v in left_vectors]
        right_vectors = [_vec3(v, f"Derivative attachment {name}.vectors") for v in right_vectors]
        attachment_results[name] = {
            "bone_matches": left.get("bone_name", left.get("bone_index")) == right.get("bone_name", right.get("bone_index")),
            "origin_passed": all(abs(left_origin[i] - right_origin[i]) <= absolute_tolerance for i in range(3)),
            "orientation_passed": all(abs(left_vectors[r][c] - right_vectors[r][c]) <= absolute_tolerance for r in range(3) for c in range(3)),
        }

    source_sequences = _named_records(source_doc, "sequences", "Source")
    derivative_sequences = _named_records(derivative_doc, "sequences", "Derivative")
    missing_sequences = sorted(set(source_sequences) - set(derivative_sequences))
    added_sequences = sorted(set(derivative_sequences) - set(source_sequences))
    sequence_results = {}
    for name in sorted(set(source_sequences) & set(derivative_sequences)):
        left, right = source_sequences[name], derivative_sequences[name]
        sequence_results[name] = {
            "frame_count_matches": left.get("frame_count") == right.get("frame_count"),
            "fps_matches": _close(float(left.get("fps", 0)), float(right.get("fps", 0)), absolute_tolerance, relative_tolerance),
            "bounds_passed": all(abs(float(left.get("bounds_min", [0, 0, 0])[i]) - float(right.get("bounds_min", [0, 0, 0])[i])) <= absolute_tolerance and abs(float(left.get("bounds_max", [0, 0, 0])[i]) - float(right.get("bounds_max", [0, 0, 0])[i])) <= absolute_tolerance for i in range(3)),
            "animation_motion": _animation_motion_comparison(left, right, absolute_tolerance, relative_tolerance),
        }

    checks = [
        {"name": "coordinate units and space", "passed": coordinate_policy_matches,
         "source": source_policy, "derivative": derivative_policy},
        {"name": "model set", "passed": not missing_models and not added_models,
         "missing": missing_models, "added": added_models},
        {"name": "model bounds, scale, proportions and placement",
         "passed": bool(model_results) and all(item["passed"] for item in model_results.values())},
        {"name": "bone names and hierarchy",
         "passed": not missing_bones and not added_bones and not changed_parents,
         "missing": missing_bones, "added": added_bones, "changed_parents": changed_parents},
        {"name": "hitbox set", "passed": not missing_hitboxes and not added_hitboxes,
         "missing": missing_hitboxes, "added": added_hitboxes},
        {"name": "hitbox bounds",
         "passed": all(item["passed"] for item in hitbox_results.values())},
        {"name": "attachment identities, bones and transforms",
         "passed": not missing_attachments and not added_attachments and all(
             item["bone_matches"] and item["origin_passed"] and item["orientation_passed"]
             for item in attachment_results.values()),
         "missing": missing_attachments, "added": added_attachments},
        {"name": "animation sequence identities and timing",
         "passed": not missing_sequences and not added_sequences and all(
             item["frame_count_matches"] and item["fps_matches"] and item["bounds_passed"]
             and item["animation_motion"]["passed"] for item in sequence_results.values()),
         "missing": missing_sequences, "added": added_sequences},
    ]
    if landmarks_path is not None:
        checks.append({"name": "explicit identity landmarks",
                       "passed": bool(landmark_results) and all(item["passed"] for item in landmark_results)})
    passed = all(item["passed"] for item in checks)
    return {
        "status": "passed" if passed else "rejected",
        "tolerances": {"absolute_model_units": absolute_tolerance,
                       "relative": relative_tolerance},
        "checks": checks,
        "models": model_results,
        "hitboxes": hitbox_results,
        "attachments": attachment_results,
        "sequences": sequence_results,
        "landmarks": landmark_results,
        "diagnostics": {
            "source_counts": source_doc.get("counts", {}),
            "derivative_counts": derivative_doc.get("counts", {}),
            "polygon_count_is_diagnostic_only": True,
        },
        "coordinate_policy": {"source": source_policy, "derivative": derivative_policy,
                              "automatic_alignment": False, "automatic_rescaling": False,
                              "policies_match": coordinate_policy_matches},
        "note": "This numerical gate checks model-space bounds, named bone hierarchy, hitbox bounds and explicitly supplied landmark pairs. It also compares named attachment transforms and sequence timing/bounds, and compares decoded per-frame position/rotation channels with max-error and RMS metrics. It does not replace silhouette review, UV/texture landmark review or in-game testing.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare original and upgraded model geometry without rescaling.")
    parser.add_argument("source", type=Path, help="Source geometry JSON from mdl_geometry")
    parser.add_argument("derivative", type=Path, help="Derivative geometry JSON using the same report schema")
    parser.add_argument("--landmarks", type=Path, help="Optional JSON file containing explicit source/derivative landmark pairs")
    parser.add_argument("--absolute-tolerance", type=float, default=0.01, help="Absolute tolerance in original model units (default: 0.01)")
    parser.add_argument("--relative-tolerance", type=float, default=0.001, help="Relative tolerance (default: 0.001)")
    parser.add_argument("--json", type=Path, required=True, help="Output report path")
    args = parser.parse_args()
    result = compare_geometry(args.source, args.derivative,
                              absolute_tolerance=args.absolute_tolerance,
                              relative_tolerance=args.relative_tolerance,
                              landmarks_path=args.landmarks)
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    print(rendered)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(rendered + "\n", encoding="utf-8")
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
