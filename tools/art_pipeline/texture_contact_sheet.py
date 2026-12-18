"""Render a labeled review sheet from extracted WAD texture PNGs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _safe_path(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError(f"Texture path escapes extraction root: {relative!r}") from exc
    return path


def render_contact_sheet(report_path: Path, extraction_root: Path, output: Path, *,
                         columns: int = 4, cell_width: int = 240, cell_height: int = 210,
                         landmark_paths: list[Path] | None = None) -> dict:
    if columns < 1 or cell_width < 100 or cell_height < 100:
        raise ValueError("columns must be positive and cell dimensions must be at least 100 px")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    entries = report.get("exported")
    if not isinstance(entries, list):
        raise ValueError("WAD extraction report must contain an exported array")
    rows = (len(entries) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * cell_width, max(1, rows) * cell_height), (34, 34, 34))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    source_stem = Path(str(report.get("source", report_path.stem))).stem
    landmark_by_texture = {}
    for landmark_path in landmark_paths or []:
        data = json.loads(landmark_path.read_text(encoding="utf-8"))
        name = data.get("texture_name")
        if not isinstance(name, str) or name in landmark_by_texture:
            raise ValueError(f"Invalid or duplicate texture landmark manifest: {landmark_path}")
        if not isinstance(data.get("landmarks"), list):
            raise ValueError(f"Landmark manifest has no landmarks array: {landmark_path}")
        landmark_by_texture[name] = data
    landmark_count = 0
    used_landmark_textures = set()
    report_source_name = Path(str(report.get("source", ""))).name
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or not isinstance(entry.get("output"), str):
            raise ValueError(f"Malformed texture entry at index {index}")
        path = _safe_path(extraction_root, f"{source_stem}/{entry['output']}")
        if not path.is_file():
            path = _safe_path(extraction_root, entry["output"])
        if not path.is_file():
            raise FileNotFoundError(f"Missing extracted texture: {entry['output']}")
        source_bytes = path.read_bytes()
        with Image.open(path) as opened:
            opened.load()
            texture = opened.convert("RGBA")
        original_size = texture.size
        texture_landmarks = landmark_by_texture.get(str(entry.get("name", "")))
        if texture_landmarks is not None:
            if texture_landmarks.get("source_wad") and texture_landmarks["source_wad"] != report_source_name:
                raise ValueError(f"Source WAD disagrees with landmark manifest for {entry['name']}")
            used_landmark_textures.add(str(entry.get("name", "")))
            if texture_landmarks.get("source_dimensions") != [texture.width, texture.height]:
                raise ValueError(f"Source dimensions disagree with landmark manifest for {entry['name']}")
            if texture_landmarks.get("source_texture_sha256") != hashlib.sha256(source_bytes).hexdigest():
                raise ValueError(f"Source texture SHA-256 disagrees with landmark manifest for {entry['name']}")
        texture.thumbnail((cell_width - 20, cell_height - 70), Image.Resampling.LANCZOS)
        x0 = (index % columns) * cell_width
        y0 = (index // columns) * cell_height
        preview_x = x0 + (cell_width - texture.width) // 2
        preview_y = y0 + 5 + (cell_height - 54 - texture.height) // 2
        checker = Image.new("RGBA", texture.size, (96, 96, 96, 255))
        checker_draw = ImageDraw.Draw(checker)
        step = 8
        for y in range(0, texture.height, step):
            for x in range(0, texture.width, step):
                if (x // step + y // step) % 2:
                    checker_draw.rectangle((x, y, x + step - 1, y + step - 1),
                                            fill=(140, 140, 140, 255))
        checker.alpha_composite(texture)
        landmark_ids = []
        if texture_landmarks is not None:
            landmark_draw = ImageDraw.Draw(checker)
            for landmark_index, landmark in enumerate(texture_landmarks["landmarks"], start=1):
                box = landmark.get("source_uv_bbox")
                if (not isinstance(box, list) or len(box) != 4 or
                    not all(isinstance(value, (int, float)) for value in box) or
                    not (0 <= box[0] < box[2] <= 1 and 0 <= box[1] < box[3] <= 1)):
                    raise ValueError(f"Invalid source_uv_bbox in {entry['name']} landmark manifest")
                left = round(box[0] * texture.width)
                top = round(box[1] * texture.height)
                right = round(box[2] * texture.width)
                bottom = round(box[3] * texture.height)
                landmark_draw.rectangle((left, top, right, bottom), outline=(255, 60, 60, 255), width=2)
                landmark_draw.text((left + 2, top + 2), str(landmark_index), fill=(255, 255, 0, 255),
                                   stroke_width=1, stroke_fill=(0, 0, 0, 255))
                landmark_ids.append(str(landmark.get("id", landmark_index)))
                landmark_count += 1
        sheet.paste(checker.convert("RGB"), (preview_x, preview_y))
        name = str(entry.get("name", "<unnamed>"))
        dimensions = f"{entry.get('width', original_size[0])}x{entry.get('height', original_size[1])}"
        draw.text((x0 + 6, y0 + cell_height - 54), name[:32], fill=(245, 245, 245), font=font)
        draw.text((x0 + 6, y0 + cell_height - 37), f"{dimensions}  WAD #{entry.get('index', index)}",
                  fill=(185, 185, 185), font=font)
        if landmark_ids:
            draw.text((x0 + 6, y0 + cell_height - 20), f"LM: {', '.join(landmark_ids)[:30]}",
                      fill=(255, 190, 130), font=font)
    unused_manifests = set(landmark_by_texture) - used_landmark_textures
    if unused_manifests:
        raise ValueError(f"Landmark manifests have no matching source textures: {sorted(unused_manifests)}")
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)
    return {"texture_count": len(entries), "landmark_count": landmark_count,
            "columns": columns, "rows": rows, "width": sheet.width,
            "height": sheet.height, "output": str(output)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a visual contact sheet for extracted WAD textures.")
    parser.add_argument("report", type=Path)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--columns", type=int, default=4)
    parser.add_argument("--cell-width", type=int, default=240)
    parser.add_argument("--cell-height", type=int, default=210)
    parser.add_argument("--landmarks", type=Path, action="append", default=[],
                        help="UV landmark manifest; repeat for additional textures")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(render_contact_sheet(args.report, args.root, args.out,
        columns=args.columns, cell_width=args.cell_width, cell_height=args.cell_height,
        landmark_paths=args.landmarks), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
