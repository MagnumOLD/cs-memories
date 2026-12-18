# de_dust2 approved source audit — 2026-12

## Provenance

The BSP used for this audit is byte-identical to the user-approved baseline:

- SHA-256: `15945389528d113562ede0a2c80647ebfa799079ed1c05a25379bcf84e4e9286`
- Size: 2,057,288 bytes
- BSP version: 30
- Acquired in CI from a public mirror and accepted only after exact SHA-256 and size verification.
- The raw BSP and WAD binaries were not committed or included in the audit artifact. Only structured reports were retained.

## BSP and gameplay baseline

| Property | Verified value |
|---|---:|
| BSP models | 43 |
| Faces | 5,383 |
| Vertices | 6,555 |
| Texture slots | 44 |
| Embedded texture slots | 15 |
| External WAD texture slots | 29 |
| Entities | 101 |
| CT spawn points | 20 |
| T spawn points | 20 |
| Bomb targets | 2 |
| Buy zones | 2 |
| Sky name | `des` |

The approved baseline invariants passed their self-audit against the acquired BSP. This validates the manifest against the reference map; it is not a comparison against a modified candidate.

## BSP ↔ WAD reconciliation

Three acquired WADs were checked: `halflife.wad`, `decals.wad`, and `cs_dust.wad`.

- External texture slots matched: **29 / 29**
- Missing named textures: **0**
- Unnamed external slots: **0**
- Dimension conflicts: **0**
- Duplicate texture names across WAD catalogs: **0**
- External face references: **5,226**
- Matched external face references: **5,226**
- Unresolved external face references: **0**
- Per-texture face-mapping consistency errors: **0**
- External WAD-backed faces: **5,226 / 5,383 (97.1%)**; the remaining 157 faces use embedded texture slots.
- Unused WAD texture entries across the three archives: **3,351**

The audit is name- and dimension-based. It confirms that each BSP external texture reference resolves to a WAD catalog entry and that per-texture face counts agree with the 5,383 face mappings. It also aggregates polygon area, world-space bounds, and wrapped UV coverage per external texture. It does not claim that a modernized derivative exists or that visual landmarks have already been compared.

## External texture usage by BSP faces

The table is sorted by descending face-reference count. Zero-face entries are retained because their texture slots are still part of the BSP/WAD relationship.

| Texture | Dimensions | BSP faces | Polygon area (units²) | Source WAD |
|---|---:|---:|---:|---|
| `-0csSandWall` | 128×240 | 1,554 | 9,610,449.5 | cs_dust.wad |
| `sky` | 16×16 | 1,356 | 62,207,991.9 | halflife.wad |
| `SandTrim` | 96×32 | 921 | 2,959,238.5 | cs_dust.wad |
| `SandCCrete` | 256×192 | 271 | 3,444,489.2 | cs_dust.wad |
| `SandRoad` | 256×256 | 236 | 3,787,741.4 | cs_dust.wad |
| `-2Sand` | 128×128 | 135 | 1,583,049.9 | cs_dust.wad |
| `-0Sand` | 128×128 | 122 | 1,337,657.7 | cs_dust.wad |
| `generic011` | 64×64 | 108 | 3,803.0 | halflife.wad |
| `SandCrtSmSd` | 64×64 | 99 | 421,343.8 | cs_dust.wad |
| `SandCrtLrgSd` | 128×128 | 91 | 719,944.8 | cs_dust.wad |
| `SandWllWndw` | 128×240 | 67 | 1,505,842.7 | cs_dust.wad |
| `SandCrtSmTp` | 64×64 | 40 | 146,684.0 | cs_dust.wad |
| `SandCrtLrgTp` | 128×128 | 38 | 251,660.4 | cs_dust.wad |
| `+0~fifties_lgt2` | 16×64 | 36 | 4,656.6 | halflife.wad |
| `MltryCrteSd2` | 64×64 | 36 | 188,563.5 | cs_dust.wad |
| `SandWllDoor` | 192×160 | 26 | 345,693.8 | cs_dust.wad |
| `MltryCrteTp` | 64×64 | 25 | 106,657.3 | cs_dust.wad |
| `aaaTrigger` | 16×16 | 25 | 3,033,833.4 | halflife.wad |
| `MltryCrteSd` | 64×64 | 22 | 79,364.5 | cs_dust.wad |
| `white` | 32×32 | 8 | 131,072.0 | halflife.wad |
| `black` | 32×32 | 5 | 18,432.0 | halflife.wad |
| `SandRoadTgtB` | 256×256 | 4 | 65,536.0 | cs_dust.wad |
| `SandWllDoor2` | 192×160 | 1 | 26,464.0 | cs_dust.wad |
| `+a~fifties_lgt2` | 16×64 | 0 | 0.0 | halflife.wad |
| `-1Sand` | 128×128 | 0 | 0.0 | cs_dust.wad |
| `-1csSandWall` | 128×240 | 0 | 0.0 | cs_dust.wad |
| `-3Sand` | 128×128 | 0 | 0.0 | cs_dust.wad |
| `SandRoadTgtA` | 256×256 | 0 | 0.0 | cs_dust.wad |
| `clip` | 16×16 | 0 | 0.0 | halflife.wad |

