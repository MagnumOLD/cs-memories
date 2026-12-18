# Asset rights and acquisition status

This document separates technical provenance from permission to use, modify, and redistribute assets. A file being downloadable, listed in a public depot manifest, or included in a non-commercial project does not by itself grant those rights.

## Current decision

| Asset group | Technical source identified | Permission status | Production decision |
|---|---|---|---|
| Counter-Strike retail maps and shared assets (Dust2, Inferno, WADs, MDLs) | Valve Steam app 10 / depot 11; SteamDB provides an inventory reference | No project-specific written permission established | Do not import into public Git, publish derivatives, or treat depot visibility as a license. Keep format tooling and independently authored work moving. |
| Tuscan (CS 1.6 release) | GameBanana page credits Colin "Brute" Volrath and lists a downloadable release | The page reports CC BY-NC-ND 4.0 | Do not adapt, remix, or publish a derivative under that license. Obtain separate written permission from the rights holder or find a release with terms that explicitly allow derivatives. |
| Tuscan (CS:S release) | Separate GameBanana page | Also reports CC BY-NC-ND 4.0 | Do not assume permission for the 1.6 release; assess each version independently. |
| Unverified mirrors / repacks | Various third-party sites | Provenance and redistribution authority unknown | Reject as trusted production sources. |

## Valve content: what Steam access does and does not establish

The Steam Subscriber Agreement grants a personal, non-commercial license to access and use Steam content. Its restrictions section separately prohibits copying, modifying, and creating derivative works from content without Valve's prior written consent, except where the agreement, applicable subscription terms, or law permits otherwise.

Valve's Steamworks documentation describes a default policy for **Source Engine** mods: non-commercial projects based on the official SDK may be distributed under the stated conditions. That page is specifically about Source Engine games/mods. It must not be treated as automatic permission for a standalone GoldSrc-derived engine or a project that redistributes/derives Counter-Strike assets.

Therefore:

- Steam ownership or the ability to download a depot is not, by itself, proof that this project may publish modified Valve assets.
- SteamDB's depot inventory and manifest identifiers establish useful technical reference data, not a license and not a Valve-hosted download.
- SteamCMD may be used by an account that is authorized to access the relevant app/depot to obtain files without installing the graphical game client. This is a technical acquisition route only; it does not expand the account's license.
- Never ask the user to disclose Steam credentials, Steam Guard codes, session cookies, or account tokens in chat.
- Before any Valve-derived assets or derivatives are distributed, obtain written permission or identify an explicit license/policy that clearly covers this exact project and distribution model. If permission is not available, use original replacement assets and keep the proprietary references out of the release.

Official references:
- Steam Subscriber Agreement, section 2 and section G: https://store.steampowered.com/subscriber_agreement/
- Valve Steamworks guidance for Source Engine mods (scope-limited; not a blanket GoldSrc permission): https://partner.steamgames.com/doc/sdk/uploading/distributing_source_engine
- Counter-Strike app/depot inventory (third-party index, not a license): https://steamdb.info/app/10/depots/
- Depot 11 manifest inventory: https://steamdb.info/depot/11/manifests/

## Tuscan: version-specific rights

The GameBanana Counter-Strike 1.6 page identifies Colin "Brute" Volrath as the original author and displays a CC BY-NC-ND 4.0 license. The separate Counter-Strike: Source page also displays CC BY-NC-ND 4.0. The "ND" condition does not permit distributing adapted material under that license. Non-commercial intent does not remove the no-derivatives condition.

References:
- CS 1.6 release page: https://gamebanana.com/mods/85281
- CS:S release page: https://gamebanana.com/mods/104453

Required before using Tuscan as a source for an upgraded map:
1. Identify the exact release/version and the actual rights holder(s) for its map geometry, textures, sounds, and any third-party components.
2. Obtain written permission that expressly allows modification and the intended private/public distribution of derivatives, or locate a different version with an explicit derivative-friendly license.
3. Preserve attribution and any additional conditions required by the permission/license.
4. Keep the source package out of this repository unless redistribution is expressly allowed.

A download mirror marked "proprietary" is not a substitute for permission and is not an approved source.

## Practical next steps

1. Continue the asset pipeline using synthetic fixtures and independently authored test assets; this work does not require proprietary game files.
2. For Dust2 and Inferno, request written clarification from Valve before committing to a derivative-asset release strategy. A locally authorized SteamCMD download can later be used for technical inspection only if the account is entitled to the content and the applicable terms permit the intended handling.
3. For Tuscan, seek direct written permission from the author/rightsholder. Until then, keep it marked blocked.
4. Record every approved asset with its exact version, source, permission evidence, original path, byte size, and SHA-256 in a local manifest. Do not put proprietary source files or unlicensed derivatives in the public repository.
