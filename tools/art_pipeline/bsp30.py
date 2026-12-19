"""Read-only GoldSrc BSP v30 inspection, including face-to-texture UV correspondence."""
from __future__ import annotations
import argparse, json, math, re, struct
from collections import Counter
import hashlib
from pathlib import Path

LUMP = struct.Struct("<ii")
TEXINFO = struct.Struct("<8fii")
FACE = struct.Struct("<HHiHH4si")
MIPTEX = struct.Struct("<16sII4I")
VERTEX = struct.Struct("<3f")
EDGE = struct.Struct("<HH")
I32 = struct.Struct("<i")
LUMP_COUNT = 15
MAX_RECORDS = 2_000_000
LUMP_ENTITIES, LUMP_PLANES, LUMP_TEXTURES, LUMP_VERTICES = 0, 1, 2, 3
LUMP_VISIBILITY, LUMP_NODES = 4, 5
LUMP_TEXINFO, LUMP_FACES, LUMP_CLIPNODES, LUMP_LEAVES = 6, 7, 9, 10
LUMP_MARKSURFACES, LUMP_EDGES, LUMP_SURFEDGES, LUMP_MODELS = 11, 12, 13, 14
PLANE = struct.Struct("<4fi")
NODE = struct.Struct("<i2h6h2H")
CLIPNODE = struct.Struct("<i2h")
LEAF = struct.Struct("<ii6h2H4B")
U16 = struct.Struct("<H")
DMODEL = struct.Struct("<9f7i")

class Bsp30Error(ValueError):
    pass

def _read_lumps(data: bytes):
    header_size = 4 + LUMP_COUNT * LUMP.size
    if len(data) < header_size:
        raise Bsp30Error("BSP file is shorter than its header")
    version = struct.unpack_from("<i", data)[0]
    if version != 30:
        raise Bsp30Error(f"Expected GoldSrc BSP version 30, got {version}")
    lumps = []
    for index in range(LUMP_COUNT):
        offset, length = LUMP.unpack_from(data, 4 + index * LUMP.size)
        if length == 0 and offset == 0:
            lumps.append(b"")
            continue
        if offset < header_size or length < 0 or offset + length > len(data):
            raise Bsp30Error(f"Lump {index} has an invalid range")
        lumps.append(data[offset:offset + length])
    return lumps

def _parse_entities(blob: bytes) -> list[dict[str, str]]:
    text = blob.split(b"\0", 1)[0].decode("latin-1", errors="replace")
    entities = []
    for block in re.findall(r"\{([^}]*)\}", text, flags=re.S):
        pairs = re.findall(r'"([^"]*)"\s*"([^"]*)"', block)
        if pairs:
            entities.append(dict(pairs))
    return entities


def _entity_wads(blob: bytes) -> list[str]:
    text = blob.split(b"\0", 1)[0].decode("latin-1", errors="replace")
    world = re.search(r"\{([^}]*)\}", text, flags=re.S)
    if not world:
        return []
    match = re.search(r'"wad"\s+"([^"]*)"', world.group(1), flags=re.I)
    return [x.strip() for x in match.group(1).split(";") if x.strip()] if match else []

def _records(blob: bytes, record: struct.Struct, label: str):
    if len(blob) % record.size:
        raise Bsp30Error(f"{label} lump size is not a multiple of {record.size} bytes")
    count = len(blob) // record.size
    if count > MAX_RECORDS:
        raise Bsp30Error(f"{label} lump exceeds the safety record limit")
    return [record.unpack_from(blob, pos) for pos in range(0, len(blob), record.size)]

def _point_contents(root: int, point: list[float], planes: list[tuple], clipnodes: list[tuple]) -> int:
    """Return GoldSrc contents at a point using an expanded collision hull."""
    node = root
    steps = 0
    while node >= 0:
        if node >= len(clipnodes):
            raise Bsp30Error(f"point trace references out-of-range clipnode {node}")
        plane_index, child0, child1 = clipnodes[node]
        plane = planes[plane_index]
        distance = sum(plane[axis] * point[axis] for axis in range(3)) - plane[3]
        node = child0 if distance >= 0 else child1
        steps += 1
        if steps > len(clipnodes):
            raise Bsp30Error("point trace exceeded clipnode count; collision tree may contain a cycle")
    return node