23 of the 29 external texture slots are referenced by at least one BSP face; six have zero face references. Polygon area is summed in GoldSrc world units squared. It is a geometric measure, not screen-space visibility, and includes special surfaces such as sky and trigger textures.

The six zero-face slots are not silently discarded: animation frames, alternate texture slots, and special-purpose textures may still be required by the original asset set or engine behavior.

## Important parser correction

GoldSrc animated texture names use marker characters such as `+0~` and `+a~`. The WAD3 parser previously sanitized those characters in the catalog identity, which caused false missing-texture results even though the WAD entries existed. It now preserves the original texture name in reports and sanitizes only the exported PNG filename.

The regression tests cover both animated names, and the BSP↔WAD audit now reports total external face references separately from genuinely unresolved references.

## UV landmark to BSP surface mapping

The seven source-locked landmark manifests contain 12 UV regions. The matcher uses unwrapped BSP texture coordinates and integer repeat-tile offsets, so regions remain traceable even when a face crosses a texture wrap boundary.

- **3 regions matched to actual BSP faces**.
- **2 regions belong to a declared BSP texture slot with zero face references** (`SandRoadTgtA`).
- **7 regions belong to WAD textures not referenced by this BSP**.
- **0 referenced regions failed UV polygon intersection**.

Confirmed surface matches:

| Texture / landmark | BSP face | Repeat tile offset | Landmark coverage | Face world bounds |
|---|---:|---:|---:|---|
| `SandRoadTgtB / main-red-graffiti` | 1457 | [-6, -11] | 100% | min [-1728, 2560, 0], max [-1280, 2816, 0] |
| `SandRoadTgtB / lower-variant-mark` | 1457 | [-6, -11] | 100% | min [-1728, 2560, 0], max [-1280, 2816, 0] |
| `SandWllDoor2 / no-exit-chalk-mark` | 5061 | [-4, -1] | 100% | min [-2320, -896, 192], max [-2192, -640, 224] |

The two `SandRoadTgtB` landmarks are sampled by the same BSP face. The `SandWllDoor2` chalk mark is sampled by a separate face. These are geometric UV-to-face matches, not proof that the region is visible from a particular player viewpoint; a rendered scene review is still required.

## Audit artifact

The full JSON evidence (BSP geometry/UV/face mappings, WAD reconciliation, gameplay baseline self-audit, texture catalog and source provenance) is available in [GitHub Actions run 50413168922](https://github.com/MagnumOLD/cs-memories/actions/runs/50413168922). The artifact contains reports only, not the original BSP or WAD binaries.

## Next technical gate

Use the per-face texture mappings and UV coordinates to group the map's actual surfaces by source texture, then prioritize modernization by visible surface area and landmark importance. The highest-use texture families are `-0csSandWall`, `sky`, `SandTrim`, `SandCCrete`, and `SandRoad`. No source texture has been replaced yet.
