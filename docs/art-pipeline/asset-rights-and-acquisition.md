# Asset rights and acquisition status

This document separates technical provenance from permission to use, modify, and redistribute assets. A file being downloadable, listed in a public depot manifest, or included in a non-commercial project does not by itself grant those rights.

## Current decision

| Asset group | Technical source identified | Permission status | Production decision |
|---|---|---|---|
| Counter-Strike retail maps and shared assets (Dust2, Inferno, WADs, MDLs) | Valve Steam app 10 / depot 11; SteamDB provides an inventory reference | No project-specific written permission established | Do not import into public Git, publish derivatives, or treat depot visibility as a license. Keep format tooling and independently authored work moving. |
| Tuscan (CS 1.6 release) | GameBanana page credits Colin "Brute" Volrath and lists a downloadable release | The page reports CC BY-NC-ND 4.0 | Do not share or distribute adapted material under that license. Obtain separate written permission for the project's intended release, or find a release with terms that explicitly allow sharing derivatives. |
| Tuscan (CS:S release) | Separate GameBanana page | Also reports CC BY-NC-ND 4.0 | Do not assume permission for the 1.6 release; assess each version independently. |
| Unverified mirrors / repacks | Various third-party sites | Provenance and redistribution authority unknown | Reject as trusted production sources. |

## Valve content: what Steam access does and does not establish

The Steam Subscriber Agreement grants a personal, non-commercial license to access and use Steam content. Its restrictions section separately prohibits copying, modifying, and creating derivative works from content without Valve's prior written consent, except where the agreement, applicable subscription terms, or law permits otherwise.

The current Subscriber Agreement also contains separate provisions for Valve Developer Tools (section 2.C) and non-commercial Fan Art incorporating Valve game content (section 2.D). Those provisions may be relevant, but their scope is not self-evidently broad enough to settle this project's exact case: a standalone GoldSrc-derived game that substantially modifies and may distribute derivatives of Counter-Strike maps, models, and textures. Valve's Steamworks page describing a default policy for **Source Engine** mods is likewise scoped to Source Engine games/mods. None of these provisions should be stretched into blanket permission for this project without a written clarification from Valve.

Therefore:

- Steam ownership or the ability to download a depot is not, by itself, proof that this project may publish modified Valve assets.
- SteamDB's depot inventory and manifest identifiers establish useful technical reference data, not a license and not a Valve-hosted download.
- SteamCMD may be used by an account that is authorized to access the relevant app/depot to obtain files without installing the graphical game client. This is a technical acquisition route only; it does not expand the account's license.
- Never ask the user to disclose Steam credentials, Steam Guard codes, session cookies, or account tokens in chat.
- Before any Valve-derived assets or derivatives are distributed, obtain written permission or identify an explicit license/policy that clearly covers this exact project and distribution model. If permission is not available, use original replacement assets and keep the proprietary references out of the release.

Official references:
- Steam Subscriber Agreement, especially sections 2.A, 2.C, 2.D, 2.F, and 2.G: https://store.steampowered.com/subscriber_agreement/
- Valve Support request portal (ask for the request to be routed to the appropriate licensing/legal contact): https://help.steampowered.com/
- Valve Steamworks guidance for Source Engine mods (scope-limited; not a blanket GoldSrc permission): https://partner.steamgames.com/doc/sdk/uploading/distributing_source_engine
- Counter-Strike app/depot inventory (third-party index, not a license): https://steamdb.info/app/10/depots/
- Depot 11 manifest inventory: https://steamdb.info/depot/11/manifests/

## Tuscan: version-specific rights

The GameBanana Counter-Strike 1.6 page identifies Colin "Brute" Volrath as the original author and displays a CC BY-NC-ND 4.0 license. The separate Counter-Strike: Source page also displays CC BY-NC-ND 4.0. The "ND" condition does not permit sharing adapted material under that license. It does not prohibit making a private adaptation that is not shared, but it blocks distributing the upgraded map under that license. Non-commercial intent does not remove that restriction.

References:
- CS 1.6 release page and displayed license: https://gamebanana.com/mods/85281
- CS:S release page and displayed license: https://gamebanana.com/mods/104453
- Historical interview with Colin "Brute" Volrath confirming his authorship of Tuscan and mentioning his mapping sites: https://www.vakarm.net/news/read/Rencontre-avec-Brute/3971/2.html

The interview is a historical attribution/contact lead, not proof that the old personal websites are still active or that Colin controls every component of every release. The rights holder for each component/version still needs confirmation.

Required before including an upgraded Tuscan in any project build shared with others:
1. Identify the exact release/version and the actual rights holder(s) for its map geometry, textures, sounds, and any third-party components.
2. Obtain written permission that expressly allows modification and the intended private/public distribution of derivatives, or locate a different version with an explicit derivative-friendly license.
3. Confirm whether the author controls the map geometry and each included texture, sound, and other third-party component; request permission from all relevant rights holders.
4. Preserve attribution and any additional conditions required by the permission/license.
5. Keep the source package out of this repository unless redistribution is expressly allowed.

A download mirror marked "proprietary" is not a substitute for permission and is not an approved source.

## Practical next steps

1. Continue the asset pipeline using synthetic fixtures and independently authored test assets; this work does not require proprietary game files.
2. For Dust2 and Inferno, request written clarification from Valve before committing to a derivative-asset release strategy. A locally authorized SteamCMD download can later be used for technical inspection only if the account is entitled to the content and the applicable terms permit the intended handling.
3. For Tuscan, seek direct written permission from the author/rightsholder. Until then, keep it marked blocked.
4. Record every approved asset with its exact version, source, permission evidence, original path, byte size, and SHA-256 in a local manifest. Do not put proprietary source files or unlicensed derivatives in the public repository.
