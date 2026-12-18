"""Create reproducible comparison artifacts; input files are never modified."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
from PIL import Image, ImageChops, ImageEnhance, ImageStat

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def compare(source: Path, derivative: Path, output: Path) -> dict:
    original = Image.open(source).convert("RGB")
    updated = Image.open(derivative).convert("RGB")
    aligned = updated.resize(original.size, Image.Resampling.LANCZOS)
    diff = ImageChops.difference(original, aligned)
    mean, rms = ImageStat.Stat(diff).mean, ImageStat.Stat(diff).rms
    output.mkdir(parents=True, exist_ok=True)
    Image.blend(original, aligned, 0.5).save(output / "overlay.png")
    ImageEnhance.Contrast(diff).enhance(4.0).save(output / "difference-amplified.png")
    original.save(output / "source-reference.png")
    aligned.save(output / "derivative-aligned.png")
    result = {
        "source": str(source), "derivative": str(derivative),
        "source_sha256": sha256(source), "derivative_sha256": sha256(derivative),
        "source_dimensions": list(original.size), "derivative_dimensions": list(updated.size),
        "comparison_dimensions": list(original.size),
        "derivative_resized_for_comparison": updated.size != original.size,
        "mean_absolute_rgb_difference": [round(x, 4) for x in mean],
        "root_mean_square_rgb_difference": [round(x, 4) for x in rms],
        "artifacts": ["overlay.png", "difference-amplified.png", "source-reference.png", "derivative-aligned.png"],
        "warning": "Metrics are diagnostic only. They do not prove landmark preservation; review the overlay and annotated landmarks."
    }
    (output / "comparison.json").write_text(json.dumps(result, indent=2) + "\\n", encoding="utf-8")
    return result

def main() -> int:
    parser = argparse.ArgumentParser(description="Compare an original texture with its derivative.")
    parser.add_argument("source", type=Path)
    parser.add_argument("derivative", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.derivative, args.out), indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
