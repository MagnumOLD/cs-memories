# Counter-Strike: Memories — workflow performance plan

This document records the approved development workflow strategy. The immutable runtime base `xash3d-runtime-base-v1` remains the source of truth; optimization must not silently change its contents or game behavior.

## Goals

- Prepare the Xash3D + CS16Client + official CS 1.6 environment once.
- Make routine runs perform only the requested game task.
- Avoid repeating already-proven setup, launch, menu navigation, and diagnostics.
- Keep every optimization verifiable and reversible.

## Approved implementation order

1. **Runtime restoration cache.** Cache the expanded runtime base using its pinned SHA-256 as the cache key. On a cache hit, skip the 510 MB release download and extraction. On a miss, download the release asset, verify both its published checksum and the actual ZIP checksum, then expand it. Continue validating critical files after either path.
2. **Fast and full modes.** Add a fast workflow for routine interactive tasks and retain a full validation workflow for integrity and compatibility checks.
3. **Deterministic game automation.** Replace blind fixed delays and fragile input injection with observable state transitions and verified in-engine commands wherever supported. Never treat a command as successful without log/state evidence.
4. **Reusable game state.** Save and restore known-good map, team, model, server configuration, and player position checkpoints where the engine supports it.
5. **Independent tests.** Separate startup, map load, player/model selection, movement/position, and screenshot capture so a passing stage is not needlessly repeated.
6. **Persistent Windows runner evaluation.** Consider a self-hosted persistent Windows runner only after measuring the hosted-runner improvements and reviewing security, availability, maintenance, and cost.

## Safety and change control

- Make all project changes directly on `main`; do not create feature branches or pull requests.
- Do not modify the immutable runtime release as part of routine workflow optimization.
- Preserve the existing full validation path until the fast path has passed repeated real runs.
- Do not remove diagnostics needed to troubleshoot failed stages.
- Measure cold-cache and warm-cache durations separately.
- A cache miss must remain fully functional; cache is an optimization, never a dependency for correctness.

## Current implementation status

- [x] Approved plan recorded.
- [x] Expanded runtime cache added to the selected-stack validation workflow, keyed to the pinned runtime SHA-256.
- [x] Cold-cache run confirmed: download, checksum verification and extraction completed in about 16 seconds; the game-control step later failed independently.
- [x] Explicit `actions/cache/save@v4` step confirmed successful even after the game-control test failed.
- [x] Warm-cache run `50511929765` confirmed a cache hit and skipped the 510 MB download and archive extraction.
- [x] Runtime preparation measured at about 29 seconds on the cold path versus less than 1 second on the warm path (approximately 98% saved on this preparation stage only, not the whole workflow).
- [x] Diagnosed the game-control failure: the hosted runner rejects `SendInput` (returns 0 with Win32 error 0).
- [x] Confirmed that the VGUI preview responds to mouse movement, but a synthetic click did not commit the class choice.
- [x] Identified the timing issue: GoldSrc `wait` pauses one rendered frame; numeric arguments such as `wait 300` do not wait 300 frames.
- [x] Replaced numeric waits with explicit repeated frame waits.
- [x] Confirmed from ReGameDLL_CS source that `jointeam 2` itself enters `Menu_ChooseAppearance`; the extra `menuselect 2` was incorrect and could consume the appearance menu before `joinclass 3`.
- [x] Replaced the incorrect `+jump` with the GoldSrc noclip vertical control `+moveup`.
- [x] Live evidence confirms the horizontal route lands at `(-454, 3464)`; the remaining vertical offset is 68 units and the final view angle needs a small correction.
- [x] Calibrated the route from the live player origin: the previous run overshot horizontally and vertically; the revised movement counts target the measured billboard platform.
- [x] ReGameDLL source confirms the VGUI toggle is `_vgui_menus`; the previous launch argument used the wrong key (`_vgui_old_menus`).
- [x] The latest live frame confirmed the classic menu is active and starts at `Select a team`; the earlier script skipped the required CT selection step.
- [x] Confirmed the dedicated `joinclass` retries still left Urban selected. The classic menu's `menuselect` handler is a server-side `ClientCommand`; the previous attempt omitted the `cmd` forwarding prefix. The script now forwards `cmd menuselect 3` repeatedly after opening the CT appearance menu.
- [ ] Verify player placement on the A-Long billboard using Xash3D entity tools and capture the final live screenshot.
- [x] Remove fragile queued movement-key automation from the screenshot path; use server-side entity placement for a deterministic capture attempt.
- [ ] Reach the A-site advertising structure and capture the requested final screenshot.
- [ ] Add fast routine mode.
- [ ] Add deterministic state-aware game automation.
- [ ] Add reusable checkpoints.
- [ ] Split independent test stages.
- [ ] Evaluate persistent Windows runner.

### A-Long placement verification

The Windows runtime validation parses the player's exact `origin:` line from the `ent_info 1` response (not the earlier `ent_list` summary), so the verified position reflects the applied entity placement.
