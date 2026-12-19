"""Inventory missing client assets reported by a GoldSrc/Xash3D runtime log."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any


MISSING_MODEL = re.compile(r"Could not load model\\s+([^\\s]+)\\s+from disk", re.IGNORECASE)


def classify_asset(path: str) -> str:
    normalized = path.replace("\\\\", "/").lower()
    if normalized.startswith("sprites/"):
        return "sprite"
    if normalized.startswith("models/player/"):
        return "player_model"
    if normalized.startswith("models/shield/"):
        return "shield_model"
    if normalized.startswith("models/v_"):
        return "view_model"
    if normalized.startswith("models/w_"):
        return "world_model"
    if normalized.startswith("models/p_"):
        return "player_weapon_model"
    if normalized.startswith(("models/rshell", "models/pshell")):
        return "shell_effect_model"
    if normalized.startswith("models/"):
        return "other_model"
    return "other"


def inventory_missing_assets(log_text: str) -> dict[str, Any]:
    paths = sorted(set(MISSING_MODEL.findall(log_text)))
    counts = Counter(classify_asset(path) for path in paths)
    return {
        "schema_version": 1,
        "status": "diagnostic_inventory",
        "unique_missing_asset_count": len(paths),
        "category_counts": dict(sorted(counts.items())),
        "missing_assets": [
            {"path": path, "category": classify_asset(path)} for path in paths
        ],
        "scope_note": (
            "Inventory of unique 'Could not load model ... from disk' messages in this runtime log. "
            "It describes this staged CI runtime only; it is not a complete-install manifest and "
            "does not establish that the user's licensed client installation lacks these files."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime_log", type=Path)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    report = inventory_missing_assets(args.runtime_log.read_text(encoding="utf-8", errors="replace"))
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("unique_missing_asset_count", "category_counts")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
