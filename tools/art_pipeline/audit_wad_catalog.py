"""Reconcile GoldSrc BSP external texture slots against extracted WAD3 catalogs."""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def audit_catalog(bsp: dict[str, Any], wad_reports: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare named external BSP texture slots with one or more WAD extraction reports."""
    bsp_textures = bsp.get("textures", [])
    external = [
        item for item in bsp_textures
        if item.get("external") is True or item.get("embedded") is False or item.get("storage") == "external_wad"
    ]
    external_by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)
    unnamed_external_slots = []
    for item in external:
        name = item.get("name")
        if not name:
            unnamed_external_slots.append(item.get("index"))
        else:
            external_by_name[name.casefold()].append(item)

    wad_by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)
    sources = []
    for report in wad_reports:
        source = report.get("source", "unknown.wad")
        sources.append({
            "source": source,
            "source_bytes": report.get("source_bytes"),
            "exported_count": report.get("exported_count", len(report.get("exported", []))),
            "skipped_count": len(report.get("skipped", [])),
        })
        for texture in report.get("exported", []):
            name = texture.get("name")
            if name:
                wad_by_name[name.casefold()].append({
                    **texture,
                    "source": source,
                })

    required = set(external_by_name)
    available = set(wad_by_name)
    matched = sorted(required & available)
    missing = sorted(required - available)
    unused = sorted(available - required)
    duplicate_sources = {
        name: [entry["source"] for entry in entries]
        for name, entries in sorted(wad_by_name.items()) if len(entries) > 1
    }
    dimension_conflicts = {}
    for name in matched:
        bsp_dims = {
            (entry.get("width"), entry.get("height"))
            for entry in external_by_name[name]
            if entry.get("width") is not None and entry.get("height") is not None
        }
        wad_dims = {
            (entry.get("width"), entry.get("height"))
            for entry in wad_by_name[name]
        }
        if bsp_dims and wad_dims and bsp_dims != wad_dims:
            dimension_conflicts[name] = {
                "bsp": sorted([list(x) for x in bsp_dims]),
                "wad": sorted([list(x) for x in wad_dims]),
            }

    external_face_reference_count = sum(
        max(0, int(entry.get("face_reference_count", 0) or 0)) for entry in external
    )
    unresolved_names = set(missing)
    unresolved_external_face_references = sum(
        max(0, int(entry.get("face_reference_count", 0) or 0))
        for entry in external
        if not entry.get("name") or str(entry.get("name")).casefold() in unresolved_names
    )
    matched_external_face_references = external_face_reference_count - unresolved_external_face_references
    texture_usage = []
    for entry in external:
        texture_name = entry.get("name")
        normalized_name = str(texture_name).casefold() if texture_name else None
        sources_for_name = wad_by_name.get(normalized_name, []) if normalized_name else []
        texture_usage.append({
            "texture_index": entry.get("index"),
            "name": texture_name,
            "width": entry.get("width"),
            "height": entry.get("height"),
            "face_reference_count": max(0, int(entry.get("face_reference_count", 0) or 0)),
            "status": "unnamed" if not texture_name else ("matched" if normalized_name in available else "missing"),
            "source_wads": sorted({item["source"] for item in sources_for_name}),
        })
    texture_usage.sort(key=lambda item: (-item["face_reference_count"], str(item["name"] or "")))

    return {
        "source_bsp": bsp.get("source"),
        "bsp_version": bsp.get("bsp_version"),
        "wad_sources": sources,
        "external_texture_slot_count": len(external),
        "named_external_texture_count": len(required),
        "unnamed_external_texture_slots": unnamed_external_slots,
        "matched_texture_count": len(matched),
        "matched_texture_names": matched,
        "missing_texture_count": len(missing),
        "missing_texture_names": missing,
        "unused_wad_texture_count": len(unused),
        "unused_wad_texture_names": unused,
        "duplicate_wad_texture_names": duplicate_sources,
        "dimension_conflicts": dimension_conflicts,
        "external_face_reference_count": external_face_reference_count,
        "matched_external_face_reference_count": matched_external_face_references,
        "external_texture_usage": texture_usage,
        "unresolved_external_face_references": unresolved_external_face_references,
        "status": "complete" if not missing and not unnamed_external_slots and not dimension_conflicts else "incomplete",
        "note": (
            "Name-based reconciliation only. A matching name does not prove identical pixel content, "
            "palette, provenance, or redistribution rights."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Reconcile BSP external texture slots with WAD3 extraction reports.")
    parser.add_argument("bsp_report", type=Path)
    parser.add_argument("wad_reports", nargs="+", type=Path)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    bsp = json.loads(args.bsp_report.read_text(encoding="utf-8"))
    wads = [json.loads(path.read_text(encoding="utf-8")) for path in args.wad_reports]
    report = audit_catalog(bsp, wads)
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
