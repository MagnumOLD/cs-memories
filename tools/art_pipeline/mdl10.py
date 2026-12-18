"""Read-only GoldSrc studio model (MDL v10) inspector and indexed texture exporter."""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

HEADER_SIZE = 244
TEXTURE_RECORD = struct.Struct("<64siiii")
MAX_TEXTURES = 4096
MAX_DIMENSION = 16384


class MdlError(ValueError):
    pass


def inspect_mdl(path: Path, output_dir: Path | None = None) -> dict:
    data = path.read_bytes()
    if len(data) < HEADER_SIZE:
        raise MdlError("MDL file is shorter than the studio header")
    ident, version = struct.unpack_from("<4si", data, 0)
    if ident != b"IDST" or version != 10:
        raise MdlError(f"Expected GoldSrc studio model IDST v10, got {ident!r} v{version}")
    model_name = data[8:72].split(b"\\0", 1)[0].decode("latin-1", errors="replace")
    declared_length = struct.unpack_from("<i", data, 72)[0]
    if declared_length < HEADER_SIZE or declared_length > len(data):
        raise MdlError("MDL declared length is outside the file")
    num_textures, texture_index, texture_data_index = struct.unpack_from("<3i", data, 180)
    if num_textures < 0 or num_textures > MAX_TEXTURES:
        raise MdlError("MDL texture count is invalid")
    if texture_index < HEADER_SIZE or texture_index + num_textures * TEXTURE_RECORD.size > declared_length:
        if num_textures:
            raise MdlError("MDL texture table points outside the file")
    textures = []
    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
    for i in range(num_textures):
        raw_name, flags, width, height, pixel_offset = TEXTURE_RECORD.unpack_from(
            data, texture_index + i * TEXTURE_RECORD.size)
        name = raw_name.split(b"\\0", 1)[0].decode("latin-1", errors="replace")
        if width <= 0 or height <= 0 or width > MAX_DIMENSION or height > MAX_DIMENSION:
            raise MdlError(f"Texture {i} has invalid dimensions")
        pixel_count = width * height
        entry = {"index": i, "name": name, "flags": flags, "width": width, "height": height,
                 "storage": "external" if pixel_offset == 0 else "embedded"}
        if pixel_offset:
            pixel_start = pixel_offset
            pixel_end = pixel_start + pixel_count
            if pixel_start < HEADER_SIZE or pixel_end + 2 > declared_length:
                raise MdlError(f"Texture {i} pixel data points outside the model")
            palette_count = struct.unpack_from("<H", data, pixel_end)[0]
            palette_start = pixel_end + 2
            palette_end = palette_start + palette_count * 3
            if palette_count != 256 or palette_end > declared_length:
                raise MdlError(f"Texture {i} has an invalid or incomplete 256-color palette")
            entry["palette_colors"] = palette_count
            if output_dir is not None:
                try:
                    from PIL import Image
                except ImportError as exc:
                    raise MdlError("Pillow is required to export MDL textures") from exc
                image = Image.frombytes("P", (width, height), data[pixel_start:pixel_end])
                image.putpalette(list(data[palette_start:palette_end]))
                safe_name = "".join(c if c.isalnum() or c in "_-" else "_" for c in name).strip("_") or f"texture_{i:04d}"
                output = output_dir / f"{i:04d}_{safe_name}.png"
                image.save(output)
                entry["exported_file"] = output.name
        textures.append(entry)
    return {
        "source": path.name, "source_bytes": len(data), "declared_length": declared_length,
        "studio_id": ident.decode("ascii"), "studio_version": version, "model_name": model_name,
        "texture_count": num_textures, "textures": textures,
        "external_texture_count": sum(t["storage"] == "external" for t in textures),
        "embedded_texture_count": sum(t["storage"] == "embedded" for t in textures),
        "note": "Read-only MDL v10 inspection. Embedded indexed textures are exported without changing source bytes."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect GoldSrc MDL v10 and optionally export embedded textures.")
    parser.add_argument("mdl", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    result = inspect_mdl(args.mdl, args.out)
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    print(rendered)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(rendered + "\\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
