# Dust-specific texture analysis — cs_dust.wad

**Source WAD SHA-256:** `f6f5b83318d5445a0c44b1c783dfcb04dba568e5670c9271cf1f93071787fa19`  
**Extraction:** 28 of 28 embedded miptex entries exported; no skipped entries.  
**Source handling:** read-only. The WAD and extracted PNGs are not included in this repository.

## What was measured

The read-only texture catalog records, per texture:

- source PNG SHA-256 and normalized RGBA pixel SHA-256;
- dimensions and a 64-bit difference hash;
- grayscale entropy, non-opaque pixel fraction, quantized RGB color count, and edge density;
- exact pixel duplicate groups and near-duplicate candidates.

The cataloger never modifies source images, never merges entries, and never generates synthetic material maps. Perceptual hash matches are review hints only.

Reproduce the report from the WAD extraction artifact:

```sh
python -m tools.art_pipeline.texture_catalog \
  --root work/extracted \
  --report work/reports/cs_dust.json \
  --max-hamming 4 \
  --out work/reports/dust2-cs-dust-texture-analysis.json
```

## Visual review findings

The 28-texture contact sheet and full-resolution inspection show several families whose visual similarities must not be mistaken for interchangeability.

| Candidate pair | dHash distance | Visual distinction to preserve |
|---|---:|---|
| `MltryCrteSd` / `MltryCrteSd2` | 2 | Near-identical crate sides; compare pixel-level wear and edge details before sharing a derivative. |
| `SandWllDoor` / `SandWllDoor2` | 2 | The second door carries a prominent “NO EXIT” marking absent from the first. |
| `SandRoadTgt` / `SandRoadTgtB` | 3 | Separate red graffiti/target-mark variants. |
| `SandRoadTgt` / `SandRoadTgtA` | 4 | Separate red graffiti/target-mark variants. |

The window/wall family `SandWllWndw`, `SandWllWndw2`, and `SandWllWndw3` also contains different graffiti and wear patterns. They are not collapsed by the catalog because similarity search is deliberately conservative.

### Red target graffiti landmark bounds

For the three 256×256 target textures, the shared main red graffiti was measured at normalized image UV `[0.25, 0.31640625, 0.6328125, 0.765625]`. The extra upper mark in `SandRoadTgtA` occupies `[0.375, 0.22265625, 0.53125, 0.3671875]`; the extra lower mark in `SandRoadTgtB` occupies `[0.4296875, 0.63671875, 0.5859375, 0.79296875]`.

Each manifest is locked to the exact WAD SHA-256, extracted PNG SHA-256, normalized RGBA pixel SHA-256, and source dimensions; the contact-sheet tool refuses a source mismatch before drawing any box. These boxes are stored as directly consumable positional landmark manifests: [SandRoadTgt](landmarks/de_dust2/SandRoadTgt.json), [SandRoadTgtA](landmarks/de_dust2/SandRoadTgtA.json), and [SandRoadTgtB](landmarks/de_dust2/SandRoadTgtB.json). The comparison gate allows at most 1% normalized center displacement and requires at least 0.85 bounding-box IoU. This checks placement, not semantic recognition or pixel-perfect paint shape; final visual review remains mandatory.

Map-use cross-check against the approved BSP: `SandRoadTgtB` is referenced by 4 faces, `SandRoadTgtA` is a declared slot with 0 faces, and base `SandRoadTgt` is present in the WAD but is not referenced by this BSP. `SandWllDoor2` is referenced by 1 face; `SandWllWndw2`, `SandWllWndw3`, and `csSandWall2` are WAD assets not referenced by this BSP. Their landmark manifests preserve their source identity, but they must not be mistaken for visible Dust2 surfaces in this map.

Additional source-side graffiti and chalk regions are recorded in [SandWllDoor2](landmarks/de_dust2/SandWllDoor2.json) (the “NO EXIT” chalk), [SandWllWndw2](landmarks/de_dust2/SandWllWndw2.json), [SandWllWndw3](landmarks/de_dust2/SandWllWndw3.json), and [csSandWall2](landmarks/de_dust2/csSandWall2.json). These are conservative region bounds for positional checks; they do not claim OCR or semantic segmentation.

All 28 extracted Dust-specific PNGs have unique pixel content. None has non-opaque pixels in the extracted image. This is specific to this WAD and does not imply that decals or other game texture archives lack alpha masks.

## Modernization rule

For every selected texture, create a separate immutable source reference and landmark manifest. In particular:

1. preserve the exact UV location, shape, orientation, and branching of every graffiti mark, crack, chip, scratch, and worn patch;
2. retain distinct named variants as distinct assets unless a map-face audit proves a particular variant is unused;
3. keep any newly authored normal, height, roughness, or AO maps registered to the same source UV space;
4. compare the derivative against the source with overlays, difference maps, and named landmark checks;
5. do not choose which variant is canonical from perceptual similarity alone — BSP face references and in-game visual review decide that.

This report is source-side analysis only. It does not claim that all 28 textures are referenced by the approved Dust2 BSP; that requires the map-specific BSP↔WAD reconciliation.
