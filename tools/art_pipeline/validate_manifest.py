"""Validate asset manifests and optional local source/derivative hashes."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
from jsonschema import Draft202012Validator

def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def validate(manifest_path: Path, schema_path: Path) -> list[str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = [f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
              for e in Draft202012Validator(schema).iter_errors(manifest)]
    base = manifest_path.parent
    for section, path_key, hash_key in (
        ("source_reference", "local_file", "sha256"),
        ("derivative", "local_file", "sha256")
    ):
        item = manifest.get(section, {})
        local_file, expected = item.get(path_key), item.get(hash_key)
        if local_file and expected and not errors:
            path = (base / local_file).resolve()
            if not path.is_file():
                errors.append(f"{section}.{path_key}: file not found: {path}")
            elif file_hash(path).lower() != expected.lower():
                errors.append(f"{section}.{hash_key}: does not match local file")
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(description="Validate one asset manifest.")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--schema", type=Path, default=Path("docs/art-pipeline/asset-manifest.schema.json"))
    args = parser.parse_args()
    errors = validate(args.manifest, args.schema)
    if errors:
        print("\\n".join(errors))
        return 1
    print(f"PASS: {args.manifest}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
