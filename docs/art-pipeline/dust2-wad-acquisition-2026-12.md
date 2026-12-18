# Dust2 WAD acquisition audit — 2026-12-18

## Result

The GitHub-hosted acquisition workflow completed successfully:

- Workflow run: [50403179530](https://github.com/MagnumOLD/cs-memories/actions/runs/50403179530)
- Artifact: `dust2-wad-acquisition` (54,917,706 bytes; retained until 2027-01-01)
- Download failures: 0
- Every downloaded archive passed the `WAD3` signature check.
- Every archive parsed successfully; no miptex entries were skipped.

## Acquired archives

| Archive | Bytes | Exported textures | SHA-256 |
|---|---:|---:|---|
| `halflife.wad` | 39,428,560 | 3,127 | `64a723789b298b04f469ace4c2f3e32da18ce93fa185c03ad39ced20b645579c` |
| `decals.wad` | 960,012 | 225 | `c9e852b60197177f1e6f54992c3f0e886425ab6e6cafe9f1b1e5e6b3bf80850c` |
| `cs_dust.wad` | 1,055,884 | 28 | `f6f5b83318d5445a0c44b1c783dfcb04dba568e5670c9271cf1f93071787fa19` |

Total: **3,380 extracted textures**. The three catalogs contain 3,380 distinct texture names; no cross-archive name collisions were found.

## Dust-specific visual inspection

The 28 `cs_dust.wad` textures include the expected Dust environment families: sand and stone walls, rock faces, road/cobblestone surfaces, trim, wooden doors, crates, military crate panels, and several graffiti/marking variants. A contact sheet was generated from the extracted originals for visual inspection.

## Important limits / next integration

- These hashes identify the exact downloaded copies used in this audit; they do not prove Valve provenance or grant redistribution rights.
- The WADs are extracted read-only. Source archives were not modified.
- The next required map-specific check is a name-and-dimension reconciliation against the approved `de_dust2.bsp` report. The repository now includes `tools.art_pipeline.audit_wad_catalog` for this: it reports matches, missing names, unused entries, duplicate names, dimension conflicts, and unnamed external BSP slots.
- Do not treat a name match as proof of pixel identity. Landmark-preserving texture modernization still requires source/derivative image comparisons and in-map review.
