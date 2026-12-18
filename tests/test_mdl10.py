import struct, tempfile, unittest
from pathlib import Path
from tools.art_pipeline.mdl10 import inspect_mdl, MdlError, HEADER_SIZE, TEXTURE_RECORD

class MdlTests(unittest.TestCase):
    def make_mdl(self, path):
        data = bytearray(HEADER_SIZE)
        struct.pack_into("<4si", data, 0, b"IDST", 10)
        data[8:72] = b"v_test.mdl".ljust(64, bytes([0]))
        texture_table = HEADER_SIZE
        pixels_offset = texture_table + TEXTURE_RECORD.size
        width = height = 2
        palette_offset = pixels_offset + width * height
        struct.pack_into("<i", data, 72, palette_offset + 2 + 256 * 3)
        struct.pack_into("<3i", data, 180, 1, texture_table, 0)
        data.extend(TEXTURE_RECORD.pack(b"TEST", 0, width, height, pixels_offset))
        data.extend(bytes([0, 1, 2, 3]))
        data.extend(struct.pack("<H", 256))
        data.extend(bytes([i % 256 for i in range(256 * 3)]))
        path.write_bytes(data)

    def test_inspects_and_exports_embedded_texture(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.mdl"
            out = Path(temp) / "textures"
            self.make_mdl(path)
            result = inspect_mdl(path, out)
            self.assertEqual(result["model_name"], "v_test.mdl")
            self.assertEqual(result["embedded_texture_count"], 1)
            self.assertEqual(result["textures"][0]["name"], "TEST")
            self.assertTrue((out / "0000_TEST.png").exists())
            with Image.open(out / "0000_TEST.png") as image:
                self.assertEqual(image.size, (2, 2))

    def test_rejects_invalid_header(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.mdl"
            path.write_bytes(b"bad")
            with self.assertRaises(MdlError):
                inspect_mdl(path)

    # Keep the fixed-size studio header intact when assigning the 64-byte model-name field.\n\nif __name__ == "__main__":
    unittest.main()
