import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tools.art_pipeline.texture_contact_sheet import render_contact_sheet


class TextureContactSheetTests(unittest.TestCase):
    def test_renders_labeled_grid_from_extraction_report(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            extraction = root / "extracted" / "sample"
            extraction.mkdir(parents=True)
            Image.new("RGBA", (32, 24), (200, 80, 20, 255)).save(extraction / "one.png")
            Image.new("RGBA", (16, 16), (20, 80, 200, 128)).save(extraction / "two.png")
            report = root / "sample.json"
            report.write_text(json.dumps({"source": "sample.wad", "exported": [
                {"index": 0, "name": "ONE", "width": 32, "height": 24, "output": "one.png"},
                {"index": 1, "name": "TWO", "width": 16, "height": 16, "output": "two.png"}
            ]}), encoding="utf-8")
            output = root / "review" / "sheet.png"
            result = render_contact_sheet(report, extraction.parent, output, columns=2,
                                          cell_width=160, cell_height=140)
            self.assertEqual(result["texture_count"], 2)
            self.assertEqual((result["width"], result["height"]), (320, 140))
            self.assertTrue(output.is_file())
            with Image.open(output) as sheet:
                self.assertEqual(sheet.size, (320, 140))

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            extraction = root / "extracted" / "sample"
            extraction.mkdir(parents=True)
            report = root / "sample.json"
            report.write_text(json.dumps({"source": "sample.wad", "exported": [
                {"index": 0, "name": "ESCAPE", "width": 1, "height": 1, "output": "../../outside.png"}
            ]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                render_contact_sheet(report, extraction.parent, root / "sheet.png")


if __name__ == "__main__":
    unittest.main()