def _walk_bsp_tree(root: int, records: list[tuple], label: str) -> tuple[set[int], Counter, int]:
    if root < 0:
        return set(), Counter({root: 1}), 0
    visited: set[int] = set()
    terminal_contents: Counter = Counter()
    state: dict[int, int] = {}
    max_depth = 0
    stack = [(root, 1, False)]
    while stack:
        index, depth, leaving = stack.pop()
        if leaving:
            state[index] = 2
            continue
        if index < 0 or index >= len(records):
            raise Bsp30Error(f"{label} references out-of-range node {index}")
        color = state.get(index, 0)
        if color == 1:
            raise Bsp30Error(f"{label} contains a cycle at node {index}")
        if color == 2:
            continue
        state[index] = 1
        visited.add(index)
        max_depth = max(max_depth, depth)
        stack.append((index, depth, True))
        for child in reversed(records[index][1:3]):
            if child < 0:
                terminal_contents[child] += 1
            else:
                if child >= len(records):
                    raise Bsp30Error(f"{label} child {child} is outside the node lump")
                if state.get(child) == 1:
                    raise Bsp30Error(f"{label} contains a cycle from node {index} to {child}")
                if state.get(child) != 2:
                    stack.append((child, depth + 1, False))
    return visited, terminal_contents, max_depth

