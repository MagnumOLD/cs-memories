"""Create a conservative, explicitly heuristic starter material pack from a source texture."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from .validate_manifest import validate


GENERATOR_VERSION = "0.1.0"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _pixel_sha256(image: Image.Image) -> str:
    rgba = image.convert("RGBA")
    digest = hashlib.sha256()
    digest.update(rgba.width.to_bytes(4, "little"))
    digest.update(rgba.height.to_bytes(4, "little"))
    digest.update(rgba.tobytes())
    return digest.hexdigest()


def _normal_from_height(height: Image.Image, strength: float, y_axis: str) -> Image.Image:
    height = height.convert("L")
    sobel_x = height.filter(ImageFilter.Kernel(
        (3, 3), [-1, 0, 1, -2, 0, 2, -1, 0, 1], scale=8, offset=128
    ))
    sobel_y = height.filter(ImageFilter.Kernel(
        (3, 3), [-1, -2, -1, 0, 0, 0, 1, 2, 1], scale=8, offset=128
    ))
    px_x, px_y = sobel_x.load(), sobel_y.load()
    output = Image.new("RGB", height.size)
    out = output.load()
    for y in range(height.height):
        for x in range(height.width):
            dx = (px_x[x, y] - 128) / 127.0 * strength
            dy = (px_y[x, y] - 128) / 127.0 * strength
            if y_axis == "OpenGL":
                dy = -dy
            nx, ny, nz = -dx, -dy, 1.0
            length = math.sqrt(nx * nx + ny * ny + nz * nz)
            out[x, y] = (
                max(0, min(255, round((nx / length * 0.5 + 0.5) * 255))),
                max(0, min(255, round((ny / length * 0.5 + 0.5) * 255))),
                max(0, min(255, round((nz / length * 0.5 + 0.5) * 255))),
            )
    return output


def _roughness_from_basecolor(base_color: Image.Image, base: float,
                              variation: float) -> Image.Image:
    gray = base_color.convert("L")
    detail = ImageChops_difference(gray, gray.filter(ImageFilter.GaussianBlur(radius=2.0)))
    detail = ImageOps.autocontrast(detail)
    src, dst = detail.load(), Image.new("L", detail.size).load()
    result = Image.new("L", detail.size)
    out = result.load()
    for y in range(detail.height):
        for x in range(detail.width):
            normalized = src[x, y] / 255.0
            value = max(0.0, min(1.0, base + (normalized - 0.5) * 2.0 * variation))
            out[x, y] = round(value * 255)
    return result


def ImageChops_difference(left: Image.Image, right: Image.Image) -> Image.Image:
    from PIL import ImageChops
    return ImageChops.difference(left, right)


def generate_material_pack(source_path: Path, output_dir: Path, *,
                           wad_name: str, wad_sha256: str, texture_name: str,
                           material_id: str, schema_path: Path,
                           landmark_paths: list[Path] | None = None,
                           scale: int = 4, normal_strength: float = 1.0,
                           normal_y_axis: str = "OpenGL",
                           roughness: float = 0.88, roughness_variation: float = 0.04,
                           height_contrast: float = 1.15) -> dict:
    if scale not in (2, 4, 8):
        raise ValueError("scale must be one of 2, 4, or 8")
    if len(wad_sha256) != 64 or any(ch not in "0123456789abcdefABCDEF" for ch in wad_sha256):
        raise ValueError("wad_sha256 must be a 64-character hexadecimal SHA-256")
    if not 0 <= normal_strength <= 8:
        raise ValueError("normal_strength must be between 0 and 8")
    if not 0 <= roughness <= 1 or not 0 <= roughness_variation <= 0.25:
        raise ValueError("roughness parameters are outside their supported ranges")
    if not 0.5 <= height_contrast <= 3:
        raise ValueError("height_contrast must be between 0.5 and 3")
    if normal_y_axis not in ("OpenGL", "DirectX"):
        raise ValueError("normal_y_axis must be OpenGL or DirectX")

    source_path = source_path.resolve()
    with Image.open(source_path) as opened:
        opened.load()
        source = opened.convert("RGBA")
    source_hash = _sha256(source_path)
    source_pixel_hash = _pixel_sha256(source)
    source_dimensions = [source.width, source.height]

    output_dir.mkdir(parents=True, exist_ok=True)
    maps_dir = output_dir / "maps"
    maps_dir.mkdir(parents=True, exist_ok=True)
    target_size = (source.width * scale, source.height * scale)

    base_color = source.resize(target_size, Image.Resampling.LANCZOS)
    base_color = base_color.filter(ImageFilter.UnsharpMask(radius=0.7, percent=35, threshold=4))
    base_color_path = maps_dir / "base_color.png"
    base_color.save(base_color_path, optimize=True)

    height = ImageOps.autocontrast(base_color.convert("L"), cutoff=1)
    height = ImageEnhance.Contrast(height).enhance(height_contrast)
    height_path = maps_dir / "height.png"
    height.save(height_path, optimize=True)

    normal = _normal_from_height(height, normal_strength, normal_y_axis)
    normal_path = maps_dir / "normal.png"
    normal.save(normal_path, optimize=True)

    roughness_map = _roughness_from_basecolor(base_color, roughness, roughness_variation)
    roughness_path = maps_dir / "roughness.png"
    roughness_map.save(roughness_path, optimize=True)

    metalness = Image.new("L", target_size, 0)
    metalness_path = maps_dir / "metalness.png"
    metalness.save(metalness_path, optimize=True)

    ambient_occlusion = Image.new("L", target_size, 255)
    ao_path = maps_dir / "ambient_occlusion.png"
    ambient_occlusion.save(ao_path, optimize=True)

    def map_entry(path: Path, **extra) -> dict:
        return {"path": path.relative_to(output_dir).as_posix(),
                "sha256": _sha256(path), "format": "png", **extra}

    material = {
        "schema_version": 1,
        "material_id": material_id,
        "shader_model": "pbr_metallic_roughness",
        "source_reference": {
            "wad_name": wad_name,
            "wad_sha256": wad_sha256.lower(),
            "texture_name": texture_name,
            "texture_png_sha256": source_hash,
            "texture_pixel_sha256": source_pixel_hash,
            "dimensions": source_dimensions,
            "uv_origin": "top_left",
            "landmark_manifests": [
                path.as_posix() for path in (landmark_paths or [])
            ],
        },
        "maps": {
            "base_color": map_entry(base_color_path, color_space="sRGB"),
            "normal": map_entry(normal_path, color_space="linear",
                                space="tangent", y_axis=normal_y_axis),
            "roughness": map_entry(roughness_path, color_space="linear", channel="R"),
            "metalness": map_entry(metalness_path, color_space="linear", channel="R"),
            "height": map_entry(height_path, color_space="linear", channel="R", scale=0.05),
            "ambient_occlusion": map_entry(ao_path, color_space="linear", channel="R"),
        },
        "fallback": {
            "legacy_texture": True,
            "missing_channel_policy": "legacy",
            "neutral_roughness": roughness,
            "neutral_metalness": 0.0,
            "neutral_height": 0.0,
        },
        "texture_sampling": {"address_mode": "repeat", "anisotropy": 16, "mipmaps": True},
        "generation": {
            "method": "procedural_heuristic",
            "version": GENERATOR_VERSION,
            "base_color_upscale": f"Lanczos {scale}x plus conservative UnsharpMask",
            "height_source": "sRGB base-color luminance with autocontrast",
            "normal_filter": f"Sobel tangent-space approximation; {normal_y_axis} Y convention",
            "roughness_model": f"constant {roughness:.3f} plus high-frequency luminance variation {roughness_variation:.3f}",
            "metalness_mode": "constant zero (non-metal)",
            "ao_mode": "constant white (neutral; not baked AO)",
        },
        "validation": {
            "status": "in_progress",
            "checks": [
                {"name": "source PNG and decoded-pixel identity recorded", "result": "passed"},
                {"name": "base-color derivative retains normalized source UV layout", "result": "passed"},
                {"name": "height and normal maps are heuristic proxies, not measured surface data", "result": "pending"},
                {"name": "roughness/metalness/AO values reviewed against the real material", "result": "pending"},
                {"name": "source UV landmarks and BSP surface matches visually reviewed", "result": "pending"},
                {"name": "renderer integration and fallback verified in-game", "result": "pending"},
            ],
        },
    }
    manifest_path = output_dir / "material.json"
    manifest_path.write_text(json.dumps(material, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    errors = validate(manifest_path, schema_path, verify_material_maps=True)
    if errors:
        raise ValueError("Generated material manifest failed validation: " + "; ".join(errors))
    return {
        "material_id": material_id,
        "source_dimensions": source_dimensions,
        "output_dimensions": list(target_size),
        "source_png_sha256": source_hash,
        "source_pixel_sha256": source_pixel_hash,
        "map_sha256": {name: entry["sha256"] for name, entry in material["maps"].items()},
        "manifest": str(manifest_path),
        "validation_status": material["validation"]["status"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a conservative heuristic PBR starter pack")
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--wad-name", required=True)
    parser.add_argument("--wad-sha256", required=True)
    parser.add_argument("--texture-name", required=True)
    parser.add_argument("--material-id", required=True)
    parser.add_argument("--schema", type=Path, default=Path("docs/art-pipeline/material-sidecar.schema.json"))
    parser.add_argument("--landmark", type=Path, action="append", default=[])
    parser.add_argument("--scale", type=int, choices=(2, 4, 8), default=4)
    parser.add_argument("--normal-strength", type=float, default=1.0)
    parser.add_argument("--normal-y-axis", choices=("OpenGL", "DirectX"), default="OpenGL")
    parser.add_argument("--roughness", type=float, default=0.88)
    parser.add_argument("--roughness-variation", type=float, default=0.04)
    parser.add_argument("--height-contrast", type=float, default=1.15)
    args = parser.parse_args()
    result = generate_material_pack(
        args.source, args.out, wad_name=args.wad_name, wad_sha256=args.wad_sha256,
        texture_name=args.texture_name, material_id=args.material_id, schema_path=args.schema,
        landmark_paths=args.landmark, scale=args.scale, normal_strength=args.normal_strength,
        normal_y_axis=args.normal_y_axis, roughness=args.roughness,
        roughness_variation=args.roughness_variation, height_contrast=args.height_contrast,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
