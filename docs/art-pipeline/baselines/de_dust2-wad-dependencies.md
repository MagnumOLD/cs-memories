# de_dust2 WAD dependencies — online source candidates

This document records public source locations for the three WAD files named by the accepted Dust2 BSP. These are **candidate downloads**, not yet accepted source assets. Do not copy them into the immutable baseline or treat filenames alone as proof of identity.

## 1. `halflife.wad`

- Candidate direct file: https://raw.githubusercontent.com/raub/valve_addon/master/halflife.wad
- Repository page: https://github.com/raub/valve_addon/blob/master/halflife.wad
- Reported size: approximately 37.6 MB.
- Independent installation-manifest SHA-256: `38ababf773463fdf6133005d13e543098fc42392b458057f239469b764691300` (listed for `valve/halflife.wad` in the FreeHL GOTY install checksum manifest).
- Alternate archive source: https://superjer.com/wad.php (page links to `wads.zip`; legacy HTTP download URL is listed there).

## 2. `decals.wad`

- Direct candidate: https://cs16.weba.ru/cs16_files/decals.wad
- Directory listing: https://cs16.weba.ru/cs16_files/
- Listed size: 937.5 KiB.
- Independent Half-Life GOTY install-manifest SHA-256: `17726e8174729011c7ea4e1e37b4ccfe7a9aa4abb82c2aaca87872cbe0c106d0`.
- A separate CS 1.6 content index reports a 937.5 KiB `decals.wad` with SHA-256 prefix `c9e852b60197`; this is a distinct candidate identity until the full digest is checked. Do not silently substitute one for the other.
- Alternate archive page: https://files.hl2go.com/downloads/cs1-6/maps/wad-files/decals-wad/

## 3. `cs_dust.wad`

- Direct candidate: https://cs16.weba.ru/cs16_files/cs_dust.wad
- Directory listing: https://cs16.weba.ru/cs16_files/
- Listed size: approximately 1.0 MB.
- Alternate download page: https://hl2go.com/downloads/cs1-6/maps/wad-files/cs-dust-wad/
- Another archive listing: https://gamer-lab.com/eng/wad_goldsrc/cs_dust.wad
- A CS 1.6 content index reports a 1.0 MB `cs_dust.wad` with SHA-256 prefix `f6f5b83318d5`; the full digest still needs to be obtained from the downloaded bytes.

## Validation required before use

1. Download each file into a temporary work directory; never overwrite or alter the accepted BSP/NAV/RES.
2. Confirm WAD3 signature, directory bounds, lump bounds, texture dimensions, and palette/mip data.
3. Calculate SHA-256 locally and record the full digest, byte size, download URL, and retrieval date.
4. Compare the WAD texture names against the 29 external texture slots in the accepted BSP. A filename match is not enough: verify dimensions and actual texture data.
5. Where two candidates differ, compare their texture inventories and hashes. Prefer the version whose entries resolve the accepted BSP slots without unexpected substitutions.
6. Keep downloaded WADs outside the public source repository unless redistribution rights are independently established. The repo should contain metadata/reports, not Valve's binary WAD archives.

## External BSP texture slots to resolve

`+0~fifties_lgt2`, `+a~fifties_lgt2`, `aaatrigger`, `black`, `clip`, `generic011`, `sky`, `white`, `-0csSandWall`, `-0Sand`, `-1csSandWall`, `-1Sand`, `-2Sand`, `-3Sand`, `MltryCrteSd`, `MltryCrteSd2`, `MltryCrteTp`, `SandCCrete`, `SandCrtLrgSd`, `SandCrtLrgTp`, `SandCrtSmSd`, `SandCrtSmTp`, `SandRoad`, `SandRoadTgtA`, `SandRoadTgtB`, `SandTrim`, `SandWllDoor`, `SandWllDoor2`, `SandWllWndw`.

The 15 textures embedded in the BSP remain the authoritative in-map copies and must not be replaced by WAD variants.
