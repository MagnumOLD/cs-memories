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

def _landmark_box(value, label: str):
    if not isinstance(value, list) or len(value) != 4:
        raise ValueError(f"{label} must be [u_min, v_min, u_max, v_max]")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in value):
        raise ValueError(f"{label} must contain numeric UV coordinates")
    box = [float(v) for v in value]
    if not all(0.0 <= v <= 1.0 for v in box) or box[0] >= box[2] or box[1] >= box[3]:
        raise ValueError(f"{label} must be a non-empty normalized UV rectangle")
    return box


def _landmark_comparison(path: Path | None) -> list[dict]:
    if path is None:
        return []
    document = json.loads(path.read_text(encoding="utf-8"))
    landmarks = document.get("landmarks") if isinstance(document, dict) else None
    if not isinstance(landmarks, list) or not landmarks:
        raise ValueError("Landmark manifest must contain a non-empty 'landmarks' array")
    results, seen = [], set()
    for item in landmarks:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            raise ValueError("Each landmark must have a non-empty id")
        identity = item["id"]
        if identity in seen:
            raise ValueError(f"Duplicate landmark id: {identity}")
        seen.add(identity)
        source = _landmark_box(item.get("source_uv_bbox"), f"{identity}.source_uv_bbox")
        derivative = _landmark_box(item.get("derivative_uv_bbox"), f"{identity}.derivative_uv_bbox")
        max_shift = item.get("max_center_shift", 0.02)
        min_iou = item.get("min_iou", 0.5)
        if isinstance(max_shift, bool) or not isinstance(max_shift, (int, float)) or not 0 <= max_shift <= 1:
            raise ValueError(f"{identity}.max_center_shift must be between 0 and 1")
        if isinstance(min_iou, bool) or not isinstance(min_iou, (int, float)) or not 0 <= min_iou <= 1:
            raise ValueError(f"{identity}.min_iou must be between 0 and 1")
        intersection_w = max(0.0, min(source[2], derivative[2]) - max(source[0], derivative[0]))
        intersection_h = max(0.0, min(source[3], derivative[3]) - max(source[1], derivative[1]))
        intersection = intersection_w * intersection_h
        area_a = (source[2] - source[0]) * (source[3] - source[1])
        area_b = (derivative[2] - derivative[0]) * (derivative[3] - derivative[1])
        union = area_a + area_b - intersection
        iou = intersection / union if union else 1.0
        center_a = ((source[0] + source[2]) / 2, (source[1] + source[3]) / 2)
        center_b = ((derivative[0] + derivative[2]) / 2, (derivative[1] + derivative[3]) / 2)
        shift = ((center_a[0] - center_b[0]) ** 2 + (center_a[1] - center_b[1]) ** 2) ** 0.5
        results.append({"id": identity, "source_uv_bbox": source, "derivative_uv_bbox": derivative,
                        "center_shift": round(shift, 8), "iou": round(iou, 8),
                        "max_center_shift": float(max_shift), "min_iou": float(min_iou),
                        "passed": shift <= max_shift and iou >= min_iou})
    return results


def compare(source: Path, derivative: Path, output: Path, landmarks: Path | None = None) -> dict:
    original = Image.open(source).convert("RGB")
    updated = Image.open(derivative).convert("RGB")
    aligned = updated.resize(original.size, Image.Resampling.LANCZOS)
    diff = ImageChops.difference(original, aligned)
    mean, rms = ImageStat.Stat(diff).mean, ImageStat.Stat(diff).rms
    landmark_results = _landmark_comparison(landmarks)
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
        "landmarks": landmark_results,
        "landmark_status": ("passed" if all(item["passed"] for item in landmark_results) else "rejected") if landmark_results else "not_checked",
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
    parser.add_argument("--landmarks", type=Path, help="JSON manifest of normalized UV landmark bounding boxes")
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.derivative, args.out, args.landmarks), indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
