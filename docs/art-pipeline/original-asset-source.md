# Original Counter-Strike asset source and acquisition

## Technical reference

The canonical public reference for the retail Counter-Strike content is Valve's Steam application:

- Steam app: `10` — Counter-Strike.
- Shared base-content depot: `11` — Counter-Strike Base Content.
- Public depot manifest listed by SteamDB: `3018093494972814332`.
- Public build listed for that depot: `12934623`.

The depot index identifies the original map files `cstrike/maps/de_dust2.bsp` and `cstrike/maps/de_inferno.bsp`, plus the Counter-Strike model tree and WAD archives. SteamDB is an independent inventory/index viewer, not Valve and not an asset redistribution license. Its public inventory is not itself a download endpoint.

References:
- Valve's Counter-Strike Steam store page: https://store.steampowered.com/app/10/counter-strike_1.6/
- SteamDB app/depot inventory: https://steamdb.info/app/10/depots/
- SteamDB depot 11 manifest and file inventory: https://steamdb.info/depot/11/manifests/

## Permission gate

Technical access and copyright permission are separate questions. The Steam Subscriber Agreement grants personal, non-commercial access but also restricts copying, modifying, and creating derivative works without Valve's prior written consent, subject to the agreement, applicable subscription terms, and law. Valve's Steamworks page describing non-commercial mod distribution is specifically scoped to Source Engine mods; do not assume that it grants rights for this GoldSrc-derived standalone project or its asset distribution.

Read [asset rights and acquisition status](asset-rights-and-acquisition.md) before acquiring or processing production assets. No public repository content may include Valve BSP/WAD/MDL files, extracted proprietary textures, or derivatives unless the required rights are established.

## Acquisition policy

Do not use repacked, cracked, modified, or anonymously mirrored game archives as trusted sources. A file being publicly reachable does not establish that its uploader had redistribution rights, that it is unmodified, or that it matches a known Valve build.

SteamCMD can technically download content for an account authorized to access the relevant app/depot without installing the graphical game client. This is only an acquisition mechanism; it does not grant additional rights. Never share Steam credentials, Steam Guard codes, session cookies, or account tokens in chat.

If project permission is not established, continue with format tooling, synthetic fixtures, public metadata, independently authored replacement assets, and permission requests. Do not silently substitute an unverified mirror.

## Initial technical inspection scope

If the necessary permission and authorized access are established, the first map inspection should use:

- `cstrike/maps/de_dust2.bsp`
- `cstrike/maps/de_inferno.bsp`

For each BSP, read the worldspawn `wad` key and identify only the referenced WAD archives from the same verified source/build. Do not assume one global WAD list is correct for every map.

For model work, identify exact weapon and player MDLs from a verified inventory. Record each file's original relative path, byte size, SHA-256, source build/manifest, and acquisition method in a local manifest.

Tuscan is not part of the standard Counter-Strike depot map inventory. Treat each community release separately and require explicit permission that allows derivative work before using it as a production reference. The currently identified GameBanana CS 1.6 and CS:S pages list CC BY-NC-ND 4.0; those terms do not authorize adapted derivatives.

## Local workspace layout

Keep source material outside Git:

```text
work/
  source/
    authorized-counter-strike-reference/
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

For every asset whose use is approved:

1. Preserve its original relative path and byte size.
2. Calculate SHA-256 locally.
3. Record the source URL/provider, acquisition date, Steam app/depot/build/manifest where applicable, permission evidence, and whether the file was modified (must be no).
4. Compare file size and, when available, Steam depot hash against the selected manifest. A SHA-256 calculated locally is useful for our own chain of custody; it is not interchangeable with Steam's depot hash.
5. Reject files with unexplained hash/size mismatches, repack markers, unexpected archive contents, or unclear provenance.
6. Keep the original read-only and record all derivatives separately.

A matching filename or plausible screenshot is not proof of authenticity. A map/texture/model enters the production reference set only after provenance, integrity, and rights checks pass.
