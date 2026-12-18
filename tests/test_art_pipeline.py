from __future__ import annotations
import struct, tempfile, unittest
from pathlib import Path
from PIL import Image
from tools.art_pipeline.wad3 import WAD_HEADER, LUMP_HEADER, MIPTEX_HEADER, decode_miptex, extract_wad3, read_wad3
from tools.art_pipeline.compare_images import compare

def make_miptex(name=b"TEST", width=8, height=8, pixel_index=1):
    mip0 = MIPTEX_HEADER.size
    mip1 = mip0 + width * height
    mip2 = mip1 + (width // 2) * (height // 2)
    mip3 = mip2 + (width // 4) * (height // 4)
    palette_pos = mip3 + (width // 8) * (height // 8)
    payload = bytes([pixel_index] * (width * height))
    payload += bytes([1] * ((width // 2) * (height // 2)))
    payload += bytes([1] * ((width // 4) * (height // 4)))
    payload += bytes([1] * ((width // 8) * (height // 8)))
    palette = bytearray()
    for i in range(256):
        palette.extend((i, 255-i, i//2))
    return MIPTEX_HEADER.pack(name.ljust(16, b"\0"), width, height, mip0, mip1, mip2, mip3) + payload + struct.pack("<H", 256) + palette

def make_wad(path):
    mip = make_miptex()
    directory = WAD_HEADER.size + len(mip)
    lump = LUMP_HEADER.pack(WAD_HEADER.size, len(mip), len(mip), 0x43, 0, 0, b"TEST")
    path.write_bytes(WAD_HEADER.pack(b"WAD3", 1, directory) + mip + lump)

class WadTests(unittest.TestCase):
    def test_decode_palette_and_pixels(self):
        name, width, height, pixels, palette = decode_miptex(make_miptex())
        self.assertEqual((name, width, height), ("TEST", 8, 8))
        self.assertEqual(len(pixels), 64)
        self.assertEqual(len(palette), 768)

    def test_extract_and_leave_archive_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            wad = root / "sample.wad"
            make_wad(wad)
            before = wad.read_bytes()
            report = extract_wad3(wad, root / "out")
            self.assertEqual(report["exported_count"], 1)
            self.assertEqual(wad.read_bytes(), before)
            with Image.open(root / "out" / "0000_TEST.png") as image:
                self.assertEqual(image.size, (8, 8))

    def test_masked_texture_keeps_palette_transparency(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mip = make_miptex(name=b"{MASK", pixel_index=255)
            directory = WAD_HEADER.size + len(mip)
            lump = LUMP_HEADER.pack(WAD_HEADER.size, len(mip), len(mip), 0x43, 0, 0, b"{MASK")
            wad = root / "masked.wad"
            wad.write_bytes(WAD_HEADER.pack(b"WAD3", 1, directory) + mip + lump)
            extract_wad3(wad, root / "out")
            with Image.open(root / "out" / "0000_{MASK.png") as image:
                self.assertEqual(image.info.get("transparency"), 255)

    def test_preserves_animated_texture_name_but_sanitizes_png_filename(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            name = b"+0~fifties_lgt2"
            mip = make_miptex(name=name)
            directory = WAD_HEADER.size + len(mip)
            lump = LUMP_HEADER.pack(WAD_HEADER.size, len(mip), len(mip), 0x43, 0, 0, name)
            wad = root / "animated.wad"
            wad.write_bytes(WAD_HEADER.pack(b"WAD3", 1, directory) + mip + lump)
            entries = read_wad3(wad)
            self.assertEqual(entries[0]["name"], "+0~fifties_lgt2")
            self.assertEqual(decode_miptex(mip)[0], "+0~fifties_lgt2")
            report = extract_wad3(wad, root / "out")
            self.assertEqual(report["exported"][0]["name"], "+0~fifties_lgt2")
            self.assertEqual(report["exported"][0]["output"], "0000__0_fifties_lgt2.png")
            self.assertTrue((root / "out" / "0000__0_fifties_lgt2.png").is_file())

    def test_reject_bad_signature(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.wad"
            path.write_bytes(b"NOPE" + bytes(32))
            with self.assertRaises(ValueError):
                read_wad3(path)

class CompareTests(unittest.TestCase):
    def test_comparison_artifacts_and_source_integrity(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative = root / "source.png", root / "derivative.png"
            Image.new("RGB", (16, 16), (90, 100, 110)).save(source)
            Image.new("RGB", (32, 32), (90, 100, 110)).save(derivative)
            before = source.read_bytes(), derivative.read_bytes()
            result = compare(source, derivative, root / "review")
            self.assertTrue(result["derivative_resized_for_comparison"])
            self.assertEqual((source.read_bytes(), derivative.read_bytes()), before)
            self.assertTrue((root / "review" / "overlay.png").is_file())

if __name__ == "__main__":
    unittest.main()
