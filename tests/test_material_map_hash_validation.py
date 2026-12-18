import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.art_pipeline.validate_manifest import validate


class MaterialMapHashValidationTests(unittest.TestCase):
    def _fixture(self, root: Path):
        schema = root / "schema.json"
        schema.write_text(json.dumps({"type": "object"}), encoding="utf-8")
        payload = b"small deterministic material map"
        map_path = root / "maps" / "base.png"
        map_path.parent.mkdir()
        map_path.write_bytes(payload)
        manifest = root / "material.json"
        manifest.write_text(json.dumps({
            "maps": {"base_color": {
                "path": "maps/base.png",
                "sha256": hashlib.sha256(payload).hexdigest(),
                "format": "png"
            }}
        }), encoding="utf-8")
        return manifest, schema, map_path, payload

    def test_verifies_material_map_file_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest, schema, _, _ = self._fixture(Path(temp))
            self.assertEqual(validate(manifest, schema, verify_material_maps=True), [])

    def test_detects_material_map_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest, schema, map_path, _ = self._fixture(Path(temp))
            map_path.write_bytes(b"modified")
            errors = validate(manifest, schema, verify_material_maps=True)
            self.assertTrue(any("maps.base_color.sha256" in error for error in errors))

    def test_rejects_material_map_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest, schema, _, _ = self._fixture(Path(temp))
            data = json.loads(manifest.read_text(encoding="utf-8"))
            data["maps"]["base_color"]["path"] = "../outside.png"
            manifest.write_text(json.dumps(data), encoding="utf-8")
            errors = validate(manifest, schema, verify_material_maps=True)
            self.assertTrue(any("path escapes manifest directory" in error for error in errors))

    def test_template_validation_does_not_require_unbuilt_maps(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest, schema, map_path, _ = self._fixture(Path(temp))
            map_path.unlink()
            self.assertEqual(validate(manifest, schema, verify_material_maps=False), [])
            errors = validate(manifest, schema, verify_material_maps=True)
            self.assertTrue(any("file not found" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
