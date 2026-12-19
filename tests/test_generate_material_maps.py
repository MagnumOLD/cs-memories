import hashlib
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tools.art_pipeline.generate_material_maps import generate_material_pack


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "docs" / "art-pipeline" / "material-sidecar.schema.json"


class MaterialMapGeneratorTests(unittest.TestCase):
    def _source(self, path: Path) -> str:
        image = Image.new("RGB", (16, 12), (150, 112, 78))
        draw = ImageDraw.Draw(image)
        draw.rectangle((2, 2, 7, 8), fill=(90, 68, 50))
        draw.line((0, 10, 15, 3), fill=(220, 190, 145), width=1)
        image.save(path)
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def test_generates_source_locked_material_pack_and_neutral_maps(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.png"
            original_hash = self._source(source)
            out = root / "material"
            result = generate_material_pack(
                source, out, wad_name="test.wad", wad_sha256="a" * 64,
                texture_name="TEST", material_id="de_dust2/test/stone",
                schema_path=SCHEMA, scale=4
            )
            self.assertEqual(result["source_png_sha256"], original_hash)
            self.assertEqual(result["source_dimensions"], [16, 12])
            self.assertEqual(result["output_dimensions"], [64, 48])
            self.assertEqual(result["validation_status"], "in_progress")
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), original_hash)

            with Image.open(out / "maps" / "base_color.png") as image:
                self.assertEqual(image.size, (64, 48))
            with Image.open(out / "maps" / "normal.png") as image:
                self.assertEqual(image.mode, "RGB")
                self.assertEqual(image.size, (64, 48))
            with Image.open(out / "maps" / "metalness.png") as image:
                self.assertEqual(set(image.getdata()), {0})
            with Image.open(out / "maps" / "ambient_occlusion.png") as image:
                self.assertEqual(set(image.getdata()), {255})
            with Image.open(out / "maps" / "roughness.png") as image:
                values = list(image.getdata())
                self.assertGreaterEqual(min(values), round(0.84 * 255))
                self.assertLessEqual(max(values), round(0.92 * 255))

    def test_generation_is_deterministic(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.png"
            self._source(source)
            common = dict(
                wad_name="test.wad", wad_sha256="b" * 64,
                texture_name="TEST", material_id="de_dust2/test/stone",
                schema_path=SCHEMA, scale=2
            )
            first = generate_material_pack(source, root / "one", **common)
            second = generate_material_pack(source, root / "two", **common)
            self.assertEqual(first["map_sha256"], second["map_sha256"])

    def test_rejects_invalid_wad_hash_before_writing_maps(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.png"
            self._source(source)
            with self.assertRaisesRegex(ValueError, "wad_sha256"):
                generate_material_pack(
                    source, root / "material", wad_name="test.wad",
                    wad_sha256="bad", texture_name="TEST",
                    material_id="de_dust2/test/stone", schema_path=SCHEMA
                )
            self.assertFalse((root / "material" / "maps").exists())


if __name__ == "__main__":
    unittest.main()
