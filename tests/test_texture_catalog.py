import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tools.art_pipeline.texture_catalog import build_texture_catalog


class TextureCatalogTests(unittest.TestCase):
    def _fixture(self, root: Path):
        extracted = root / "extracted" / "sample"
        extracted.mkdir(parents=True)
        image = Image.new("RGB", (32, 32), (120, 80, 40))
        ImageDraw.Draw(image).line((2, 2, 29, 29), fill=(240, 230, 200), width=3)
        image.save(extracted / "wall.png")
        report = root / "sample.json"
        report.write_text(json.dumps({
            "source": "sample.wad",
            "exported": [{"index": 0, "name": "WALL", "width": 32,
                          "height": 32, "output": "wall.png"}]
        }), encoding="utf-8")
        return extracted.parent, report

    def test_builds_source_hashes_and_metrics_without_modifying_texture(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            extraction_root, report = self._fixture(root)
            before = (extraction_root / "sample" / "wall.png").read_bytes()
            result = build_texture_catalog([report], extraction_root)
            self.assertEqual(result["texture_count"], 1)
            texture = result["textures"][0]
            self.assertEqual((texture["width"], texture["height"]), (32, 32))
            self.assertEqual(len(texture["source_sha256"]), 64)
            self.assertEqual(len(texture["pixel_sha256"]), 64)
            self.assertEqual(len(texture["dhash64"]), 16)
            self.assertEqual((extraction_root / "sample" / "wall.png").read_bytes(), before)

    def test_reports_near_duplicate_candidates_for_manual_review(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            extraction_root, report = self._fixture(root)
            image = Image.open(extraction_root / "sample" / "wall.png").convert("RGB")
            ImageDraw.Draw(image).point((16, 16), fill=(255, 0, 0))
            image.save(extraction_root / "sample" / "wall_variant.png")
            doc = json.loads(report.read_text(encoding="utf-8"))
            doc["exported"].append({"index": 1, "name": "WALL_VARIANT", "width": 32,
                                   "height": 32, "output": "wall_variant.png"})
            report.write_text(json.dumps(doc), encoding="utf-8")
            result = build_texture_catalog([report], extraction_root, max_hamming=64)
            self.assertEqual(len(result["near_duplicate_candidates"]), 1)
            self.assertTrue(result["near_duplicate_candidates"][0]["review_required"])

    def test_groups_identical_pixel_content_even_when_png_bytes_differ(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            extraction_root, report = self._fixture(root)
            image = Image.open(extraction_root / "sample" / "wall.png").convert("RGBA")
            image.save(extraction_root / "sample" / "wall_copy.png", optimize=True)
            doc = json.loads(report.read_text(encoding="utf-8"))
            doc["exported"].append({"index": 1, "name": "WALL_COPY", "width": 32,
                                   "height": 32, "output": "wall_copy.png"})
            report.write_text(json.dumps(doc), encoding="utf-8")
            result = build_texture_catalog([report], extraction_root)
            self.assertEqual(len(result["exact_file_duplicate_groups"]), 0)
            self.assertEqual(len(result["exact_pixel_duplicate_groups"]), 1)
            self.assertEqual(result["exact_pixel_duplicate_groups"][0],
                             ["sample.wad::WALL", "sample.wad::WALL_COPY"])

    def test_detects_byte_identical_duplicate_pngs_separately(self):
        import shutil
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            extraction_root, report = self._fixture(root)
            shutil.copyfile(extraction_root / "sample" / "wall.png",
                            extraction_root / "sample" / "wall_copy.png")
            doc = json.loads(report.read_text(encoding="utf-8"))
            doc["exported"].append({"index": 1, "name": "WALL_COPY", "width": 32,
                                   "height": 32, "output": "wall_copy.png"})
            report.write_text(json.dumps(doc), encoding="utf-8")
            result = build_texture_catalog([report], extraction_root)
            self.assertEqual(len(result["exact_file_duplicate_groups"]), 1)
            self.assertEqual(len(result["exact_pixel_duplicate_groups"]), 1)

    def test_measures_transparency_coverage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            extraction_root = root / "extracted" / "sample"
            extraction_root.mkdir(parents=True)
            image = Image.new("RGBA", (10, 10), (255, 0, 0, 255))
            for x in range(5):
                for y in range(10):
                    image.putpixel((x, y), (0, 0, 0, 0))
            image.save(extraction_root / "mask.png")
            report = root / "sample.json"
            report.write_text(json.dumps({"source": "sample.wad", "exported": [
                {"index": 0, "name": "MASK", "width": 10, "height": 10, "output": "mask.png"}
            ]}), encoding="utf-8")
            result = build_texture_catalog([report], extraction_root.parent)
            self.assertEqual(result["textures"][0]["non_opaque_pixel_fraction"], 0.5)

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            extraction_root, report = self._fixture(root)
            doc = json.loads(report.read_text(encoding="utf-8"))
            doc["exported"][0]["output"] = "../../outside.png"
            report.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaises(ValueError):
                build_texture_catalog([report], extraction_root)

    def test_rejects_report_dimensions_that_do_not_match_image(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            extraction_root, report = self._fixture(root)
            doc = json.loads(report.read_text(encoding="utf-8"))
            doc["exported"][0]["width"] = 64
            report.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "dimensions disagree"):
                build_texture_catalog([report], extraction_root)


if __name__ == "__main__":
    unittest.main()