def inspect_bsp(path: Path) -> dict:
    data = path.read_bytes()
    lumps = _read_lumps(data)
    texture_lump = lumps[LUMP_TEXTURES]
    if len(texture_lump) < 4:
        raise Bsp30Error("Texture lump is missing its count")
    count = struct.unpack_from("<i", texture_lump)[0]
    if count < 0 or count > MAX_RECORDS or 4 + count * 4 > len(texture_lump):
        raise Bsp30Error("Texture directory is invalid")
    texture_entries = []
    for index in range(count):
        offset = struct.unpack_from("<i", texture_lump, 4 + index * 4)[0]
        if offset == -1:
            texture_entries.append({"index": index, "embedded": False, "name": None, "width": None, "height": None})
            continue
        if offset < 4 + count * 4 or offset + MIPTEX.size > len(texture_lump):
            raise Bsp30Error(f"Texture {index} points outside the texture lump")
        raw_name, width, height, *mip_offsets = MIPTEX.unpack_from(texture_lump, offset)
        name = raw_name.split(b"\0", 1)[0].decode("ascii", errors="replace")
        if width <= 0 or height <= 0 or width > 16384 or height > 16384:
            raise Bsp30Error(f"Texture {index} has invalid dimensions")
        has_mip_data = any(mip_offsets)
        if has_mip_data:
            if any(value == 0 for value in mip_offsets):
                raise Bsp30Error(f"Texture {index} has an incomplete mip chain")
            for level, mip_offset in enumerate(mip_offsets):
                mip_width, mip_height = max(1, width >> level), max(1, height >> level)
                if mip_offset < MIPTEX.size or offset + mip_offset + mip_width * mip_height > len(texture_lump):
                    raise Bsp30Error(f"Texture {index} mip level {level} points outside the texture lump")
        texture_entries.append({
            "index": index, "embedded": has_mip_data, "external": not has_mip_data,
            "storage": "embedded_bsp" if has_mip_data else "external_wad",
            "name": name, "width": width, "height": height, "mip_offsets": mip_offsets,
        })

    faces = _records(lumps[LUMP_FACES], FACE, "Face")
    planes = _records(lumps[LUMP_PLANES], PLANE, "Plane")
    nodes = _records(lumps[LUMP_NODES], NODE, "Node")
    clipnodes = _records(lumps[LUMP_CLIPNODES], CLIPNODE, "Clipnode")
    leaves = _records(lumps[LUMP_LEAVES], LEAF, "Leaf")
    marksurfaces = [item[0] for item in _records(lumps[LUMP_MARKSURFACES], U16, "Marksurface")]
    visibility = lumps[LUMP_VISIBILITY]

    for index, plane in enumerate(planes):
        if not all(math.isfinite(value) for value in plane[:4]):
            raise Bsp30Error(f"Plane {index} contains non-finite values")
        if sum(value * value for value in plane[:3]) <= 1e-12:
            raise Bsp30Error(f"Plane {index} has a zero normal")

    for index, node in enumerate(nodes):
        plane_index, child0, child1 = node[:3]
        if plane_index < 0 or plane_index >= len(planes):
            raise Bsp30Error(f"Node {index} references missing plane {plane_index}")
        mins, maxs = node[3:6], node[6:9]
        if any(mins[axis] > maxs[axis] for axis in range(3)):
            raise Bsp30Error(f"Node {index} has inverted bounds")
        first_face, face_count = node[9:11]
        if first_face + face_count > len(faces):
            raise Bsp30Error(f"Node {index} has an invalid face range")
        for child in (child0, child1):
            if child >= 0 and child >= len(nodes):
                raise Bsp30Error(f"Node {index} references missing child node {child}")
            if child < 0 and (-child - 1) >= len(leaves):
                raise Bsp30Error(f"Node {index} references missing leaf {-child - 1}")

    for index, clipnode in enumerate(clipnodes):
        plane_index, child0, child1 = clipnode
        if plane_index < 0 or plane_index >= len(planes):
            raise Bsp30Error(f"Clipnode {index} references missing plane {plane_index}")
        for child in (child0, child1):
            if child >= 0 and child >= len(clipnodes):
                raise Bsp30Error(f"Clipnode {index} references missing child clipnode {child}")

    for index, leaf in enumerate(leaves):
        visofs = leaf[1]
        if visofs < -1 or (visofs >= 0 and visofs >= len(visibility)):
            raise Bsp30Error(f"Leaf {index} has an invalid visibility offset {visofs}")
        mins, maxs = leaf[2:5], leaf[5:8]
        if any(mins[axis] > maxs[axis] for axis in range(3)):
            raise Bsp30Error(f"Leaf {index} has inverted bounds")
        first_marksurface, marksurface_count = leaf[8:10]
        if first_marksurface + marksurface_count > len(marksurfaces):
            raise Bsp30Error(f"Leaf {index} has an invalid marksurface range")

    texinfos = _records(lumps[LUMP_TEXINFO], TEXINFO, "Texinfo")
    for index, info in enumerate(texinfos):
        if not all(math.isfinite(value) for value in info[:8]):
            raise Bsp30Error(f"Texinfo {index} contains non-finite texture vectors")
    vertices = _records(lumps[LUMP_VERTICES], VERTEX, "Vertex")
    for index, vertex in enumerate(vertices):
        if not all(math.isfinite(value) for value in vertex):
            raise Bsp30Error(f"Vertex {index} contains non-finite coordinates")
    edges = _records(lumps[LUMP_EDGES], EDGE, "Edge")
    surfedges = [x[0] for x in _records(lumps[LUMP_SURFEDGES], I32, "Surfedge")]
    usage, external_face_references, mappings = Counter(), 0, []
    entities = _parse_entities(lumps[LUMP_ENTITIES])
    models = _records(lumps[LUMP_MODELS], DMODEL, "Model")
    model_records = []
    for model_index, model in enumerate(models):
        mins, maxs, origin = model[:3], model[3:6], model[6:9]
        if not all(math.isfinite(value) for value in (*mins, *maxs, *origin)):
            raise Bsp30Error(f"Model {model_index} contains non-finite bounds or origin")
        if any(mins[axis] > maxs[axis] for axis in range(3)):
            raise Bsp30Error(f"Model {model_index} has inverted bounds")
        first_face, face_count = model[14], model[15]
        if first_face < 0 or face_count < 0 or first_face + face_count > len(faces):
            raise Bsp30Error(f"Model {model_index} has an invalid face range")
        model_records.append({"model_index": model_index, "bounds_min": list(mins),
                              "bounds_max": list(maxs), "origin": list(origin),
                              "first_face": first_face, "face_count": face_count})
    entity_counts = Counter(entity.get("classname", "<unnamed>") for entity in entities)
    for model_index, model in enumerate(models):
        headnodes = model[9:13]
        for hull, root in enumerate(headnodes):
            limit = len(nodes) if hull == 0 else len(clipnodes)
            if root >= 0 and root >= limit:
                raise Bsp30Error(f"Model {model_index} hull {hull} references missing node {root}")
            if hull == 0 and root < 0 and (-root - 1) >= len(leaves):
                raise Bsp30Error(f"Model {model_index} hull 0 references missing leaf {-root - 1}")

    hull_summaries = []
    for hull in range(4):
        roots = [model[9 + hull] for model in models]
        tree_records = nodes if hull == 0 else clipnodes
        label = "render node tree" if hull == 0 else f"collision hull {hull}"
        reachable: set[int] = set()
        contents: Counter = Counter()
        maximum_depth = 0
        for root in roots:
            visited, terminal, depth = _walk_bsp_tree(root, tree_records, label)
            reachable.update(visited)
            contents.update(terminal)
            maximum_depth = max(maximum_depth, depth)
        hull_summaries.append({
            "hull": hull,
            "root_count": len(roots),
            "reachable_node_count": len(reachable),
            "terminal_leaf_or_contents_counts": dict(sorted(contents.items())),
            "maximum_tree_depth": maximum_depth,
        })
    collision_plane_indices = sorted({item[0] for item in clipnodes})
    collision_plane_blob = b"".join(PLANE.pack(*planes[index]) for index in collision_plane_indices)
    collision_summary = {
        "plane_count": len(planes),
        "render_node_count": len(nodes),
        "clipnode_count": len(clipnodes),
        "leaf_count": len(leaves),
        "marksurface_count": len(marksurfaces),
        "visibility_bytes": len(visibility),
        "clipnode_lump_sha256": hashlib.sha256(lumps[LUMP_CLIPNODES]).hexdigest(),
        "collision_plane_index_count": len(collision_plane_indices),
        "collision_plane_indices": collision_plane_indices,
        "collision_plane_records_sha256": hashlib.sha256(collision_plane_blob).hexdigest(),
        "model_hull_headnodes": [
            {"model_index": index, "headnodes": list(model[9:13])}
            for index, model in enumerate(models)
        ],
        "hulls": hull_summaries,
    }
    player_spawns, bomb_targets, buy_zones = [], [], []
    for entity in entities:
        classname = entity.get("classname", "")
        if classname in ("info_player_start", "info_player_deathmatch"):
            try:
                origin = [float(value) for value in entity.get("origin", "").split()]
                if len(origin) == 3 and all(math.isfinite(value) for value in origin):
                    player_spawns.append({"classname": classname, "origin": origin})
            except ValueError:
                pass
        if classname in ("func_bomb_target", "info_bomb_target", "func_buyzone"):
            record = {"classname": classname, "model": entity.get("model")}
            model_ref = entity.get("model", "")
            if model_ref.startswith("*") and model_ref[1:].isdigit():
                model_index = int(model_ref[1:])
                if model_index < len(model_records):
                    record["brush_model"] = model_records[model_index]
            try:
                origin = [float(value) for value in entity.get("origin", "").split()]
                if len(origin) == 3 and all(math.isfinite(value) for value in origin):
                    record["origin"] = origin
            except ValueError:
                pass
            if classname == "func_buyzone":
                buy_zones.append(record)
            else:
                bomb_targets.append(record)

    spawn_collision_records = []
    spawn_contents_by_hull: dict[str, Counter] = {"1": Counter(), "2": Counter(), "3": Counter()}
    solid_spawn_count_by_hull = {"1": 0, "2": 0, "3": 0}
    if models:
        world_model = models[0]
        for spawn in player_spawns:
            contents_by_hull = {}
            for hull in (1, 2, 3):
                contents = _point_contents(world_model[9 + hull], spawn["origin"], planes, clipnodes)
                contents_by_hull[str(hull)] = contents
                spawn_contents_by_hull[str(hull)][contents] += 1
                if contents == -2:
                    solid_spawn_count_by_hull[str(hull)] += 1
            spawn_collision_records.append({
                "classname": spawn["classname"],
                "origin": spawn["origin"],
                "hull_contents": contents_by_hull,
            })
    spawn_collision_audit = {
        "tested_spawn_count": len(spawn_collision_records),
        "hulls_tested": [1, 2, 3],
        "solid_spawn_count_by_hull": solid_spawn_count_by_hull,
        "contents_counts_by_hull": {
            hull: dict(sorted(counts.items()))
            for hull, counts in spawn_contents_by_hull.items()
        },
        "spawns": spawn_collision_records,
        "note": "Point-in-expanded-clip-hull test at the BSP spawn entity origin; hull 1/2/3 results are static diagnostics, not a substitute for in-game spawn and movement tests.",
    }

    for index, face_index in enumerate(marksurfaces):
        if face_index >= len(faces):
            raise Bsp30Error(f"Marksurface {index} references missing face {face_index}")

    for face_index, face in enumerate(faces):
        plane_index, side, first_edge, edge_count, texinfo_index = face[:5]
        if plane_index >= len(planes):
            raise Bsp30Error(f"Face {face_index} references missing plane {plane_index}")
        if texinfo_index >= len(texinfos):
            raise Bsp30Error(f"Face {face_index} references missing texinfo {texinfo_index}")
        if first_edge < 0 or edge_count < 0 or first_edge + edge_count > len(surfedges):
            raise Bsp30Error(f"Face {face_index} has an invalid surfedge range")
        info = texinfos[texinfo_index]
        miptex_index, tex_flags = info[8], info[9]
        if miptex_index < 0 or miptex_index >= len(texture_entries):
            raise Bsp30Error(f"Texinfo references missing miptex {miptex_index}")
        texture = texture_entries[miptex_index]
        if not texture["embedded"]:
            external_face_references += 1
        if texture["name"] is not None:
            usage[texture["name"]] += 1

        polygon = []
        for surfedge in surfedges[first_edge:first_edge + edge_count]:
            edge_index = abs(surfedge)
            if edge_index >= len(edges):
                raise Bsp30Error(f"Face {face_index} references missing edge {edge_index}")
            edge = edges[edge_index]
            vertex_index = edge[0] if surfedge >= 0 else edge[1]
            if vertex_index >= len(vertices):
                raise Bsp30Error(f"Edge {edge_index} references missing vertex {vertex_index}")
            xyz = vertices[vertex_index]
            s = sum(info[i] * xyz[i] for i in range(3)) + info[3]
            t = sum(info[i + 4] * xyz[i] for i in range(3)) + info[7]
            item = {"vertex_index": vertex_index, "position": [round(v, 6) for v in xyz],
                    "texture_s": round(s, 6), "texture_t": round(t, 6)}
            if texture["width"] and texture["height"]:
                item["texture_pixel_wrapped"] = [round(s % texture["width"], 6), round(t % texture["height"], 6)]
                item["uv_wrapped"] = [round((s % texture["width"]) / texture["width"], 8),
                                      round((t % texture["height"]) / texture["height"], 8)]
            polygon.append(item)

        if polygon and texture["width"] and texture["height"]:
            sv, tv = [p["texture_s"] for p in polygon], [p["texture_t"] for p in polygon]
            mins = [math.floor(min(sv) / 16) * 16, math.floor(min(tv) / 16) * 16]
            extents = [math.ceil(max(sv) / 16) * 16 - mins[0], math.ceil(max(tv) / 16) * 16 - mins[1]]
        else:
            mins, extents = None, None
        area = 0.0
        centroid = None
        if len(polygon) >= 3:
            points = [item["position"] for item in polygon]
            cross_sum = [0.0, 0.0, 0.0]
            for i, point in enumerate(points):
                nxt = points[(i + 1) % len(points)]
                cross_sum[0] += point[1] * nxt[2] - point[2] * nxt[1]
                cross_sum[1] += point[2] * nxt[0] - point[0] * nxt[2]
                cross_sum[2] += point[0] * nxt[1] - point[1] * nxt[0]
            area = 0.5 * math.sqrt(sum(value * value for value in cross_sum))
            centroid = [round(sum(point[axis] for point in points) / len(points), 6) for axis in range(3)]
        mappings.append({"face_index": face_index, "plane_index": plane_index, "side": side,
                         "texinfo_index": texinfo_index, "miptex_index": miptex_index,
                         "texture_name": texture["name"], "texture_flags": tex_flags,
                         "texture_mins_16": mins, "texture_extents_16": extents,
                         "polygon_area": round(area, 6), "polygon_vertex_average": centroid,
                         "vertices": polygon})

    all_positions = [item["position"] for mapping in mappings for item in mapping["vertices"]]
    world_bounds = None
    if all_positions:
        world_bounds = {
            "min": [round(min(point[axis] for point in all_positions), 6) for axis in range(3)],
            "max": [round(max(point[axis] for point in all_positions), 6) for axis in range(3)],
        }
    for entry in texture_entries:
        if entry["name"] is not None:
            entry["face_reference_count"] = usage.get(entry["name"], 0)
    return {
        "source": path.name, "source_bytes": len(data), "source_sha256": hashlib.sha256(data).hexdigest(),
        "bsp_version": 30, "texture_count": count,
        "embedded_texture_count": sum(x["embedded"] for x in texture_entries),
        "external_texture_slots": sum(not x["embedded"] for x in texture_entries),
        "external_face_reference_count": external_face_references,
        "embedded_face_references": sum(
            1 for mapping in mappings
            if texture_entries[mapping["miptex_index"]]["embedded"]
        ),
        "external_texture_names": sorted(
            x["name"] for x in texture_entries if not x["embedded"] and x["name"] is not None
        ),
        "textures": texture_entries,
        "collision_summary": collision_summary,
        "geometry_summary": {
            "face_count": len(mappings),
            "vertex_count": len(vertices),
            "bsp_model_count": len(model_records),
            "total_face_area": round(sum(item["polygon_area"] for item in mappings), 6),
            "world_bounds_from_faces": world_bounds,
            "degenerate_face_indices": [item["face_index"] for item in mappings if item["polygon_area"] <= 1e-8],
        },
        "texture_usage": [{"name": n, "face_reference_count": c} for n, c in sorted(usage.items())],
        "face_texture_mappings": mappings, "required_wad_archives": _entity_wads(lumps[LUMP_ENTITIES]),
        "entity_summary": {"total": len(entities), "class_counts": dict(sorted(entity_counts.items())),
                           "player_spawns": player_spawns,
                           "spawn_collision_audit": spawn_collision_audit,
                           "bomb_targets": bomb_targets,
                           "buy_zones": buy_zones, "brush_model_count": len(model_records)},
        "uv_mapping_note": "UV values are derived from GoldSrc texinfo vectors and BSP vertices. Wrapped UVs are normalized by BSP-declared texture dimensions; external texture pixels are reconciled separately against WAD catalogs.",
        "note": "Read-only structural inspection. No BSP data was changed."
    }

def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect GoldSrc BSP v30 texture slots, WAD dependencies and face UV correspondence.")
    parser.add_argument("bsp", type=Path)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    result = inspect_bsp(args.bsp)
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    print(rendered)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(rendered + "\n", encoding="utf-8")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
