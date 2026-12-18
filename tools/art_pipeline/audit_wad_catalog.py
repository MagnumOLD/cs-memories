"""Reconcile GoldSrc BSP external texture slots against extracted WAD3 catalogs."""
from __future__ import annotations

import argparse
import json
import math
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
    usage_geometry = {}
    external_by_index = {entry.get("index"): entry for entry in external}
    for face in bsp.get("face_texture_mappings", []):
        texture_index = face.get("miptex_index")
        if texture_index not in external_by_index:
            continue
        aggregate = usage_geometry.setdefault(texture_index, {
            "face_indices": [], "total_polygon_area": 0.0,
            "world_min": [math.inf, math.inf, math.inf],
            "world_max": [-math.inf, -math.inf, -math.inf],
            "uv_min": [math.inf, math.inf], "uv_max": [-math.inf, -math.inf],
        })
        aggregate["face_indices"].append(int(face.get("face_index", -1)))
        area = face.get("polygon_area")
        if isinstance(area, (int, float)) and math.isfinite(area) and area > 0:
            aggregate["total_polygon_area"] += float(area)
        for vertex in face.get("vertices", []):
            position, uv = vertex.get("position"), vertex.get("uv_wrapped")
            if isinstance(position, list) and len(position) == 3:
                for axis, value in enumerate(position):
                    if isinstance(value, (int, float)) and math.isfinite(value):
                        aggregate["world_min"][axis] = min(aggregate["world_min"][axis], float(value))
                        aggregate["world_max"][axis] = max(aggregate["world_max"][axis], float(value))
            if isinstance(uv, list) and len(uv) == 2:
                for axis, value in enumerate(uv):
                    if isinstance(value, (int, float)) and math.isfinite(value):
                        aggregate["uv_min"][axis] = min(aggregate["uv_min"][axis], float(value))
                        aggregate["uv_max"][axis] = max(aggregate["uv_max"][axis], float(value))

    texture_usage = []
    usage_consistency_errors = []
    has_face_mappings = isinstance(bsp.get("face_texture_mappings"), list)
    for entry in external:
        texture_name = entry.get("name")
        normalized_name = str(texture_name).casefold() if texture_name else None
        sources_for_name = wad_by_name.get(normalized_name, []) if normalized_name else []
        geometry = usage_geometry.get(entry.get("index"), {})
        mapped_face_count = len(geometry.get("face_indices", [])) if has_face_mappings else None
        declared_face_count = max(0, int(entry.get("face_reference_count", 0) or 0))
        mapping_count_matches = mapped_face_count == declared_face_count if mapped_face_count is not None else None
        if mapping_count_matches is False:
            usage_consistency_errors.append({
                "texture_index": entry.get("index"), "name": texture_name,
                "declared_face_count": declared_face_count, "mapped_face_count": mapped_face_count,
            })
        world_min, world_max = geometry.get("world_min"), geometry.get("world_max")
        uv_min, uv_max = geometry.get("uv_min"), geometry.get("uv_max")
        has_geometry = mapped_face_count is not None and mapped_face_count > 0
        texture_usage.append({
            "texture_index": entry.get("index"),
            "name": texture_name,
            "width": entry.get("width"),
            "height": entry.get("height"),
            "face_reference_count": declared_face_count,
            "face_mapping_count": mapped_face_count,
            "face_mapping_count_matches": mapping_count_matches,
            "total_polygon_area": geometry.get("total_polygon_area", 0.0) if has_geometry else None,
            "world_bounds": {"min": world_min, "max": world_max} if has_geometry and all(math.isfinite(v) for v in world_min + world_max) else None,
            "uv_wrapped_bounds": {"min": uv_min, "max": uv_max} if has_geometry and all(math.isfinite(v) for v in uv_min + uv_max) else None,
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
        "texture_usage_consistency_errors": usage_consistency_errors,
        "unresolved_external_face_references": unresolved_external_face_references,
        "status": "complete" if not missing and not unnamed_external_slots and not dimension_conflicts and not usage_consistency_errors else "incomplete",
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
