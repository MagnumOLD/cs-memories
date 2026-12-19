"""Validate that Dust2 player spawn origins are outside solid expanded collision hulls."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any


class SpawnClearanceError(ValueError):
    """Raised when a player spawn origin is inside a solid collision hull."""


def validate_spawn_clearance(report: dict[str, Any], expected_spawns: int | None = None) -> dict[str, Any]:
    entity_summary = report.get("entity_summary")
    if not isinstance(entity_summary, dict):
        raise SpawnClearanceError("BSP report is missing entity_summary")
    audit = entity_summary.get("spawn_collision_audit")
    if not isinstance(audit, dict):
        raise SpawnClearanceError("BSP report is missing spawn_collision_audit")
    spawns = audit.get("spawns")
    if not isinstance(spawns, list):
        raise SpawnClearanceError("spawn collision audit is missing spawn records")
    if audit.get("tested_spawn_count") != len(spawns):
        raise SpawnClearanceError("spawn collision audit count does not match its spawn records")
    hulls_tested = audit.get("hulls_tested")
    if (
        not isinstance(hulls_tested, list)
        or any(type(hull) is not int for hull in hulls_tested)
        or not {1, 2}.issubset(set(hulls_tested))
    ):
        raise SpawnClearanceError("spawn collision audit does not declare both standing and crouched hulls")
    if expected_spawns is not None and len(spawns) != expected_spawns:
        raise SpawnClearanceError(
            f"expected {expected_spawns} tested spawns, got {len(spawns)}"
        )

    hull_counts: dict[str, Counter] = {"1": Counter(), "2": Counter()}
    solid_counts = {"1": 0, "2": 0}
    solid_spawns = []
    for index, spawn in enumerate(spawns):
        if not isinstance(spawn, dict):
            raise SpawnClearanceError(f"spawn {index} record is not an object")
        contents = spawn.get("hull_contents")
        if not isinstance(contents, dict):
            raise SpawnClearanceError(f"spawn {index} is missing hull_contents")
        for hull in ("1", "2"):
            if hull not in contents or not isinstance(contents[hull], int):
                raise SpawnClearanceError(f"spawn {index} is missing integer hull {hull} contents")
            value = contents[hull]
            hull_counts[hull][value] += 1
            if value == -2:  # GoldSrc CONTENTS_SOLID
                solid_counts[hull] += 1
                solid_spawns.append({
                    "index": index,
                    "classname": spawn.get("classname"),
                    "origin": spawn.get("origin"),
                    "hull": int(hull),
                })

    if solid_spawns:
        raise SpawnClearanceError(
            "player spawn origin is inside CONTENTS_SOLID for a standing/crouched collision hull: " +
            json.dumps(solid_spawns, sort_keys=True)
        )

    reported_contents = audit.get("contents_counts_by_hull")
    if not isinstance(reported_contents, dict):
        raise SpawnClearanceError("spawn collision audit is missing contents_counts_by_hull")
    for hull in ("1", "2"):
        expected_contents = {str(value): count for value, count in sorted(hull_counts[hull].items())}
        observed_contents = reported_contents.get(hull)
        if observed_contents != expected_contents:
            raise SpawnClearanceError(
                f"hull {hull} contents count mismatch: report={observed_contents}, "
                f"recomputed={expected_contents}"
            )

    reported_solid_counts = audit.get("solid_spawn_count_by_hull")
    if not isinstance(reported_solid_counts, dict):
        raise SpawnClearanceError("spawn collision audit is missing solid_spawn_count_by_hull")
    for hull in ("1", "2"):
        if reported_solid_counts.get(hull) != solid_counts[hull]:
            raise SpawnClearanceError(
                f"hull {hull} solid count mismatch: report={reported_solid_counts.get(hull)}, "
                f"recomputed={solid_counts[hull]}"
            )

    return {
        "status": "passed",
        "tested_spawn_count": len(spawns),
        "standing_hull_solid_spawn_count": solid_counts["1"],
        "crouched_hull_solid_spawn_count": solid_counts["2"],
        "contents_counts_by_hull": {
            hull: dict(sorted(counts.items())) for hull, counts in hull_counts.items()
        },
        "note": "Every approved player spawn origin is outside CONTENTS_SOLID for BSP collision hulls 1 and 2. This static placement check does not replace movement, jump, crouch or in-game spawn testing."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observed_report", type=Path)
    parser.add_argument("--expected-spawns", type=int)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    report = json.loads(args.observed_report.read_text(encoding="utf-8"))
    try:
        result = validate_spawn_clearance(report, args.expected_spawns)
    except SpawnClearanceError as exc:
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
