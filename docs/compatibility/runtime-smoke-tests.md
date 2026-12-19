# Runtime smoke-test scope

The engine build workflow now has a bounded installed-client startup probe on all three target configurations:

- Windows Win32 and Windows x64: start the installed `xash3d.exe` with `-help +quit`; accept either a clean process exit or a process that remains alive for the five-second startup window, then terminate it.
- Linux x64: run the installed `xash3d` under Xvfb with `-help +quit`; accept a clean exit or survival through the eight-second timeout window.
- CI creates only an empty temporary `valve/liblist.gam` marker. It does not download, copy, or redistribute proprietary game content.

Latest verified matrix: [engine compatibility probe 50411338249](https://github.com/MagnumOLD/cs-memories/actions/runs/50411338249) completed the installed-client smoke step on Linux x64, Windows x64, and Windows Win32. Windows processes survived the five-second liveness window; Linux returned a clean exit code under Xvfb.

The same run published three engine-only artifacts: `xash3d-fwgs-linux-x64`, `xash3d-fwgs-windows-x64`, and `xash3d-fwgs-windows-win32`. They do not contain the approved Dust2 map or constitute a complete game package.

This is deliberately a **process-start/liveness gate**, not a game-runtime acceptance test. It can catch missing executables, loader failures, immediate crashes, and some startup regressions. It does not prove that the engine loaded a real BSP, WAD, ReGameDLL, renderer scene, or playable match.

## Remaining runtime gates

1. Stage the user-approved Dust2 BSP and the required WADs locally without committing proprietary assets.
2. Launch the client with the approved game directory and verify BSP version, external texture resolution, and GameDLL loading.
3. Capture a deterministic frame and inspect world surfaces, lightmaps, decals, models, and sky.
4. Verify player spawn, movement, collision, bombsite and buy-zone behavior against the approved BSP gameplay invariant report.
5. Start a local match and exercise round, buy, weapon, and bot flows.

A successful process-start probe must never be reported as a successful map load or a playable game.

## Dust2 full-runtime gate — 2026-12-19

The approved BSP and three WAD inputs are successfully staged and audited in CI. The BSP↔WAD reconciliation and baseline gameplay self-audit pass; this is source validation only.

**A real Xash3D dedicated-server map load has now been observed in CI run 50422078962.** The log shows that Xash3D opened the expected ReGameDLL library `cstrike/dlls/cs_amd64.so`, opened the approved `cstrike/maps/de_dust2.bsp`, entered `Spawn Server: de_dust2`, started the 4-player server, and reported `level loaded at 0.75 sec`. The job was nevertheless marked failed because the old fatal-error detector treated non-fatal missing-model messages as a failed map load. Those messages are a genuine asset-completeness warning, but they do not negate the observed BSP/GameDLL/server initialization.

The detector was narrowed in commit `7274c2b4d52cd0a9420855fd065d0971c40c0543` so missing-model warnings are not classified as fatal GameDLL/map/WAD initialization errors. The follow-up run 50422811618 (commit `d5b43332190dc0754a217c50044f62d50688c08e`) completed successfully. Its log confirms ReGameDLL and Dust2 BSP load, `4 player server started`, and `level loaded at 0.90 sec`; the runtime acceptance gate is now green for dedicated-server map initialization.

The staged runtime still lacks a complete Counter-Strike client asset set. The log reports missing player, weapon, and sprite models. SteamCMD anonymous app 90 supplies Valve-published Half-Life dedicated-server content, not a complete Counter-Strike client installation. Therefore the current evidence proves server-side BSP loading and GameDLL initialization, **not** a complete visual client scene, correct rendering, or a playable match with original models.

Do not fill this gap with unverified mirrors or repacks. A complete visual/runtime test requires legally obtained game assets under a documented permission basis. Steam ownership or technical download access alone does not establish permission to redistribute modified Valve assets. Do not ask the user to provide Steam credentials, Steam Guard codes, cookies, or session tokens.

**Current status:** approved BSP/WAD source audit passed; Xash3D/ReGameDLL dedicated-server map initialization passed in Run 48; complete original client-asset loading, visual rendering, collision/navigation regression and playable-match validation remain unproven.


## Runtime missing-client-asset inventory — 2026-12-19

Run 48's staged runtime log contains **142 unique missing model/sprite paths**. The inventory is:
- 9 player models;
- 18 shield models;
- 29 view-weapon models;
- 34 world-weapon/equipment models;
- 30 player-held weapon models;
- 3 shell-effect models;
- 19 sprites.

These are missing from the deliberately incomplete CI staging directory used for the dedicated-server probe. They are **not** evidence that a complete licensed Counter-Strike client installation lacks the files. The earlier app 90 invocation omitted the `cstrike` mod selection and the staging copy; Run 55 now tests the corrected official app 90 `cstrike` path. The new `tools.art_pipeline.audit_runtime_missing_assets` parser emits a deduplicated, categorized JSON inventory from the runtime log; the Dust2 workflow publishes that report with the other diagnostics. The inventory is a completeness aid, not proof of visual rendering.


## Dust2 runtime update — 2026-12-19

The earlier Run 48 count of 142 missing model/sprite paths was caused by incomplete CI staging, not proof that app 90 lacked those assets. The workflow now explicitly selects the Counter-Strike mod, copies the official `hlds/cstrike` tree into the temporary runtime, and restores the pinned ReGameDLL after staging. In the generic client render log, the original player models, weapon models and sprites are enumerated without `Could not load model` warnings.

A dedicated Xash3D/ReGameDLL map load passed in [Run 83](https://github.com/MagnumOLD/cs-memories/actions/runs/50427320025): the engine opened `cs_amd64.so` and the approved Dust2 BSP, spawned the map, started the 4-player server and reported `level loaded`.

For a renderer-only client test, CI builds a temporary 64-bit generic client module from pinned [FWGS/hlsdk-portable](https://github.com/FWGS/hlsdk-portable/tree/b562490665c48d273f352d62228577cd003c4d92). This module is never shipped and is not the Counter-Strike client. It has loaded Dust2, connected to the local server and exercised the renderer; its generic Half-Life HUD does not understand CS-specific messages such as Money, RoundTime and ScoreAttrib. The screenshot capture gate passed in Run 86; see the renderer screenshot section below. No screenshot or proprietary game binary is uploaded as a workflow artifact.

The original 32-bit CS client module was also tested with the pinned i386 Xash3D build. Its `libsteam_api.so` and SDL dependencies resolve, and the module is opened, but it crashes during `HUD_Init` in `BuyPresetManager::Reset / KeyValues::operator new`. GDB confirms `EAX=0` when the client dereferences the result of `keyvalues()`: the expected KeyValues system pointer is null. This narrows the failure to a KeyValues interface initialization/compatibility gap, not a missing shared library. The original x64 CS client module is not available in the staged content. Thus current evidence is engine/BSP scene initialization, not a fully functional original CS client or playable match.

The old 142-path inventory should be read as a record of the incomplete Run 48 staging only. The new client-side inventory is generated from the actual client render log and is published separately from the dedicated-server log.


## Renderer screenshot gate — passed 2026-12-19

[Run 86](https://github.com/MagnumOLD/cs-memories/actions/runs/50427828127) passed the x64 Xash3D renderer smoke gate using a disposable generic client module built from pinned FWGS HLSDK commit `b562490665c48d273f352d62228577cd003c4d92`.

Positive evidence:
- OpenGL 4.6 Compatibility context and `libref_gl.so` initialized.
- The temporary `client_amd64.so` was opened by Xash3D.
- The approved `de_dust2.bsp` and `cs_amd64.so` were opened.
- Dust2 reached `level loaded`; the client connected to the local server.
- A 1280×720 screenshot was captured after map sign-on. Pixel checks rejected blank/low-variation frames. Screenshot SHA-256: `e32992f32210807ff01fa0b5fa731d6c8f3de5ff4eb98b63782197780990c7ed`.
- Client-side missing model/sprite inventory: 0.

The screenshot and temporary generic client binary were removed from the runner and were not uploaded. The HLSDK client is only a renderer test harness: it does not implement Counter-Strike-specific HUD messages (Money, RoundTime, ScoreAttrib, Crosshair, etc.) and is not shipped.

The original 32-bit CS client diagnostic in the same run confirms a separate compatibility failure: the original `client.so` opens, OpenGL/VGUI and all dynamic dependencies initialize, but it crashes during `HUD_Init` at `BuyPresetManager::Reset / KeyValues::operator new`. GDB shows the `keyvalues()` result is null (`EAX=0` at dereference). The original x64 CS client module is absent. Thus renderer/BSP scene loading is now proven, but the original CS client, CS HUD, weapon behavior and a playable match are not.

Source inspection of the pinned Xash3D FWGS VGUI path narrows this further: `engine/client/vgui/vgui_draw.c` exposes the VGUI drawing/input callbacks and `VGUI_EngineMalloc`, while `VGui_Startup` only invokes the optional client startup callback when the support module provides one. The support API path inspected here does not expose a Valve `KeyValuesSystem` initialization handoff. This is consistent with the null `keyvalues()` result observed in GDB. The likely compatibility gap is the missing KeyValues system bridge expected by the protected Steam CS client; no unverified patch has been applied.


The client log also reports that `maps/de_dust2.nav` is absent. This does not block the GoldSrc BSP scene load; bot/navigation behavior remains unverified and must not be inferred from this renderer smoke test.


## Static player spawn clearance — passed 2026-12-19

The BSP inspector now traverses the GoldSrc expanded collision clip-hulls at every player spawn entity origin. A dedicated CI validator requires the approved 40 CT/T spawn points to be outside `CONTENTS_SOLID` for BSP hull 1 (standing player) and hull 2 (crouched player).

The approved Dust2 source reports:
- 40/40 spawn origins tested;
- hull 1: 40 `CONTENTS_EMPTY`, 0 solid;
- hull 2: 40 `CONTENTS_EMPTY`, 0 solid;
- hull 3 is also recorded for diagnostics and is empty at all 40 spawn origins.

The gate is part of the Dust2 acquisition/audit workflow (Run 93). This is a static point-in-expanded-hull test at spawn origins. It does not validate movement through corridors, jumping, crouching transitions, dynamic collision, line-of-sight, or bot navigation.
