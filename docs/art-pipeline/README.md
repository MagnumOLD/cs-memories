# Asset pipeline workspace

This directory defines the non-destructive asset workflow for Counter-Strike: Memories.

## Required per-asset record

Use [asset-manifest.schema.json](asset-manifest.schema.json) to validate each asset manifest. Start from [asset-manifest.template.json](asset-manifest.template.json), replace every example value, and save one manifest beside the derivative's project metadata.

The manifest records:
- exact source provenance and SHA-256;
- critical visual landmarks and their coordinate system;
- derivative output and transformation method;
- explicit validation checks and evidence.

The template is illustrative only. Never copy its placeholder hash or example landmarks into a real asset record.

## Workspace separation

Keep three distinct areas in the local production workspace:

1. **Source reference** — read-only files from the user's lawful local installation. Never commit these proprietary files.
2. **Working project** — editable source project, landmark annotations, UV correspondence, procedural settings, and review captures.
3. **Derived output** — newly authored game-ready textures, models, materials, and other outputs.

Do not overwrite source references. Public repository commits may include manifests, scripts, authored project files, and original work created for this project, but must not contain proprietary source assets unless redistribution rights are explicitly established.

## Review gate

A derivative cannot be marked passed until critical landmarks are accounted for, visual comparison evidence exists, and the asset has been checked in its actual game context. A more realistic result that relocates or removes an original identifying detail fails review.
