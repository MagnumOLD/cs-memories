# Dust2 source texture inventory

Generated from the successful WAD acquisition artifact documented in `dust2-wad-acquisition-2026-12.md`.

| WAD | Extracted textures | Distinct PNG contents | Duplicate content entries |
|---|---:|---:|---:|
| `cs_dust.wad` | 28 | 28 | 0 |
| `decals.wad` | 225 | 224 | 1 |
| `halflife.wad` | 3,127 | 2,874 | 253 |
| **Total** | **3,380** | **3,126** | **254** |

## Dust-specific archive

The 28 `cs_dust.wad` textures use these dimensions:

| Dimensions | Count |
|---|---:|
| 128×240 | 6 |
| 128×128 | 6 |
| 64×64 | 5 |
| 256×256 | 4 |
| 128×256 | 3 |
| 192×160 | 2 |
| 256×192 | 1 |
| 96×32 | 1 |

All 28 extracted Dust-specific PNG files have unique pixel content. Their visual metrics and four perceptual near-duplicate review pairs are recorded in [the Dust-specific texture analysis](dust2-cs-dust-texture-analysis.md). The source WAD SHA-256 is `f6f5b83318d5445a0c44b1c783dfcb04dba568e5670c9271cf1f93071787fa19`. Every texture must retain its own immutable reference until the approved BSP face usage proves whether a particular variant is unused. The extracted images in this WAD have no non-opaque pixels.

## Dust-specific near-duplicate review

Perceptual search identifies four candidate pairs: `MltryCrteSd` / `MltryCrteSd2`, `SandWllDoor` / `SandWllDoor2`, `SandRoadTgt` / `SandRoadTgtB`, and `SandRoadTgt` / `SandRoadTgtA`. These are review hints, not duplicate findings. In particular, the second door has a distinct “NO EXIT” marking and the target textures carry different red graffiti. Do not merge, rename, or substitute them based on similarity.

## Cross-archive duplicate handling

The generic Half-Life WAD contains repeated PNG byte content, as does the decals WAD to a much smaller extent. The normalized texture catalog also finds **285 pixel-identical duplicate entries in 159 groups** across the 3,380 extracted textures, versus **254 byte-identical duplicate entries** in the inventory above. The additional 31 entries decode to the same RGBA pixels despite different PNG byte encodings. Do not deduplicate the source archive or discard entries based on either hash: separate WAD entries may have different names, map references, palette intent, or provenance. The duplicate counts are diagnostic only.

## Parallel work tracks

1. **BSP ↔ WAD reconciliation:** resolve every external BSP texture slot by name and dimensions, including unnamed slots.
2. **Texture source catalog:** preserve source names, dimensions, hashes, palette/alpha characteristics, and immutable originals.
3. **Visual modernization checks:** create aligned source/derivative comparisons and landmark-preservation reviews.
4. **Map geometry and gameplay protection:** keep render detail improvements separate from collision and gameplay geometry; validate critical dimensions and landmarks.

The inventory is not a substitute for BSP reconciliation. It establishes a reliable source-side catalog while the map-specific analysis proceeds independently.
