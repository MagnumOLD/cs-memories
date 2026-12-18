"""Read-only GoldSrc BSP v30 inspection for map texture dependencies.

This reader only inspects headers, texture slots, texinfo, faces, and entity WAD references.
"""
from __future__ import annotations
import argparse, json, re, struct
from collections import Counter
from pathlib import Path

HEADER = struct.Struct("<i")
LUMP = struct.Struct("<ii")
TEXINFO = struct.Struct("<8fii")
FACE = struct.Struct("<HHiHH4si")
MIPTEX = struct.Struct("<16sII4I")
LUMP_COUNT = 15
LUMP_TEXTURES = 2
LUMP_ENTITIES = 0
LUMP_TEXINFO = 6
LUMP_FACES = 7

class Bsp30Error(ValueError):
    pass

def _read_lumps(data: bytes):
    header_size = 4 + LUMP_COUNT * LUMP.size
    if len(data) < header_size:
        raise Bsp30Error("BSP file is shorter than its header")
    version = HEADER.unpack_from(data)[0]
    if version != 30:
        raise Bsp30Error(f"Expected GoldSrc BSP version 30, got {version}")
    lumps = []
    for index in range(LUMP_COUNT):
        offset, length = LUMP.unpack_from(data, 4 + index * LUMP.size)
        if offset < header_size or length < 0 or offset + length > len(data):
            if length == 0 and offset == 0:
                lumps.append(b"")
                continue
            raise Bsp30Error(f"Lump {index} has an invalid range")
        lumps.append(data[offset:offset + length])
    return lumps

def _entity_wads(blob: bytes) -> list[str]:
    text = blob.split(b"\0", 1)[0].decode("latin-1", errors="replace")
    world = re.search(r"\{([^}]*)\}", text, flags=re.S)
    if not world:
        return []
    match = re.search(r'"wad"\s+"([^"]*)"', world.group(1), flags=re.I)
    if not match:
        return []
    return [item.strip() for item in match.group(1).split(";") if item.strip()]

def inspect_bsp(path: Path) -> dict:
    data = path.read_bytes()
    lumps = _read_lumps(data)
    texture_lump = lumps[LUMP_TEXTURES]
    if len(texture_lump) < 4:
        raise Bsp30Error("Texture lump is missing its count")
    count = struct.unpack_from("<i", texture_lump)[0]
    if count < 0 or count > 1_000_000 or 4 + count * 4 > len(texture_lump):
        raise Bsp30Error("Texture directory is invalid")
    texture_entries = []
    for index in range(count):
        offset = struct.unpack_from("<i", texture_lump, 4 + index * 4)[0]
        if offset == -1:
            texture_entries.append({"index": index, "embedded": False, "name": None, "width": None, "height": None})
            continue
        if offset < 4 + count * 4 or offset + MIPTEX.size > len(texture_lump):
            raise Bsp30Error(f"Texture {index} points outside the texture lump")
        raw_name, width, height, *_ = MIPTEX.unpack_from(texture_lump, offset)
        name = raw_name.split(b"\0", 1)[0].decode("ascii", errors="replace")
        if width <= 0 or height <= 0 or width > 16384 or height > 16384:
            raise Bsp30Error(f"Texture {index} has invalid dimensions")
        texture_entries.append({"index": index, "embedded": True, "name": name, "width": width, "height": height})

    texinfo_lump = lumps[LUMP_TEXINFO]
    faces_lump = lumps[LUMP_FACES]
    if len(texinfo_lump) % TEXINFO.size:
        raise Bsp30Error("Texinfo lump size is not a multiple of 40 bytes")
    if len(faces_lump) % FACE.size:
        raise Bsp30Error("Face lump size is not a multiple of 20 bytes")
    texinfos = [TEXINFO.unpack_from(texinfo_lump, pos) for pos in range(0, len(texinfo_lump), TEXINFO.size)]
    usage = Counter()
    unresolved = 0
    for pos in range(0, len(faces_lump), FACE.size):
        face = FACE.unpack_from(faces_lump, pos)
        texinfo_index = face[4]
        if texinfo_index >= len(texinfos):
            raise Bsp30Error(f"Face references missing texinfo {texinfo_index}")
        miptex_index = texinfos[texinfo_index][8]
        if miptex_index < 0 or miptex_index >= len(texture_entries):
            raise Bsp30Error(f"Texinfo references missing miptex {miptex_index}")
        name = texture_entries[miptex_index]["name"]
        if name is None:
            unresolved += 1
        else:
            usage[name] += 1
    for entry in texture_entries:
        if entry["name"] is not None:
            entry["face_reference_count"] = usage.get(entry["name"], 0)
    return {
        "source": path.name,
        "source_bytes": len(data),
        "bsp_version": 30,
        "texture_count": count,
        "embedded_texture_count": sum(1 for x in texture_entries if x["embedded"]),
        "external_texture_slots": sum(1 for x in texture_entries if not x["embedded"]),
        "unresolved_external_face_references": unresolved,
        "textures": texture_entries,
        "texture_usage": [{"name": name, "face_reference_count": n} for name, n in sorted(usage.items())],
        "required_wad_archives": _entity_wads(lumps[LUMP_ENTITIES]),
        "note": "Read-only structural inspection. No BSP data was changed."
    }

def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect GoldSrc BSP v30 texture slots and WAD dependencies.")
    parser.add_argument("bsp", type=Path)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    result = inspect_bsp(args.bsp)
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    print(rendered)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(rendered + "\\n", encoding="utf-8")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
