import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "docs" / "art-pipeline" / "material-sidecar.schema.json"
TEMPLATE_PATH = ROOT / "docs" / "art-pipeline" / "SandRoadTgt.material.template.json"


class MaterialSidecarSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.template = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(cls.schema)
        cls.validator = Draft202012Validator(cls.schema)

    def test_source_locked_template_matches_schema(self):
        errors = list(self.validator.iter_errors(self.template))
        self.assertEqual(errors, [])

    def test_rejects_wrong_base_color_space(self):
        value = copy.deepcopy(self.template)
        value["maps"]["base_color"]["color_space"] = "linear"
        self.assertTrue(list(self.validator.iter_errors(value)))

    def test_rejects_invalid_tangent_normal_convention(self):
        value = copy.deepcopy(self.template)
        value["maps"]["normal"] = {
            "path": "derived/normal.png", "sha256": "0" * 64, "format": "png",
            "color_space": "linear", "space": "tangent", "y_axis": "unknown"
        }
        self.assertTrue(list(self.validator.iter_errors(value)))

    def test_rejects_parent_directory_map_paths(self):
        value = copy.deepcopy(self.template)
        value["maps"]["base_color"]["path"] = "../outside.png"
        self.assertTrue(list(self.validator.iter_errors(value)))


if __name__ == "__main__":
    unittest.main()
