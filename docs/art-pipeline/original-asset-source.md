# Original Counter-Strike asset source and acquisition

## Finding

The canonical public reference for the retail Counter-Strike content is Valve's Steam application:

- Steam app: `10` — Counter-Strike.
- Shared base-content depot: `11` — Counter-Strike Base Content.
- Public depot manifest listed by SteamDB: `3018093494972814332`.
- Public build listed for that depot: `12934623`.
- SteamDB is an independent manifest/index viewer, not Valve and not an asset redistribution license.

The depot index identifies the original map files `cstrike/maps/de_dust2.bsp` (1.96 MiB) and `cstrike/maps/de_inferno.bsp` (5.98 MiB), plus the Counter-Strike model tree and WAD archives. The depot's file inventory is useful for establishing expected paths and file sizes. SteamDB only exposes hashes after Steam sign-in; its public index is not itself a source download endpoint.

References:
- Valve's Counter-Strike Steam store page: https://store.steampowered.com/app/10/counter-strike_1.6/
- Valve's 2003 announcement that the Steam installer contains the content needed to play Counter-Strike: https://store.steampowered.com/oldnews/184
- SteamDB app/depot inventory: https://steamdb.info/app/10/depots/
- SteamDB depot 11 manifest and file inventory: https://steamdb.info/depot/11/manifests/

## Acquisition policy

Do not download or use repacked, cracked, modified, or anonymously mirrored game archives as the project's trusted source. A file being publicly reachable does not establish that its uploader had redistribution rights, that it is unmodified, or that it matches a known Valve build.

The public SteamDB inventory is a provenance reference, not permission to redistribute Valve assets. Do not put original BSP/WAD/MDL files, extracted proprietary textures, or other Valve game content in this public repository.

For a reproducible trusted source, obtain the files through Valve's official Steam content delivery under an account/package authorized to access Counter-Strike, or obtain written permission / a clearly licensed asset release from the rights holder. If no authorized copy is available, continue with format tooling, public metadata, independently authored replacement assets, and/or a permission request; do not silently substitute an unverified mirror.

## Initial asset scope

The first map pass should use these original map files, when lawfully obtained:

- `cstrike/maps/de_dust2.bsp`
- `cstrike/maps/de_inferno.bsp`

For each BSP, read the worldspawn `wad` key and acquire only the referenced WAD archives from the same verified source/build. Do not assume one global WAD list is correct for every map.

Tuscan is not part of the listed standard Counter-Strike depot map inventory. Treat it as a separately sourced community map: establish the exact author, release/version, and license/permission before using its BSP/WAD/texture assets.

For model work, begin with the exact weapon and player MDLs identified in the verified depot inventory. Record each file's original relative path, byte size, SHA-256, source build/manifest, and acquisition method in a local manifest.

## Local workspace layout

Keep source material outside Git:

```text
work/
  source/
    steam-app-10-build-12934623/
      cstrike/
        maps/
        models/
        *.wad
  extracted/
  working/
  derived/
  reports/
  manifests/
```

Treat `work/source` as read-only. Add it to local Git ignore rules; never commit original game files or extracted proprietary textures. The existing read-only WAD/BSP/MDL inspectors should operate on this source tree and write only to `extracted` and `reports`.

## Integrity and acceptance

For every acquired file:

1. Preserve its original relative path and byte size.
2. Calculate SHA-256 locally.
3. Record the source URL/provider, acquisition date, Steam app/depot/build/manifest where applicable, and whether the file was modified (must be no).
4. Compare file size and, when available, Steam depot hash against the selected manifest. A SHA-256 calculated locally is useful for our own chain of custody; it is not interchangeable with Steam's depot hash.
5. Reject files with unexplained hash/size mismatches, repack markers, unexpected archive contents, or unclear provenance.
6. Keep the original read-only and record all derivatives separately.

A matching filename or plausible screenshot is not proof of authenticity. A map/texture/model enters the production reference set only after provenance and integrity checks pass.
