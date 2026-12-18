# de_dust2 — accepted source baseline

## Source decision

The user selected `6_de_dust2.zip` as the primary reference package for Counter-Strike: Memories. It is the accepted working baseline. The BSP, NAV, and RES files are preserved byte-for-byte; all derived work is stored separately.

Archive SHA-256: `75d22f54a76baec3722c7e617cee0398b98199ad874e3b69e7dbb511f54b4736`

## Immutable source files

| File | Size | SHA-256 |
|---|---:|---|
| `de_dust2.bsp` | 2,057,288 | `15945389528d113562ede0a2c80647ebfa799079ed1c05a25379bcf84e4e9286` |
| `de_dust2.nav` | 388,040 | `214bbbc8a53baaf7a1028f1f295a329a134529c1d336f48119f5998fb69f4ac7` |
| `de_dust2.res` | 427 | `8b97792529257541127358cdc70b9dfa58f9c54ba10a288801364fa742eadecf` |

## BSP structural baseline

- GoldSrc BSP version: **30**
- Entities: **101**
- Vertices / edges / surfedges: **6,555 / 12,837 / 24,472**
- Faces / texinfo records: **5,383 / 638**
- BSP submodels: **43**
- Texture slots: **44**; embedded miptex: **15**; WAD-backed placeholders: **29**
- Worldspawn WAD references: `halflife.wad`, `decals.wad`, `cs_dust.wad`
- Sky name: `des`
- World geometry bounds: X -2816..2048, Y -1664..3936, Z -320..640 (4864 × 5600 × 960 GoldSrc units)
- CT / T spawn entities: 20 / 20
- Bomb target / buy zones: 2 / 2

## Separate resource files

- NAV: 388,040 bytes; magic `0xFEEDFACE`, version 5. Preserved unchanged; not treated as source geometry.
- RES: 19 non-empty entries, of which 18 are sound paths. These are external references, not embedded map assets.

## Embedded texture extraction

All **15** embedded BSP miptex images were exported to indexed PNG with palette indices preserved. The BSP itself was not modified. The remaining 29 texture slots require the WAD resources referenced by worldspawn.

## Fidelity and change policy

1. Keep the three accepted source files immutable and identify them by SHA-256.
2. Build all derivatives in separate directories and record parent asset hashes.
3. Preserve texture landmarks, cracks, scratches, wear, decals, placement, UV layout, map dimensions, collision/gameplay geometry, spawn points, bombsites, and sightlines.
4. Add render geometry only where it improves curved/rounded forms or local detail; do not silently change collision or gameplay geometry.
5. Every accepted material/geometry derivative must include a source-to-derivative comparison report.
6. The first archive remains comparison-only and is never the primary baseline.

## Outstanding dependencies and limits

The accepted archive does not include the WAD files. External texture resolution remains incomplete until the referenced WAD resources are available. The NAV binary has been identified and preserved but has not been decoded into a replacement navigation mesh. This baseline establishes exact file identity and structure, not independent proof of distribution provenance.
