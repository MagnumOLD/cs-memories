"""Render a labeled review sheet from extracted WAD texture PNGs."""
from __future__ import annotations

import argparse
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
                         columns: int = 4, cell_width: int = 240, cell_height: int = 210) -> dict:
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
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or not isinstance(entry.get("output"), str):
            raise ValueError(f"Malformed texture entry at index {index}")
        path = _safe_path(extraction_root, f"{source_stem}/{entry['output']}")
        if not path.is_file():
            path = _safe_path(extraction_root, entry["output"])
        if not path.is_file():
            raise FileNotFoundError(f"Missing extracted texture: {entry['output']}")
        with Image.open(path) as opened:
            opened.load()
            texture = opened.convert("RGBA")
        texture.thumbnail((cell_width - 20, cell_height - 54), Image.Resampling.LANCZOS)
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
        sheet.paste(checker.convert("RGB"), (preview_x, preview_y))
        name = str(entry.get("name", "<unnamed>"))
        dimensions = f"{entry.get('width', texture.width)}x{entry.get('height', texture.height)}"
        draw.text((x0 + 6, y0 + cell_height - 40), name[:32], fill=(245, 245, 245), font=font)
        draw.text((x0 + 6, y0 + cell_height - 23), f"{dimensions}  WAD #{entry.get('index', index)}",
                  fill=(185, 185, 185), font=font)
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)
    return {"texture_count": len(entries), "columns": columns, "rows": rows,
            "width": sheet.width, "height": sheet.height, "output": str(output)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a visual contact sheet for extracted WAD textures.")
    parser.add_argument("report", type=Path)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--columns", type=int, default=4)
    parser.add_argument("--cell-width", type=int, default=240)
    parser.add_argument("--cell-height", type=int, default=210)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(render_contact_sheet(args.report, args.root, args.out,
        columns=args.columns, cell_width=args.cell_width, cell_height=args.cell_height), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
