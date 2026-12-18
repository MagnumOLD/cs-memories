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
