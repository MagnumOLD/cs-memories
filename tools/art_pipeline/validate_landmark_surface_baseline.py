"""Validate approved Dust2 UV-landmark surface mappings against a pinned BSP baseline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


class SurfaceBaselineError(ValueError):
    """Raised when an observed landmark mapping differs from the approved baseline."""


def validate_surface_matches(observed: dict[str, Any], expected: dict[str, Any]) -> dict[str, Any]:
    source_hash = observed.get("source_bsp_sha256")
    expected_hash = expected.get("source_bsp_sha256")
    if source_hash != expected_hash:
        raise SurfaceBaselineError(
            f"source BSP SHA-256 mismatch: expected {expected_hash!r}, got {source_hash!r}"
        )

    def index(items: list[dict[str, Any]], label: str) -> dict[tuple[str, str], dict[str, Any]]:
        result = {}
        for item in items:
            key = (item.get("texture_name"), item.get("landmark_id"))
            if not all(isinstance(part, str) and part for part in key):
                raise SurfaceBaselineError(f"{label} contains an invalid texture/landmark identity")
            if key in result:
                raise SurfaceBaselineError(f"{label} contains duplicate entry {key[0]}/{key[1]}")
            result[key] = item
        return result

    actual = index(observed.get("landmarks", []), "observed report")
    baseline = index(expected.get("landmarks", []), "expected baseline")
    missing = sorted(set(baseline) - set(actual))
    unexpected = sorted(set(actual) - set(baseline))
    if missing or unexpected:
        raise SurfaceBaselineError(
            f"landmark inventory mismatch: missing={missing}, unexpected={unexpected}"
        )

    failures = []
    matched = 0
    for key, reference in baseline.items():
        result = actual[key]
        actual_status = result.get("status")
        expected_status = reference.get("status")
        actual_faces = sorted(result.get("matched_face_indices", []))
        expected_faces = sorted(reference.get("expected_face_indices", []))
        if actual_status != expected_status or actual_faces != expected_faces:
            failures.append({
                "texture_name": key[0],
                "landmark_id": key[1],
                "expected_status": expected_status,
                "actual_status": actual_status,
                "expected_face_indices": expected_faces,
                "actual_face_indices": actual_faces,
            })
        if actual_status == "matched":
            matched += 1
    if failures:
        raise SurfaceBaselineError("surface mapping differs from approved baseline: " +
                                   json.dumps(failures, sort_keys=True))

    return {
        "status": "passed",
        "source_bsp_sha256": source_hash,
        "landmark_count": len(baseline),
        "matched_landmark_count": matched,
        "texture_not_referenced_count": sum(
            item["status"] == "texture_not_referenced" for item in baseline.values()
        ),
        "texture_slot_unused_count": sum(
            item["status"] == "texture_slot_unused" for item in baseline.values()
        ),
        "note": "UV-to-BSP sampling only; does not prove rendered visibility or material appearance."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observed_report", type=Path)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    observed = json.loads(args.observed_report.read_text(encoding="utf-8"))
    expected = json.loads(args.baseline.read_text(encoding="utf-8"))
    try:
        result = validate_surface_matches(observed, expected)
    except SurfaceBaselineError as exc:
        result = {"status": "failed", "error": str(exc)}
        print(json.dumps(result, indent=2, sort_keys=True))
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(result, indent=2) + "\\n", encoding="utf-8")
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=2) + "\\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
