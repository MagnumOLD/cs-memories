import json
import math
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LANDMARK_DIR = ROOT / "docs" / "art-pipeline" / "landmarks" / "de_dust2"
EXPECTED_WAD_SHA256 = "f6f5b83318d5445a0c44b1c783dfcb04dba568e5670c9271cf1f93071787fa19"


class Dust2LandmarkManifestTests(unittest.TestCase):
    def test_all_manifests_are_locked_to_exact_source_texture_hashes(self):
        files = sorted(
            path for path in LANDMARK_DIR.glob("*.json")
            if path.name not in {"expected-bsp-surface-status.json", "collision-baseline.json"}
        )
        self.assertEqual(len(files), 7)
        seen_names = set()
        for path in files:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["texture_name"], path.stem)
            self.assertNotIn(data["texture_name"], seen_names)
            seen_names.add(data["texture_name"])
            self.assertEqual(data["source_wad"], "cs_dust.wad")
            self.assertEqual(data["source_archive_sha256"], EXPECTED_WAD_SHA256)
            for key in ("source_texture_sha256", "source_pixel_sha256"):
                value = data[key]
                self.assertEqual(len(value), 64)
                self.assertTrue(all(char in "0123456789abcdef" for char in value))
            dimensions = data["source_dimensions"]
            self.assertEqual(len(dimensions), 2)
            self.assertTrue(all(isinstance(value, int) and value > 0 for value in dimensions))

    def test_landmark_boxes_and_tolerances_are_valid(self):
        for path in LANDMARK_DIR.glob("*.json"):
            if path.name in {"expected-bsp-surface-status.json", "collision-baseline.json"}:
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(data["landmarks"])
            ids = set()
            for item in data["landmarks"]:
                self.assertNotIn(item["id"], ids)
                ids.add(item["id"])
                for key in ("source_uv_bbox", "derivative_uv_bbox"):
                    box = item[key]
                    self.assertEqual(len(box), 4)
                    self.assertTrue(all(isinstance(value, (int, float)) and math.isfinite(value)
                                        for value in box))
                    self.assertTrue(0 <= box[0] < box[2] <= 1)
                    self.assertTrue(0 <= box[1] < box[3] <= 1)
                self.assertEqual(item["source_uv_bbox"], item["derivative_uv_bbox"])
                self.assertTrue(0 <= item["max_center_shift"] <= 0.05)
                self.assertTrue(0 <= item["min_iou"] <= 1)

    def test_target_texture_variants_keep_their_distinct_marks(self):
        target_a = json.loads((LANDMARK_DIR / "SandRoadTgtA.json").read_text(encoding="utf-8"))
        target_b = json.loads((LANDMARK_DIR / "SandRoadTgtB.json").read_text(encoding="utf-8"))
        ids_a = {item["id"] for item in target_a["landmarks"]}
        ids_b = {item["id"] for item in target_b["landmarks"]}
        self.assertIn("upper-variant-mark", ids_a)
        self.assertNotIn("upper-variant-mark", ids_b)
        self.assertIn("lower-variant-mark", ids_b)
        self.assertNotIn("lower-variant-mark", ids_a)


if __name__ == "__main__":
    unittest.main()
