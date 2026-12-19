# Material sidecar format (draft v1)

This sidecar is the data contract between the non-destructive asset pipeline and a future material resolver. It records source identity, map channels, color-space conventions, UV origin, fallback behavior, and validation status.

**It does not mean a PBR renderer exists yet.** The current Xash3D feasibility decision is documented in [renderer-feasibility.md](../architecture/renderer-feasibility.md). The sidecar only makes future authored maps explicit and reproducible.

## Channel conventions

- Base color is sRGB.
- Normal, roughness, metalness, height, and ambient-occlusion maps are linear data.
- Tangent-space normal maps must declare OpenGL or DirectX Y convention.
- Height is a shading input only. It must not silently alter BSP collision or gameplay geometry.
- Every map carries a relative package path, format, and SHA-256.
- Missing channels use the declared legacy fallback; no renderer may guess an arbitrary neutral value.

## Heuristic starter material generator

`tools/art_pipeline/generate_material_maps.py` creates a deterministic starter pack from a source PNG:

```sh
python -m tools.art_pipeline.generate_material_maps \
  work/extracted/cs_dust/0000_-0csSandWall.png \
  --wad-name cs_dust.wad \
  --wad-sha256 f6f5b83318d5445a0c44b1c783dfcb04dba568e5670c9271cf1f93071787fa19 \
  --texture-name=-0csSandWall \
  --material-id de_dust2/cs_dust/sand-wall-primary \
  --schema docs/art-pipeline/material-sidecar.schema.json \
  --out work/materials/sand-wall --scale 4
```

The generator preserves normalized UV placement and records exact source/map hashes. Its output is intentionally conservative and **not production-ready**:
- base color is Lanczos-upscaled with mild sharpening; it does not invent new surface detail;
- height is an sRGB luminance proxy, not measured physical relief;
- normal is a Sobel derivative of that proxy;
- roughness is a configurable heuristic around a constant value;
- metalness is constant zero and AO is neutral white, not baked occlusion.

These maps exist to exercise provenance, packaging, channel conventions, and the future material resolver. They must be visually reviewed and replaced/refined with authored material data before release. The generated sidecar remains `in_progress` and keeps the legacy texture fallback enabled.

The first Dust2 starter pack was generated for `-0csSandWall` (source 128×240, output 512×960) in [workflow run 50414737162](https://github.com/MagnumOLD/cs-memories/actions/runs/50414737162), artifact `dust2-material-prototype-sand-wall`. The artifact contains derived maps and the source-locked sidecar only; the manifest remains `in_progress` and is not approved for shipping.

## Example

[SandRoadTgt material template](SandRoadTgt.material.template.json) is bound to the exact acquired `cs_dust.wad` and extracted PNG hashes. Its zero hash for the future base-color derivative is deliberately a placeholder and must be replaced before validation.

Validate the template with:

```sh
python -m tools.art_pipeline.validate_manifest docs/art-pipeline/SandRoadTgt.material.template.json \
  --schema docs/art-pipeline/material-sidecar.schema.json
```

When the derivative map files have been created, add `--verify-material-maps` to validate each declared map path and SHA-256 against the local file. This check also rejects paths that escape the manifest directory. The template intentionally omits that flag because its base-color file is not built yet.

The schema is a draft integration contract. It must be reviewed against the first real renderer/material loader before being treated as a stable runtime ABI.
