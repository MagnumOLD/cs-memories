"""Read-only WAD3 texture inspection and extraction."""
from __future__ import annotations
import argparse, json, re, struct
from pathlib import Path
from typing import Any

WAD_HEADER = struct.Struct("<4sii")
LUMP_HEADER = struct.Struct("<iiiBBH16s")
MIPTEX_HEADER = struct.Struct("<16sII4I")

class Wad3Error(ValueError):
    pass

def _decode_name(raw: bytes) -> str:
    """Preserve the complete GoldSrc texture name, including animation markers."""
    return raw.split(b"\0", 1)[0].decode("ascii", errors="replace").strip()


def _safe_name(raw: bytes | str) -> str:
    """Create a filesystem-safe name without changing the catalog identity."""
    name = _decode_name(raw) if isinstance(raw, bytes) else raw.strip()
    if name.startswith("{"):
        suffix = re.sub(r"[^A-Za-z0-9_.-]+", "_", name[1:])
        return "{" + (suffix or "unnamed")
    name = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
    return name or "unnamed"

def read_wad3(path: Path) -> list[dict[str, Any]]:
    data = path.read_bytes()
    if len(data) < WAD_HEADER.size:
        raise Wad3Error("File is shorter than a WAD header")
    magic, count, directory = WAD_HEADER.unpack_from(data)
    if magic != b"WAD3":
        raise Wad3Error(f"Expected WAD3 signature, got {magic!r}")
    if count < 0 or count > 1_000_000:
        raise Wad3Error(f"Invalid lump count: {count}")
    if directory < WAD_HEADER.size or directory + count * LUMP_HEADER.size > len(data):
        raise Wad3Error("Lump directory is outside the archive")
    entries = []
    for index in range(count):
        pos = directory + index * LUMP_HEADER.size
        filepos, disksize, size, lump_type, compression, _pad, raw_name = LUMP_HEADER.unpack_from(data, pos)
        if filepos < 0 or disksize < 0 or size < 0 or filepos + disksize > len(data):
            raise Wad3Error(f"Lump {index} has an invalid data range")
        entries.append({"index": index, "name": _decode_name(raw_name), "offset": filepos,
                        "disk_size": disksize, "size": size, "type": lump_type,
                        "compression": compression, "_data": data[filepos:filepos + disksize]})
    return entries

def decode_miptex(blob: bytes):
    if len(blob) < MIPTEX_HEADER.size:
        raise Wad3Error("Miptex entry is shorter than its header")
    raw_name, width, height, *offsets = MIPTEX_HEADER.unpack_from(blob)
    name = _decode_name(raw_name)
    if width <= 0 or height <= 0 or width > 16384 or height > 16384:
        raise Wad3Error(f"{name}: invalid dimensions {width}x{height}")
    pixel_count = width * height
    mip0 = offsets[0]
    if mip0 <= 0 or mip0 + pixel_count > len(blob):
        raise Wad3Error(f"{name}: missing embedded mip level 0")
    mip3 = offsets[3]
    if mip3 <= 0:
        raise Wad3Error(f"{name}: missing mip level 3 offset")
    mip3_size = max(1, width >> 3) * max(1, height >> 3)
    palette_count_pos = mip3 + mip3_size
    if palette_count_pos + 2 > len(blob):
        raise Wad3Error(f"{name}: palette count is outside the lump")
    palette_count = struct.unpack_from("<H", blob, palette_count_pos)[0]
    palette_start = palette_count_pos + 2
    if palette_count < 256 or palette_start + palette_count * 3 > len(blob):
        raise Wad3Error(f"{name}: incomplete or unsupported palette ({palette_count} colors)")
    palette_bytes = blob[palette_start:palette_start + 256 * 3]
    palette = [channel for i in range(0, len(palette_bytes), 3) for channel in palette_bytes[i:i+3]]
    return name, width, height, blob[mip0:mip0 + pixel_count], palette

def extract_wad3(path: Path, output: Path) -> dict[str, Any]:
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required: install requirements-art-pipeline.txt") from exc
    entries = read_wad3(path)
    output.mkdir(parents=True, exist_ok=True)
    exported, skipped = [], []
    for entry in entries:
        if entry["type"] != 0x43 or entry["compression"] != 0:
            skipped.append({"name": entry["name"], "reason": "not an uncompressed miptex lump"})
            continue
        try:
            name, width, height, pixels, palette = decode_miptex(entry["_data"])
        except Wad3Error as exc:
            skipped.append({"name": entry["name"], "reason": str(exc)})
            continue
        image = Image.frombytes("P", (width, height), pixels)
        image.putpalette(palette)
        destination = output / f"{entry['index']:04d}_{_safe_name(name)}.png"
        image.save(destination, format="PNG", optimize=False, transparency=255 if name.startswith("{") else None)
        exported.append({"index": entry["index"], "name": name, "width": width,
                         "height": height, "output": destination.name})
    return {"source": path.name, "source_bytes": path.stat().st_size,
            "exported_count": len(exported), "exported": exported, "skipped": skipped,
            "note": "Source WAD3 was read only and was not modified."}

def main() -> int:
    parser = argparse.ArgumentParser(description="Extract embedded WAD3 textures without modifying the archive.")
    parser.add_argument("wad", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    report = extract_wad3(args.wad, args.out)
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(rendered + "\n", encoding="utf-8")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
