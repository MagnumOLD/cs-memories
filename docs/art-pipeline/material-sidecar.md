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

## Example

[SandRoadTgt material template](SandRoadTgt.material.template.json) is bound to the exact acquired `cs_dust.wad` and extracted PNG hashes. Its zero hash for the future base-color derivative is deliberately a placeholder and must be replaced before validation.

Validate the template with:

```sh
python -m tools.art_pipeline.validate_manifest docs/art-pipeline/SandRoadTgt.material.template.json \
  --schema docs/art-pipeline/material-sidecar.schema.json
```

When the derivative map files have been created, add `--verify-material-maps` to validate each declared map path and SHA-256 against the local file. This check also rejects paths that escape the manifest directory. The template intentionally omits that flag because its base-color file is not built yet.\n\nThe schema is a draft integration contract. It must be reviewed against the first real renderer/material loader before being treated as a stable runtime ABI.
