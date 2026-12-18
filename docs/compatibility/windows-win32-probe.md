# Windows Win32 compatibility probe

Date: 2026-12-18

## Successful independent builds

The following GitHub Actions runs completed successfully in this repository:

- Xash3D FWGS Windows x64 + Win32: [run 50384088619](https://github.com/MagnumOLD/cs-memories/actions/runs/50384088619).
  - Pinned upstream engine commit: `8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c`.
  - Win32 artifact: `xash3d-fwgs-windows-win32`, artifact ID `17266356022`.
  - x64 artifact: `xash3d-fwgs-windows-x64`, artifact ID `17266465862`.
- ReGameDLL_CS Windows Win32 + Linux x64: [run 50384399701](https://github.com/MagnumOLD/cs-memories/actions/runs/50384399701).
  - Pinned GameDLL release: `5.30.0.814`.
  - Windows artifact: `regamedll-cs-windows-win32`, artifact ID `17265398443`.
  - Linux artifact: `regamedll-cs-linux-x64-xash`, artifact ID `17266160850`.

All four jobs succeeded. The Windows ReGameDLL validation inspected the PE32 export table and confirmed the required GoldSrc entry points: `GiveFnptrsToDll`, `GetEntityAPI`, and `GetNewDLLFunctions`.

## Local artifact inspection

The two Windows Win32 artifacts were downloaded and inspected in the working environment:

- Xash3D contains `xash3d.exe`, `xash.dll`, `ref_gl.dll`, `filesystem_stdio.dll`, `menu.dll`, `vgui.dll`, `mdldec.exe`, `xrcon-tui.exe`, and `valve/extras.pk3`.
- ReGameDLL contains `cstrike/dlls/mp.dll`.
- PE inspection with `file` confirmed the client executable, engine DLLs, renderer DLL and GameDLL are all PE32 / Intel i386.
- Independent inspection of `mp.dll` confirmed the three required GoldSrc exports. Its direct imports are `KERNEL32.dll` and `USER32.dll`.

This establishes a consistent x86 binary set and expected GameDLL entry points. It does **not** establish that the engine successfully loads the GameDLL or that a playable Counter-Strike session starts.

## Reproducible package assembly

Workflow [`.github/workflows/engine-probe.yml`](../../.github/workflows/engine-probe.yml) now builds the Win32 Xash3D client and matching ReGameDLL from pinned upstream sources in the same job. The resulting `xash3d-fwgs-windows-win32` artifact is already a combined runtime directory. Workflow [`.github/workflows/package-win32-probe.yml`](../../.github/workflows/package-win32-probe.yml) consumes that single artifact, validates required files and PE architecture, adds a compatibility notice and publishes `cs-memories-win32-compatibility-probe`. It runs automatically after a successful engine compatibility probe or can be dispatched manually with `engine_run_id`.

## Remaining compatibility gates

1. Launch the Win32 engine in a Windows environment.
2. Supply legally obtained local Counter-Strike 1.6 resources; they are not stored in this repository or included in the probe artifact.
3. Confirm Xash3D loads `cstrike/dlls/mp.dll` without ABI or symbol errors.
4. Load `de_dust2`, then validate models, textures, sounds, player movement, weapons, round flow and basic bot/gameplay behavior.
5. Keep the engine choice provisional until these runtime tests pass.

The x64 client and Linux x64 GameDLL are separate platform artifacts; do not combine them into a Windows runtime package.

## Assembled Windows package

The package assembly workflow completed successfully:

- Run: [50385689140](https://github.com/MagnumOLD/cs-memories/actions/runs/50385689140)
- Artifact: `cs-memories-win32-compatibility-probe`, ID `17266156398`, approximately 25.5 MB.
- The artifact was downloaded and inspected locally. It contains 20 files, including the x86 engine executable, engine/renderer/filesystem/menu DLLs, and `cstrike/dlls/mp.dll`.
- A second independent PE inspection confirmed that `xash3d.exe`, `xash.dll`, `ref_gl.dll`, and `mp.dll` are all PE32 / Intel i386. The three required GoldSrc GameDLL exports are present in `mp.dll`.

The package workflow's required-file and architecture validation passed. This remains a compatibility probe package, not a playable release.


## Current parallel build pipeline (2026-12-19)

The engine compatibility workflow now runs three independent platform jobs in parallel:

- Windows x64: upstream Xash3D client build and engine tests.
- Windows Win32: upstream Xash3D client, matching ReGameDLL_CS Win32 build, engine tests and PE architecture validation.
- Linux x64: upstream Xash3D client, matching ReGameDLL_CS build with `XASH_COMPAT=ON`, engine tests and ELF architecture validation.

The Linux and Windows package workflows now consume the combined artifacts from the same engine run instead of requiring separately selected engine and GameDLL run IDs. This prevents accidental mixing of artifacts from different source revisions or CI runs.

Latest full matrix run: [50387723386](https://github.com/MagnumOLD/cs-memories/actions/runs/50387723386). Its three platform jobs were still compiling when this note was written; no success is claimed for that run yet.

The package workflows validate file presence and architecture. They still do not launch the client or prove runtime GameDLL loading. That requires an external local copy of legally obtained CS 1.6 resources, which must not be committed or included in public artifacts.
