# Asset pipeline workspace

This directory defines the non-destructive asset workflow for Counter-Strike: Memories.

See [original asset source and acquisition](original-asset-source.md) for the technical Steam depot reference and provenance rules, and [asset rights and acquisition status](asset-rights-and-acquisition.md) for the current permission gates and Tuscan restrictions.

## Required per-asset record

Use [asset-manifest.schema.json](asset-manifest.schema.json) and [asset-manifest.template.json](asset-manifest.template.json) to record source provenance, SHA-256, critical landmarks, derivative methods, permission evidence, and validation evidence. Replace all template placeholders; never reuse its example hash or landmarks.

## Workspace separation

Keep three distinct areas in the local production workspace:

1. **Source reference** — read-only files for which the project has established lawful access and a documented handling basis. Access alone does not establish derivative or redistribution rights.
2. **Working project** — editable source project, landmark annotations, UV correspondence, procedural settings, and review captures.
3. **Derived output** — newly authored game-ready textures, models, materials, and other outputs whose rights are documented.

Do not overwrite source references. Public repository commits may include manifests, scripts, authored project files, and original work created for this project, but must not contain proprietary source assets or derivatives unless redistribution rights are explicitly established.

## Geometry modernization

The mandatory rules for controlled polygon increases, silhouette preservation, unchanged world scale and proportions, render/collision mesh separation, and measurable geometric validation are defined in [the original-fidelity standard](original-fidelity-standard.md#7-модернизация-геометрии-и-увеличение-плотности-полигонов). More polygons are a means to remove visible legacy geometry limitations, not a target by themselves. Every derivative must retain the original object's dimensions, proportions, placement, identity landmarks, and gameplay behavior.

## Review gate

A derivative cannot pass until critical landmarks are accounted for, visual comparison evidence exists, rights to create and distribute the derivative are established, and the asset has been checked in its actual game context. A more realistic result that relocates or removes an original identifying detail fails review.

## Included command-line tools

Install dependencies:
```sh
python -m pip install -r requirements-art-pipeline.txt
```

Extract embedded miptex textures from a local WAD3 archive:
```sh
python -m tools.art_pipeline.wad3 /path/to/cstrike.wad --out work/source-textures --json work/reports/wad3-extraction.json
```


Compare a candidate Dust2 BSP against the approved gameplay baseline (source SHA, CT/T spawns, bombsite and buy-zone brush bounds, and world extents):
```sh
python -m tools.art_pipeline.audit_bsp_gameplay \
  work/reports/de_dust2-original.json work/reports/de_dust2-candidate.json \
  --manifest docs/art-pipeline/de_dust2-baseline-invariants.json \
  --json work/reviews/de_dust2-gameplay-audit.json
```

The gameplay audit intentionally treats face, vertex, and texture-slot counts as diagnostics so render-detail work can add geometry or material variants. Spawn positions, duplicate spawn points, bomb target and buy-zone brush bounds, and world extents are protected gates. It is not a substitute for collision, navigation, line-of-sight, or in-game testing.

Inspect a local GoldSrc BSP v30 map, including face-to-texture UV correspondence:
```sh
python -m tools.art_pipeline.bsp30 /path/to/de_dust2.bsp --json work/reports/de_dust2-bsp.json
```

Inspect a GoldSrc studio model (MDL v10) and export embedded indexed textures:
```sh
python -m tools.art_pipeline.mdl10 /path/to/v_model.mdl --out work/source-model-textures --json work/reports/v_model-mdl.json
```

Inspect model bodyparts, meshes, triangle strips/fans, and per-corner texture coordinates:
```sh
python -m tools.art_pipeline.mdl_geometry /path/to/v_model.mdl --json work/reports/v_model-geometry.json
```

Compare original and upgraded model geometry reports without automatic alignment or rescaling:
```sh
python -m tools.art_pipeline.compare_geometry work/reports/source-geometry.json work/reports/derivative-geometry.json --landmarks work/manifests/model-landmarks.json --json work/reviews/model-geometry.json
```

The geometry comparator checks matching model bounds, dimensions, proportions, placement, bone hierarchy, hitbox bounds, named attachment transforms, animation sequence identity/timing/bounds, decoded per-frame position/rotation tracks (maximum absolute and RMS error), and explicitly paired 3D landmarks. It intentionally does not align or normalize either input. Both reports must use the same coordinate system and units. A changed triangle count is recorded as diagnostic information, not treated as failure. The comparator does not yet calculate mesh-to-mesh surface distance or silhouette overlap; those require a later geometric registration/sampling stage and must not be inferred from matching bounding boxes.



Generate a labeled contact sheet for visual landmark review (transparency is shown against a checkerboard):
```sh
python -m tools.art_pipeline.texture_contact_sheet work/reports/cs_dust.json \
  --root work/extracted --columns 4 \
  --landmarks docs/art-pipeline/landmarks/de_dust2/SandRoadTgt.json \
  --landmarks docs/art-pipeline/landmarks/de_dust2/SandRoadTgtA.json \
  --landmarks docs/art-pipeline/landmarks/de_dust2/SandRoadTgtB.json \
  --landmarks docs/art-pipeline/landmarks/de_dust2/SandWllDoor2.json \
  --landmarks docs/art-pipeline/landmarks/de_dust2/SandWllWndw2.json \
  --landmarks docs/art-pipeline/landmarks/de_dust2/SandWllWndw3.json \
  --landmarks docs/art-pipeline/landmarks/de_dust2/csSandWall2.json \
  --out work/reviews/dust2-landmark-review-sheet.png
```

Catalog extracted WAD textures, retain source and pixel hashes, distinguish byte-identical from pixel-identical duplicates, measure alpha/entropy/edge characteristics, and flag perceptually similar pairs for manual review (never auto-deduplicates):
```sh
python -m tools.art_pipeline.texture_catalog --root work/extracted \
  --report work/reports/cs_dust.json --report work/reports/halflife.json \
  --report work/reports/decals.json --max-hamming 4 \
  --out work/reviews/dust2-texture-catalog.json
```

Compare an original texture with a newly authored derivative:
```sh
python -m tools.art_pipeline.compare_images work/source-textures/0001_TEXTURE.png work/derived/TEXTURE.png --out work/reviews/TEXTURE --landmarks work/manifests/TEXTURE-landmarks.json
```

Map source UV landmarks to the actual BSP faces that sample those regions (including repeated UV tiles):
```sh
python -m tools.art_pipeline.match_uv_landmarks work/reports/de_dust2-bsp.json \
  --manifest docs/art-pipeline/landmarks/de_dust2/SandRoadTgtB.json \
  --out work/reports/de_dust2-landmark-surface-matches.json
```

The matcher reports BSP face indices, repeat-tile offsets, UV overlap/landmark coverage, face vertex averages and world bounds. It distinguishes a texture absent from the BSP from a texture whose referenced faces do not sample the marked UV region. This is a geometric UV mapping check, not a rendered visibility test.

Validate the observed UV-to-BSP mapping against the approved Dust2 source hash, expected texture status, and exact face indices:
```sh
python -m tools.art_pipeline.validate_landmark_surface_baseline \
  work/reports/de_dust2-landmark-surface-matches.json \
  --baseline docs/art-pipeline/landmarks/de_dust2/expected-bsp-surface-status.json \
  --json work/reviews/de_dust2-landmark-surface-baseline-validation.json
```

The expected status baseline deliberately distinguishes matched surfaces, WAD-only texture names, and declared-but-unused BSP texture slots. It prevents silent mapping drift; it does not claim that a face is visible in a rendered scene.

Inventory unique missing model/sprite paths from a runtime log:
```sh
python -m tools.art_pipeline.audit_runtime_missing_assets \
  work/reports/de_dust2-runtime-engine-output.log \
  --json work/reports/de_dust2-missing-client-assets.json
```

The inventory is scoped to the staged runtime log and is not a manifest of a user's complete licensed installation.

Validate a manifest and, when local_file values are supplied, verify local SHA-256 hashes:
```sh
python -m tools.art_pipeline.validate_manifest work/manifests/TEXTURE.json
```

Texture comparison manifests may define normalized UV bounding boxes for critical cracks, chips, scratches, markings, and wear patterns. The report checks center displacement and intersection-over-union for every named landmark; this is a positional gate, not semantic image recognition, and must be paired with visual review.

The BSP inspector also reports per-face polygon area, average vertex position, face-derived world bounds, and brush-model bounds for bomb targets and buy zones. These are geometric reference data, not a full collision or visibility analysis.

The WAD3 extractor handles embedded, uncompressed miptex lumps and exports their highest-resolution indexed image as PNG. Original catalog names are preserved exactly, including GoldSrc animation markers such as `+0~` and `+a~`; only exported PNG filenames are sanitized. Masked textures with names beginning with `{` retain palette-index transparency. Unsupported entries are reported rather than silently treated as valid textures.

The BSP inspector records face polygons, world-space vertex positions, texinfo-derived texture coordinates, normalized wrapped UVs, and 16-unit texture extents. It is read-only. It distinguishes actual embedded mip data from named WAD-backed miptex placeholders (all-zero mip offsets) and unresolved -1 slots. External face-reference counts are reported separately from genuinely unresolved references after WAD reconciliation.

The MDL texture inspector supports embedded 8-bit indexed textures with a 256-color palette. The geometry inspector decodes bodypart/model/mesh tables, triangle strip/fan streams, per-corner UVs, raw model-space vertex coordinates, bone hierarchy/channel data, and hitbox bounds. It explicitly records that no rescaling, normalization, or axis conversion is applied. Sequence-group-0 compressed per-frame animation streams are expanded from GoldSrc RLE blocks into position/rotation channels. Nonzero external sequence groups are explicitly marked unresolved. Attachment transforms are decoded; external T.mdl pairing remains unresolved. Both tools are read-only.

All tools preserve original source files. No proprietary game assets are stored in this public repository.


Reconcile a BSP texture catalog against all extracted WAD3 reports:
```sh
python -m tools.art_pipeline.audit_wad_catalog work/reports/de_dust2-bsp.json \
  work/reports/halflife.json work/reports/decals.json work/reports/cs_dust.json \
  --json work/reviews/de_dust2-wad-audit.json
```

The reconciliation is case-insensitive and reports matched, missing, and unused texture names, duplicate names across WADs, dimension conflicts, unnamed external BSP slots, per-texture face-reference counts, total polygon area, world-space bounds, wrapped UV coverage, and the WAD source for each matched texture. It does not infer pixel identity or asset rights from a name match. The tool exits non-zero when required BSP textures remain unresolved or dimensions conflict. See the [approved Dust2 source audit](de_dust2-source-audit-2026-12.md) for the first real 29/29 texture reconciliation.


## Cross-platform validation status (2026-12-19)

The expanded asset-pipeline test matrix completed successfully in [workflow run 50413966696](https://github.com/MagnumOLD/cs-memories/actions/runs/50413966696): Windows and Ubuntu, Python 3.11, 3.12 and 3.13. All six jobs passed module compilation and all 77 unit tests, including animated WAD name preservation, BSP external face-reference accounting, per-texture face-area/world-bounds/UV aggregation, BSP UV landmark-to-face matching, WAD provenance, gameplay invariants, MDL animation RLE and motion comparison, texture duplicate analysis, provenance-checked contact sheets, material-sidecar schema checks, and optional material-map SHA-256 verification. This validates the tooling suite on those runners; it does not replace running the map-specific audit against the approved Dust2 BSP and candidate map.


## Collision hull regression baseline

The BSP v30 inspector now parses planes, render nodes, clipnodes, leaves, marksurfaces and visibility offsets; it checks references, bounds and reachable tree cycles. For the approved Dust2 source, [collision-baseline.json](landmarks/de_dust2/collision-baseline.json) pins the clipnode graph, planes referenced by collision hulls, all per-model hull 1–3 roots, and reachable topology.

Validate an observed BSP report:
```sh
python -m tools.art_pipeline.validate_bsp_collision_baseline \
  work/reports/de_dust2-original.json \
  --baseline docs/art-pipeline/landmarks/de_dust2/collision-baseline.json \
  --json work/reviews/de_dust2-collision-baseline-validation.json
```

The approved source contains 8,321 clipnodes, 2,149 referenced collision planes and 43 BSP models. The exact collision signature passed in Run 86. This is a static collision-graph regression gate; it does not prove player movement, crouch/standing hull behavior, navigation, line-of-sight or a playable match.


## Player spawn clearance against expanded BSP hulls

The BSP inspector records point contents for each player spawn origin against collision hulls 1, 2 and 3. Validate that all 40 approved Dust2 spawns are outside `CONTENTS_SOLID` for standing and crouched player hulls:
```sh
python -m tools.art_pipeline.validate_bsp_spawn_clearance \
  work/reports/de_dust2-original.json \
  --expected-spawns 40 \
  --json work/reviews/de_dust2-spawn-clearance-validation.json
```

The approved source passes with 40/40 empty points in hulls 1 and 2. This catches spawns placed inside solid expanded hulls; it is not an in-game movement or navigation test.
