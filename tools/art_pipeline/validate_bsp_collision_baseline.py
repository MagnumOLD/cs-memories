"""Validate the approved GoldSrc collision-hull signature for a pinned BSP."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


class CollisionBaselineError(ValueError):
    """Raised when a BSP collision signature differs from the approved baseline."""


def _model_collision_roots_hash(summary: dict[str, Any]) -> str:
    models = summary.get("model_hull_headnodes")
    if not isinstance(models, list):
        raise CollisionBaselineError("collision summary is missing model_hull_headnodes")
    roots = []
    for model in sorted(models, key=lambda item: item.get("model_index", -1)):
        headnodes = model.get("headnodes")
        if not isinstance(headnodes, list) or len(headnodes) != 4:
            raise CollisionBaselineError("model hull headnode record must contain four roots")
        roots.append([model["model_index"], *headnodes[1:4]])
    encoded = json.dumps(roots, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def collision_signature(report: dict[str, Any]) -> dict[str, Any]:
    summary = report.get("collision_summary")
    if not isinstance(summary, dict):
        raise CollisionBaselineError("observed BSP report is missing collision_summary")
    hulls = summary.get("hulls")
    if not isinstance(hulls, list):
        raise CollisionBaselineError("collision summary is missing hull diagnostics")
    hull_by_id = {item.get("hull"): item for item in hulls}
    selected_hulls = []
    for hull_id in (1, 2, 3):
        item = hull_by_id.get(hull_id)
        if item is None:
            raise CollisionBaselineError(f"collision summary is missing hull {hull_id}")
        selected_hulls.append({
            "hull": hull_id,
            "root_count": item.get("root_count"),
            "reachable_node_count": item.get("reachable_node_count"),
            "terminal_leaf_or_contents_counts": item.get("terminal_leaf_or_contents_counts"),
            "maximum_tree_depth": item.get("maximum_tree_depth"),
        })
    return {
        "clipnode_count": summary.get("clipnode_count"),
        "clipnode_lump_sha256": summary.get("clipnode_lump_sha256"),
        "collision_plane_index_count": summary.get("collision_plane_index_count"),
        "collision_plane_records_sha256": summary.get("collision_plane_records_sha256"),
        "model_count": len(summary.get("model_hull_headnodes", [])),
        "model_collision_roots_sha256": _model_collision_roots_hash(summary),
        "hulls": selected_hulls,
    }


def validate_collision_baseline(report: dict[str, Any], baseline: dict[str, Any]) -> dict[str, Any]:
    observed_source = report.get("source_sha256")
    expected_source = baseline.get("source_bsp_sha256")
    if observed_source != expected_source:
        raise CollisionBaselineError(
            f"source BSP SHA-256 mismatch: expected {expected_source!r}, got {observed_source!r}"
        )
    expected = baseline.get("collision")
    if not isinstance(expected, dict):
        raise CollisionBaselineError("baseline is missing collision signature")
    actual = collision_signature(report)
    if actual != expected:
        differing = [
            key for key in sorted(set(actual) | set(expected))
            if actual.get(key) != expected.get(key)
        ]
        details = {
            key: {"expected": expected.get(key), "actual": actual.get(key)}
            for key in differing
        }
        raise CollisionBaselineError(
            "collision signature differs from approved baseline: " +
            json.dumps(details, sort_keys=True)
        )
    return {
        "status": "passed",
        "source_bsp_sha256": observed_source,
        "clipnode_count": actual["clipnode_count"],
        "model_count": actual["model_count"],
        "collision_hulls_checked": [1, 2, 3],
        "clipnode_lump_sha256": actual["clipnode_lump_sha256"],
        "model_collision_roots_sha256": actual["model_collision_roots_sha256"],
        "note": "Exact collision graph, referenced collision planes, and all brush-model hull roots match the approved source."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observed_report", type=Path)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    report = json.loads(args.observed_report.read_text(encoding="utf-8"))
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    try:
        result = validate_collision_baseline(report, baseline)
    except CollisionBaselineError as exc:
        result = {"status": "failed", "error": str(exc)}
        print(json.dumps(result, indent=2, sort_keys=True))
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
