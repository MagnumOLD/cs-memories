# Asset pipeline workspace

This directory defines the non-destructive asset workflow for Counter-Strike: Memories.

## Required per-asset record

Use [asset-manifest.schema.json](asset-manifest.schema.json) to validate each asset manifest. Start from [asset-manifest.template.json](asset-manifest.template.json), replace every example value, and save one manifest beside the derivative's project metadata.

The manifest records:
- exact source provenance and SHA-256;
- critical visual landmarks and their coordinate system;
- derivative output and transformation method;
- explicit validation checks and evidence.

The template is illustrative only. Never copy its placeholder hash or example landmarks into a real asset record.

## Workspace separation

Keep three distinct areas in the local production workspace:

1. **Source reference** — read-only files from the user's lawful local installation. Never commit these proprietary files.
2. **Working project** — editable source project, landmark annotations, UV correspondence, procedural settings, and review captures.
3. **Derived output** — newly authored game-ready textures, models, materials, and other outputs.

Do not overwrite source references. Public repository commits may include manifests, scripts, authored project files, and original work created for this project, but must not contain proprietary source assets unless redistribution rights are explicitly established.

## Review gate

A derivative cannot be marked passed until critical landmarks are accounted for, visual comparison evidence exists, and the asset has been checked in its actual game context. A more realistic result that relocates or removes an original identifying detail fails review.


## Included command-line tools

Install the pipeline dependencies:

```sh
python -m pip install -r requirements-art-pipeline.txt
```

Extract embedded miptex textures from a local WAD3 archive (read-only):

```sh
python -m tools.art_pipeline.wad3 /path/to/cstrike.wad --out work/source-textures --json work/reports/wad3-extraction.json
```

Compare an original texture with a newly authored derivative:

```sh
python -m tools.art_pipeline.compare_images work/source-textures/0001_TEXTURE.png work/derived/TEXTURE.png --out work/reviews/TEXTURE
```

Validate a manifest and, when local_file values are supplied, verify local SHA-256 hashes:

```sh
python -m tools.art_pipeline.validate_manifest work/manifests/TEXTURE.json
```

The WAD3 extractor handles embedded, uncompressed miptex lumps and exports their highest-resolution indexed image as PNG. Masked textures with names beginning with `{` retain palette-index transparency. Unsupported entries are reported rather than silently treated as valid textures.

Inspect a local GoldSrc BSP v30 map to list embedded texture slots, count face references, and read the worldspawn WAD dependency list:

```sh
python -m tools.art_pipeline.bsp30 /path/to/de_dust2.bsp --json work/reports/de_dust2-bsp.json
```

The BSP inspector is read-only. External texture slots are reported as unresolved until the named WAD archives are scanned; model extraction, compressed WAD lumps, and full geometry/UV validation remain future work.
