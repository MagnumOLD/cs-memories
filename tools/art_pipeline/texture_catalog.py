"""Build a non-destructive visual catalog for extracted GoldSrc WAD textures."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

from PIL import Image, ImageFilter


def _safe_source_path(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    base = root.resolve()
    try:
        candidate.relative_to(base)
    except ValueError as exc:
        raise ValueError(f"Texture path escapes extraction root: {relative!r}") from exc
    return candidate


def _dhash(image: Image.Image) -> str:
    # Composite alpha onto neutral gray so transparent decal padding does not
    # turn into arbitrary RGB differences between WAD palette encodings.
    rgba = image.convert("RGBA")
    background = Image.new("RGBA", rgba.size, (128, 128, 128, 255))
    background.alpha_composite(rgba)
    gray = background.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    pixels = gray.tobytes()
    value = 0
    for y in range(8):
        for x in range(8):
            value = (value << 1) | int(pixels[y * 9 + x] > pixels[y * 9 + x + 1])
    return f"{value:016x}"


def _image_metrics(path: Path) -> dict[str, Any]:
    source_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    with Image.open(path) as opened:
        opened.load()
        image = opened.convert("RGBA")
    rgba_bytes = image.tobytes()
    pixel_hash = hashlib.sha256(
        image.width.to_bytes(4, "little") + image.height.to_bytes(4, "little") + rgba_bytes
    ).hexdigest()
    alpha_hist = image.getchannel("A").histogram()
    non_opaque_pixels = sum(alpha_hist[:255])
    pixel_count = image.width * image.height
    gray = image.convert("L")
    histogram = gray.histogram()
    entropy = -sum((count / pixel_count) * math.log2(count / pixel_count)
                   for count in histogram if count)
    quantized = image.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    palette_colors = len(quantized.getcolors(maxcolors=257) or [])
    edge_map = gray.filter(ImageFilter.FIND_EDGES)
    edge_hist = edge_map.histogram()
    edge_pixels = sum(edge_hist[24:])
    return {
        "width": image.width,
        "height": image.height,
        "source_sha256": source_hash,
        "pixel_sha256": pixel_hash,
        "dhash64": _dhash(image),
        "grayscale_entropy_bits": round(entropy, 4),
        "non_opaque_pixel_fraction": round(non_opaque_pixels / pixel_count, 6),
        "quantized_rgb_color_count": palette_colors,
        "edge_density": round(edge_pixels / pixel_count, 6),
    }


def _hamming(left: str, right: str) -> int:
    return (int(left, 16) ^ int(right, 16)).bit_count()


def build_texture_catalog(report_paths: list[Path], extraction_root: Path,
                          max_hamming: int = 5) -> dict[str, Any]:
    """Catalog WAD report PNGs; perceptual matches are review candidates only."""
    if not 0 <= max_hamming <= 64:
        raise ValueError("max_hamming must be between 0 and 64")
    records: list[dict[str, Any]] = []
    for report_path in report_paths:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        source = str(report.get("source", report_path.name))
        exported = report.get("exported")
        if not isinstance(exported, list):
            raise ValueError(f"{report_path} has no exported texture list")
        for item in exported:
            if not isinstance(item, dict) or not item.get("output") or not item.get("name"):
                raise ValueError(f"Malformed texture entry in {report_path}")
            image_path = _safe_source_path(
                extraction_root, str(Path(source).stem) + "/" + str(item["output"])
            )
            if not image_path.is_file():
                image_path = _safe_source_path(extraction_root, str(item["output"]))
            if not image_path.is_file():
                raise FileNotFoundError(f"Missing extracted texture {item['output']!r} from {source}")
            metrics = _image_metrics(image_path)
            if (item.get("width"), item.get("height")) != (metrics["width"], metrics["height"]):
                raise ValueError(f"Reported dimensions disagree with PNG for {source}:{item['name']}")
            records.append({
                "source": source,
                "wad_index": item.get("index"),
                "name": str(item["name"]),
                "relative_path": image_path.relative_to(extraction_root.resolve()).as_posix(),
                **metrics,
            })

    exact_files: dict[str, list[str]] = defaultdict(list)
    exact_pixels: dict[str, list[str]] = defaultdict(list)
    for record in records:
        identity = f"{record['source']}::{record['name']}"
        exact_files[record["source_sha256"]].append(identity)
        exact_pixels[record["pixel_sha256"]].append(identity)
    exact_file_groups = [sorted(names) for names in exact_files.values() if len(names) > 1]
    exact_pixel_groups = [sorted(names) for names in exact_pixels.values() if len(names) > 1]

    near_candidates = []
    for i, left in enumerate(records):
        for right in records[i + 1:]:
            if left["pixel_sha256"] == right["pixel_sha256"]:
                continue
            ratio_left = left["width"] / left["height"]
            ratio_right = right["width"] / right["height"]
            ratio_delta = abs(math.log(ratio_left / ratio_right))
            distance = _hamming(left["dhash64"], right["dhash64"])
            if distance <= max_hamming and ratio_delta <= 0.08:
                near_candidates.append({
                    "left": f"{left['source']}::{left['name']}",
                    "right": f"{right['source']}::{right['name']}",
                    "dhash_hamming_distance": distance,
                    "aspect_ratio_delta": round(ratio_delta, 6),
                    "review_required": True,
                })
    near_candidates.sort(key=lambda pair: (
        pair["dhash_hamming_distance"], pair["left"], pair["right"]
    ))
    return {
        "schema_version": 1,
        "analysis": "metadata_and_perceptual_candidates_only_not_semantic_equivalence",
        "texture_count": len(records),
        "source_wads": sorted({record["source"] for record in records}),
        "exact_file_duplicate_groups": exact_file_groups,
        "exact_pixel_duplicate_groups": exact_pixel_groups,
        "near_duplicate_candidates": near_candidates,
        "textures": records,
        "limitations": [
            "Perceptual hash similarity is a review hint, not proof that textures are interchangeable.",
            "Graffiti, cracks, scratches, alpha masks, and other identity landmarks require human visual review.",
            "No source image is modified and no derived material maps are fabricated by this cataloger.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Catalog extracted WAD textures and find visual review candidates."
    )
    parser.add_argument("--root", type=Path, required=True,
                        help="Root containing per-WAD extraction directories")
    parser.add_argument("--report", type=Path, action="append", required=True,
                        help="WAD extraction JSON report; repeat per WAD")
    parser.add_argument("--max-hamming", type=int, default=5)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = build_texture_catalog(args.report, args.root, args.max_hamming)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        key: result[key] for key in (
            "texture_count", "source_wads", "exact_file_duplicate_groups",
            "exact_pixel_duplicate_groups", "near_duplicate_candidates"
        )
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
