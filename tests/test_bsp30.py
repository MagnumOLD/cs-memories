import struct, tempfile, unittest
from pathlib import Path
from tools.art_pipeline.bsp30 import inspect_bsp, Bsp30Error, LUMP_COUNT, TEXINFO, FACE

def make_bsp(path):
    lumps = [b""] * LUMP_COUNT
    lumps[0] = b'{\\n"classname" "worldspawn"\\n"wad" "halflife.wad;cstrike.wad"\\n}\\0'
    texture = struct.pack("<i", 1) + struct.pack("<i", 8)
    texture += struct.pack("<16sII4I", b"STONE", 64, 64, 40, 0, 0, 0)
    lumps[2] = texture
    lumps[6] = TEXINFO.pack(*([0.0] * 8), 0, 0)
    lumps[7] = FACE.pack(0, 0, 0, 4, 0, bytes(4), -1)
    header_size = 4 + LUMP_COUNT * 8
    offset = header_size
    directory, payload = [], bytearray()
    for lump in lumps:
        directory.append(struct.pack("<ii", offset if lump else 0, len(lump)))
        payload.extend(lump)
        offset += len(lump)
    path.write_bytes(struct.pack("<i", 30) + b"".join(directory) + payload)

class BspTests(unittest.TestCase):
    def test_reads_embedded_texture_usage_and_wad_dependencies(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "de_dust2.bsp"
            make_bsp(path)
            result = inspect_bsp(path)
            self.assertEqual(result["texture_count"], 1)
            self.assertEqual(result["texture_usage"], [{"name": "STONE", "face_reference_count": 1}])
            self.assertEqual(result["required_wad_archives"], ["halflife.wad", "cstrike.wad"])

    def test_rejects_non_goldsrc_version(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.bsp"
            path.write_bytes(struct.pack("<i", 29) + bytes(120))
            with self.assertRaises(Bsp30Error):
                inspect_bsp(path)

if __name__ == "__main__":
    unittest.main()
