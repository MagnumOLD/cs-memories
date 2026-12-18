import struct, tempfile, unittest
from pathlib import Path
from tools.art_pipeline.mdl_geometry import inspect_mdl_geometry, MdlGeometryError, HEADER_SIZE

class MdlGeometryTests(unittest.TestCase):
    def make_mdl(self, path):
        bodypart_offset = HEADER_SIZE
        model_offset = bodypart_offset + 76
        mesh_offset = model_offset + 112
        vertex_info_offset = mesh_offset + 20
        vertex_offset = vertex_info_offset + 3
        normal_info_offset = vertex_offset + 36
        normal_offset = normal_info_offset + 3
        command_offset = normal_offset + 36
        data = bytearray(command_offset + 2 + 3 * 8 + 2)
        struct.pack_into("<4si", data, 0, b"IDST", 10)
        data[8:72] = b"v_fixture.mdl".ljust(64, bytes([0]))
        struct.pack_into("<2i", data, 204, 1, bodypart_offset)
        struct.pack_into("<64siii", data, bodypart_offset, b"body", 1, 1, model_offset)
        struct.pack_into("<64sif10i", data, model_offset, b"model", 0, 10.0,
                         1, mesh_offset, 3, vertex_info_offset, vertex_offset,
                         3, normal_info_offset, normal_offset, 0, 0)
        struct.pack_into("<5i", data, mesh_offset, 1, command_offset, 0, 3, 0)
        data[vertex_info_offset:vertex_info_offset + 3] = bytes([0, 0, 0])
        struct.pack_into("<9f", data, vertex_offset, 0.0,0.0,0.0, 2.0,0.0,0.0, 0.0,4.0,6.0)
        data[normal_info_offset:normal_info_offset + 3] = bytes([0, 0, 0])
        struct.pack_into("<9f", data, normal_offset, *([0.0] * 9))
        struct.pack_into("<h", data, command_offset, 3)
        struct.pack_into("<12h", data, command_offset + 2, 0,0,0,0, 1,1,16,0, 2,2,16,16)
        struct.pack_into("<h", data, command_offset + 26, 0)
        struct.pack_into("<i", data, 72, len(data))
        path.write_bytes(data)

    def test_decodes_bodypart_mesh_triangle_and_uvs(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.mdl"
            self.make_mdl(path)
            result = inspect_mdl_geometry(path)
            self.assertEqual(result["counts"]["meshes"], 1)
            self.assertEqual(result["counts"]["triangles"], 1)
            tri = result["bodyparts"][0]["models"][0]["meshes"][0]["triangles"][0]
            self.assertEqual([v["s"] for v in tri], [0, 16, 16])
            self.assertEqual([v["t"] for v in tri], [0, 0, 16])
            model = result["bodyparts"][0]["models"][0]
            self.assertEqual(model["vertices_model_space"][1], [2.0, 0.0, 0.0])
            self.assertEqual(model["vertex_bounds_model_space"]["dimensions"], [2.0, 4.0, 6.0])
            self.assertFalse(result["coordinate_policy"]["rescale_applied"])


    def test_decodes_sequence_descriptors(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sequence.mdl"
            self.make_mdl(path)
            data = bytearray(path.read_bytes())
            sequence_offset = len(data)
            descriptor = struct.pack("<32sf10i3f2i6f4i2f2f6i",
                b"idle".ljust(32, b"\0"), 30.0,
                1, 2, 3, 0, 0, 40, 0, 0, 0, 0,
                0.0, 0.0, 0.0, 0, 0,
                -1.0, -2.0, -3.0, 1.0, 2.0, 3.0,
                1, 0, 0, 0, 0.0, 0.0, 0.0, 0.0,
                -1, 0, 0, 0, 0, 0)
            self.assertEqual(len(descriptor), 176)
            data.extend(descriptor)
            struct.pack_into("<2i", data, 164, 1, sequence_offset)
            struct.pack_into("<i", data, 72, len(data))
            path.write_bytes(data)
            result = inspect_mdl_geometry(path)
            self.assertEqual(result["counts"]["sequences"], 1)
            seq = result["sequences"][0]
            self.assertEqual(seq["label"], "idle")
            self.assertEqual(seq["frame_count"], 40)
            self.assertEqual(seq["bounds_min"], [-1.0, -2.0, -3.0])
            self.assertEqual(seq["bounds_max"], [1.0, 2.0, 3.0])
            self.assertEqual(seq["blend_count"], 1)

    def test_decodes_compressed_animation_rle_and_bone_channels(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "animated.mdl"
            self.make_mdl(path)
            data = bytearray(path.read_bytes())
            bone_offset = len(data)
            bone = struct.pack("<32sii6i6f6f", b"root", -1, 0,
                0, 0, 0, 0, 0, 0,
                1.0, 2.0, 3.0, 0.0, 0.0, 0.0,
                0.5, 1.0, 1.0, 0.1, 0.1, 0.1)
            data.extend(bone)
            sequence_offset = len(data)
            descriptor = struct.pack("<32sf10i3f2i6f4i2f2f6i",
                b"walk".ljust(32, b"\\0"), 30.0,
                1, 2, 3, 0, 0, 3, 0, 0, 0, 0,
                0.0, 0.0, 0.0, 0, 0,
                -1.0, -2.0, -3.0, 1.0, 2.0, 3.0,
                1, 176, 0, 0, 0.0, 0.0, 0.0, 0.0,
                -1, 0, 0, 0, 0, 0)
            data.extend(descriptor)
            data.extend(struct.pack("<6H", 12, 0, 0, 0, 0, 0))
            data.extend(struct.pack("<2B2h", 2, 3, 2, 4))
            struct.pack_into("<2i", data, 140, 1, bone_offset)
            struct.pack_into("<2i", data, 164, 1, sequence_offset)
            struct.pack_into("<i", data, 72, len(data))
            path.write_bytes(data)
            result = inspect_mdl_geometry(path)
            animation = result["sequences"][0]["animation"]
            self.assertEqual(animation["status"], "decoded")
            bone_frames = animation["decoded_blends"][0]["bones"][0]
            self.assertEqual(bone_frames["position"][0], [2.0, 3.0, 3.0])
            self.assertEqual(bone_frames["position"][1], [2.0, 2.0, 2.0])
            self.assertEqual(bone_frames["rotation"][0], [0.0, 0.0, 0.0])

    def test_rejects_malformed_animation_rle(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad-animation.mdl"
            self.make_mdl(path)
            data = bytearray(path.read_bytes())
            bone_offset = len(data)
            data.extend(struct.pack("<32sii6i6f6f", b"root", -1, 0,
                0, 0, 0, 0, 0, 0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
                1.0, 1.0, 1.0, 1.0, 1.0, 1.0))
            sequence_offset = len(data)
            descriptor = struct.pack("<32sf10i3f2i6f4i2f2f6i",
                b"bad".ljust(32, b"\\0"), 30.0,
                1, 2, 3, 0, 0, 2, 0, 0, 0, 0,
                0.0, 0.0, 0.0, 0, 0,
                -1.0, -1.0, -1.0, 1.0, 1.0, 1.0,
                1, 176, 0, 0, 0.0, 0.0, 0.0, 0.0,
                -1, 0, 0, 0, 0, 0)
            data.extend(descriptor)
            data.extend(struct.pack("<6H", 12, 0, 0, 0, 0, 0))
            data.extend(struct.pack("<2B", 0, 2))
            struct.pack_into("<2i", data, 140, 1, bone_offset)
            struct.pack_into("<2i", data, 164, 1, sequence_offset)
            struct.pack_into("<i", data, 72, len(data))
            path.write_bytes(data)
            with self.assertRaisesRegex(MdlGeometryError, "invalid animation RLE"):
                inspect_mdl_geometry(path)

    def test_marks_external_sequence_groups_without_misreading_local_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "external-group.mdl"
            self.make_mdl(path)
            data = bytearray(path.read_bytes())
            sequence_offset = len(data)
            descriptor = struct.pack("<32sf10i3f2i6f4i2f2f6i",
                b"external".ljust(32, b"\\0"), 30.0,
                1, 2, 3, 0, 0, 10, 0, 0, 0, 0,
                0.0, 0.0, 0.0, 0, 0,
                -1.0, -1.0, -1.0, 1.0, 1.0, 1.0,
                1, 176, 0, 0, 0.0, 0.0, 0.0, 0.0,
                -1, 1, 0, 0, 0, 0)
            data.extend(descriptor)
            struct.pack_into("<2i", data, 164, 1, sequence_offset)
            struct.pack_into("<i", data, 72, len(data))
            path.write_bytes(data)
            result = inspect_mdl_geometry(path)
            self.assertEqual(result["sequences"][0]["animation"]["status"],
                             "external_sequence_group")

    def test_rejects_out_of_range_normal_index(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad-normal.mdl"
            self.make_mdl(path)
            data = bytearray(path.read_bytes())
            model_offset = HEADER_SIZE + 76
            command_offset = struct.unpack_from("<i", data, model_offset + 112 + 4)[0]
            struct.pack_into("<h", data, command_offset + 2 + 8 + 2, 3)
            path.write_bytes(data)
            with self.assertRaisesRegex(MdlGeometryError, "references normal"):
                inspect_mdl_geometry(path)

    def test_rejects_non_finite_vertex(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "nan-vertex.mdl"
            self.make_mdl(path)
            data = bytearray(path.read_bytes())
            model_offset = HEADER_SIZE + 76
            vertex_offset = struct.unpack_from("<i", data, model_offset + 88)[0]
            struct.pack_into("<f", data, vertex_offset, float("nan"))
            path.write_bytes(data)
            with self.assertRaisesRegex(MdlGeometryError, "non-finite vertex"):
                inspect_mdl_geometry(path)

    def test_rejects_bad_header(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.mdl"
            path.write_bytes(b"not mdl")
            with self.assertRaises(MdlGeometryError):
                inspect_mdl_geometry(path)

if __name__ == "__main__":
    unittest.main()
