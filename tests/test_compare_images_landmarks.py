import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from tools.art_pipeline.compare_images import compare


class TextureLandmarkTests(unittest.TestCase):
    def test_landmark_location_passes_with_small_color_change(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative, manifest = root / "source.png", root / "derivative.png", root / "landmarks.json"
            Image.new("RGB", (100, 100), "black").save(source)
            Image.new("RGB", (100, 100), "white").save(derivative)
            manifest.write_text(json.dumps({"landmarks": [{
                "id": "wall-crack", "source_uv_bbox": [0.1, 0.2, 0.3, 0.4],
                "derivative_uv_bbox": [0.105, 0.2, 0.305, 0.4],
                "max_center_shift": 0.02, "min_iou": 0.8
            }]}), encoding="utf-8")
            result = compare(source, derivative, root / "out", manifest)
            self.assertEqual(result["landmark_status"], "passed")
            self.assertTrue(result["landmarks"][0]["passed"])

    def test_rejects_moved_landmark(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative, manifest = root / "source.png", root / "derivative.png", root / "landmarks.json"
            Image.new("RGB", (64, 64), "black").save(source)
            Image.new("RGB", (64, 64), "black").save(derivative)
            manifest.write_text(json.dumps({"landmarks": [{
                "id": "paint-chip", "source_uv_bbox": [0.1, 0.1, 0.2, 0.2],
                "derivative_uv_bbox": [0.6, 0.6, 0.7, 0.7]
            }]}), encoding="utf-8")
            result = compare(source, derivative, root / "out", manifest)
            self.assertEqual(result["landmark_status"], "rejected")
            self.assertFalse(result["landmarks"][0]["passed"])

    def test_rejects_invalid_uv_bounds(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative, manifest = root / "source.png", root / "derivative.png", root / "landmarks.json"
            Image.new("RGB", (8, 8), "black").save(source)
            Image.new("RGB", (8, 8), "black").save(derivative)
            manifest.write_text(json.dumps({"landmarks": [{
                "id": "bad", "source_uv_bbox": [-0.1, 0, 0.2, 0.2],
                "derivative_uv_bbox": [0, 0, 0.2, 0.2]
            }]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                compare(source, derivative, root / "out", manifest)


if __name__ == "__main__":
    unittest.main()
