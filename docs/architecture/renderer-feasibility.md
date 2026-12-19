# Renderer feasibility and integration strategy

**Status:** source-level feasibility assessment; no modern renderer has been implemented yet.

## Executive decision

Xash3D FWGS exposes a renderer-module boundary. The engine core loads a renderer implementation through a versioned renderer interface, while the repository contains separate OpenGL, software, and null renderers. This gives Counter-Strike: Memories a realistic isolation boundary for graphics work without rewriting the GoldSrc-compatible runtime first.

The recommended first implementation is **an optional shader-capable fork of the existing OpenGL renderer**, kept behind the existing renderer-module boundary and retaining the legacy rendering path as a fallback. A fully independent Vulkan backend should not be the first milestone: the engine-facing renderer contract is inherited from a legacy engine and must be audited for API assumptions before choosing a lower-level graphics API.

This is a feasibility decision, not a claim that upstream Xash3D already has PBR, Vulkan, physically based materials, modern shadowing, or a ready-made shader pipeline.

## Verified upstream architecture

The pinned engine source is Xash3D FWGS commit `8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c`.

Relevant upstream source locations:

- [Renderer interface](https://github.com/FWGS/xash3d-fwgs/blob/8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c/engine/ref_api.h) — versioned engine/renderer contract.
- [Renderer lifecycle manager](https://github.com/FWGS/xash3d-fwgs/blob/8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c/engine/client/dll_int/ref_common.c) — renderer loading and interface exchange.
- [OpenGL renderer](https://github.com/FWGS/xash3d-fwgs/tree/8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c/ref/gl) — hardware rendering path.
- [Software renderer](https://github.com/FWGS/xash3d-fwgs/tree/8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c/ref/soft) — compatibility/reference fallback.
- [Null renderer](https://github.com/FWGS/xash3d-fwgs/tree/8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c/ref/null) — headless backend.
- [Client-facing render API](https://github.com/FWGS/xash3d-fwgs/blob/8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c/common/render_api.h) — extension surface exposed to client code.

Upstream release notes also document the separation of the OpenGL renderer into a `ref_gl` library and support for multiple rendering APIs. The architecture is therefore modular at the renderer boundary; that does not mean every backend has equivalent features.

## Integration options

### Option A — extend the existing OpenGL renderer (recommended first)

Advantages:
- preserves the established GoldSrc world, model, lightmap, decal, and transparency paths;
- allows shader-based materials to be introduced incrementally;
- keeps the legacy path available for unsupported hardware and old assets;
- minimizes the number of engine-core and ABI changes.

Risks:
- parts of the existing renderer may rely on fixed-function state and legacy material assumptions;
- modern passes must coexist with BSP lightmaps, dynamic lights, water, decals, particles, studio models, and translucent surfaces;
- renderer internals are tightly coupled to Xash3D data structures and must be kept synchronized with the pinned upstream revision.

### Option B — a separate renderer module

Advantages:
- isolates experimental graphics code and allows explicit backend selection;
- can be developed without destabilizing the compatibility renderer;
- makes rollback straightforward.

Risks:
- the complete renderer interface must be implemented, not just a world-surface shader;
- a new module still receives legacy engine data and must correctly reproduce all required behavior;
- a separate module does not automatically provide Vulkan or remove the compatibility constraints of the interface.

**Decision:** begin with an optional shader path inside a project-owned renderer fork. Keep the standard OpenGL and software renderers intact. Re-evaluate a separate backend only after the material and scene contracts are proven.

## Target rendering architecture

1. **GoldSrc compatibility input:** BSP, MDL, WAD, entity, lightmap, and legacy texture data remain the authoritative gameplay and fallback inputs.
2. **Project asset metadata:** the draft [material sidecar schema](../art-pipeline/material-sidecar.schema.json) maps original asset identifiers and exact source hashes to authored base-color/normal/roughness/metalness/height/AO channels, color spaces, normal-map convention, UV landmarks, and legacy fallback. No proprietary source asset is copied into the public repository.
3. **Material resolver:** resolves optional base-color, tangent-space normal, roughness, metalness, ambient-occlusion, and height inputs. Missing channels fall back to legacy rendering.
4. **Legacy-compatible scene path:** original BSP surfaces, lightmaps, decals, water, sprites, and studio models continue to render when no project material is available.
5. **Optional modern passes:** material shading first; then controlled shadowing, ambient occlusion, reflections, and post-processing as separate measured features.
6. **Diagnostics:** per-pass GPU time, CPU submission time, draw calls, texture memory, shader fallback counts, and frame-time percentiles.

Height data must initially be treated as a material input for parallax or normal reconstruction experiments, not as permission to alter collision or gameplay geometry. True displacement is deferred until BSP surface mapping, collision separation, and silhouette validation are reliable.

## Fidelity and gameplay invariants

- BSP collision, player movement, spawn positions, bombsite volumes, buy zones, and line-of-sight behavior remain authoritative.
- Visual mesh replacements may add detail but cannot silently change passage widths, cover, sight lines, or player-scale proportions.
- Original texture landmarks (cracks, chips, scratches, wear, markings) retain their source UV correspondence and must pass the asset landmark review.
- Original model skeletons, hitboxes, attachment points, animation timing, and per-frame motion are regression inputs.
- Lighting and post-processing may improve readability but must not hide silhouettes, obscure targets, or introduce competitive visual advantages that change gameplay.
- Every modern feature must have a legacy fallback and a measurable performance budget.

## Implementation gates

| Gate | Deliverable | Acceptance condition |
|---|---|---|
| R0 — pinned baseline | reproducible renderer build and runtime capture | pinned engine loads the approved Dust2 baseline with the original renderer |
| R1 — renderer fork | project-owned OpenGL renderer build | same map/model scene renders through the fork; legacy output remains selectable |
| R2 — material sidecars | manifest schema and resolver | one test material resolves correctly; absent channels fall back without visual corruption |
| R3 — shader material | base color + normal + roughness path | stable lighting, correct UVs/tangents, no gameplay or asset-source mutation |
| R4 — lighting | shadow/AO/reflection experiments | per-feature toggles, visual review, GPU/CPU timing, fallback behavior |
| R5 — release gate | compatibility and performance report | no renderer crash, no map regression, measured frame-time and memory budget |

## Pinned-source API audit — 2026-12-19

The pinned checkout was inspected directly. The renderer lifecycle path is implemented in
`engine/client/dll_int/ref_common.c` (not `engine/client/ref_common.c`):

- The engine resolves the renderer's `GetRefAPI` export and negotiates `REF_API_VERSION` before calling renderer initialization.
- The pinned `engine/ref_api.h` declares `REF_API_VERSION 20`; the renderer contract includes `R_Init`, `R_RenderScene`, `GL_LoadTextureFromBuffer`, and the renderer-owned `R_FillRenderAPI` / `R_FillTriAPI` callbacks.
- The client render extension in `common/render_api.h` declares `CL_RENDER_INTERFACE_VERSION 37`. This is a separate interface version and must not be confused with the renderer-module API version.
- The OpenGL module enters video initialization through `R_Init` in `ref/gl/gl_opengl.c`, requesting the `REF_GL` context.
- World and brush surface submission is concentrated in `ref/gl/gl_rsurf.c` (`R_DrawWorld`, `R_DrawBrushModel`); scene orchestration is in `ref/gl/gl_rmain.c`; texture binding and draw submission helpers are in `ref/gl/gl_backend.c`.
- The pinned OpenGL path still contains compatibility-profile immediate-mode calls (`pglBegin` / `pglEnd`) in world-surface and 2D drawing code, alongside buffer-based draw calls. A core-profile-only rewrite cannot be assumed to work without a broader compatibility audit.

These findings refine the initial architecture choice: prototype shader work at the existing OpenGL renderer boundary, first with a compatibility context and a tightly scoped surface/material path. Do not change the renderer ABI or request a core-only context as part of the first prototype. Instrument and preserve the existing BSP lightmap, decal, translucent-surface, water, sprite, and studio-model paths. Exact shader insertion points and state ownership still require a compile-tested branch before implementation.

## Explicitly unproven

- No PBR renderer is present in upstream Xash3D by virtue of selecting it as the engine.
- No Vulkan renderer has been built or validated for this project.
- No shader-based Dust2 scene has been implemented yet.
- No performance or input-latency claim can be made until a runnable project build and repeatable test scene exist.
- The pinned revision's exact interface and build-system details must be checked from the pinned checkout before modifying renderer code; current upstream documentation is not a substitute for that compile-time audit.

## Research references

- [Xash3D FWGS renderer system overview](https://deepwiki.com/FWGS/xash3d-fwgs/3-rendering-system) — secondary architectural overview identifying the renderer lifecycle manager, versioned interface, and OpenGL/software/null modules.
- [Upstream renderer API header](https://github.com/FWGS/xash3d-fwgs/blob/8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c/engine/ref_api.h).
- [Upstream client render API header](https://github.com/FWGS/xash3d-fwgs/blob/8bf7e770d8ca5d78392c5f7543dfbbd4a390ad3c/common/render_api.h).
- [Upstream release notes](https://github.com/FWGS/xash3d-fwgs/releases) — renderer modularization and separate OpenGL renderer library are documented upstream.
