import struct, tempfile, unittest, hashlib
from pathlib import Path
from tools.art_pipeline.bsp30 import inspect_bsp, Bsp30Error, LUMP_COUNT, TEXINFO, FACE, _point_contents

def make_bsp(path, entity_blob=None, model_blob=None):
    lumps = [b""] * LUMP_COUNT
    lumps[0] = entity_blob or b'{\n"classname" "worldspawn"\n"wad" "halflife.wad;cstrike.wad"\n}\0'
    embedded_offset = 12
    width = height = 64
    mip_sizes = [64 * 64, 32 * 32, 16 * 16, 8 * 8]
    mip_offsets = []
    cursor = 40
    for size in mip_sizes:
        mip_offsets.append(cursor)
        cursor += size
    embedded = struct.pack(
        "<16sII4I", b"STONE", width, height, *mip_offsets
    ) + bytes(sum(mip_sizes))
    external_offset = embedded_offset + len(embedded)
    external = struct.pack("<16sII4I", b"BRICK_WAD", 128, 128, 0, 0, 0, 0)
    texture = (
        struct.pack("<i", 2)
        + struct.pack("<2i", embedded_offset, external_offset)
        + embedded
        + external
    )
    lumps[1] = struct.pack("<4fi", 0, 0, 1, 0, 2)
    lumps[2] = texture
    lumps[3] = struct.pack("<9f", 0,0,0, 64,0,0, 64,64,0)
    lumps[5] = struct.pack("<i2h6h2H", 0, -1, -1, -64,-64,-64, 64,64,64, 0,1)
    lumps[9] = struct.pack("<i2h", 0, -1, -1)
    lumps[10] = struct.pack("<ii6h2H4B", -1, -1, -64,-64,-64, 64,64,64, 0,0, 0,0,0,0)
    lumps[6] = TEXINFO.pack(1,0,0,0, 0,1,0,0, 0,0)
    lumps[7] = FACE.pack(0, 0, 0, 3, 0, bytes(4), -1)
    lumps[12] = struct.pack("<6H", 0,1, 1,2, 2,0)
    lumps[13] = struct.pack("<3i", 0,1,2)
    lumps[14] = model_blob or b""
    header_size = 4 + LUMP_COUNT * 8
    offset, directory, payload = header_size, [], bytearray()
    for lump in lumps:
        directory.append(struct.pack("<ii", offset if lump else 0, len(lump)))
        payload.extend(lump)
        offset += len(lump)
    path.write_bytes(struct.pack("<i", 30) + b"".join(directory) + payload)

class BspTests(unittest.TestCase):
    def test_reads_embedded_texture_usage_wad_dependencies_and_uvs(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "de_dust2.bsp"
            make_bsp(path)
            result = inspect_bsp(path)
            self.assertEqual(result["texture_count"], 2)
            self.assertEqual(result["source_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(result["geometry_summary"]["vertex_count"], 3)
            self.assertEqual(result["geometry_summary"]["bsp_model_count"], 0)
            self.assertEqual(result["embedded_texture_count"], 1)
            self.assertEqual(result["external_texture_slots"], 1)
            self.assertEqual(result["external_face_reference_count"], 0)
            self.assertEqual(result["external_texture_names"], ["BRICK_WAD"])
            self.assertEqual(result["texture_usage"], [
                {"name": "STONE", "face_reference_count": 1},
            ])
            self.assertEqual(result["textures"][1]["face_reference_count"], 0)
            self.assertEqual(result["required_wad_archives"], ["halflife.wad", "cstrike.wad"])
            mapping = result["face_texture_mappings"][0]
            self.assertEqual(mapping["texture_name"], "STONE")
            self.assertTrue(result["textures"][0]["embedded"])
            self.assertFalse(result["textures"][1]["embedded"])
            self.assertEqual(result["textures"][1]["storage"], "external_wad")
            self.assertEqual(mapping["vertices"][0]["uv_wrapped"], [0.0, 0.0])
            self.assertEqual(mapping["vertices"][1]["uv_wrapped"], [0.0, 0.0])
            self.assertEqual(mapping["texture_mins_16"], [0, 0])
            self.assertEqual(mapping["polygon_area"], 2048.0)
            self.assertEqual(mapping["polygon_vertex_average"], [42.666667, 21.333333, 0.0])
            self.assertEqual(result["geometry_summary"]["face_count"], 1)
            self.assertEqual(result["geometry_summary"]["world_bounds_from_faces"]["max"], [64.0, 64.0, 0.0])

    def test_summarizes_player_spawns_and_bomb_targets(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "entities.bsp"
            entities = (b'{ "classname" "worldspawn" "wad" "halflife.wad" }'
                        b'{ "classname" "info_player_start" "origin" "100 200 300" }'
                        b'{ "classname" "info_player_deathmatch" "origin" "-100 0 16" }'
                        b'{ "classname" "func_bomb_target" "origin" "500 600 0" }\0')
            make_bsp(path, entities)
            result = inspect_bsp(path)
            summary = result["entity_summary"]
            self.assertEqual(summary["total"], 4)
            self.assertEqual(summary["class_counts"]["info_player_start"], 1)
            self.assertEqual(len(summary["player_spawns"]), 2)
            self.assertEqual(summary["bomb_targets"][0]["origin"], [500.0, 600.0, 0.0])

    def test_resolves_bombsite_and_buyzone_brush_model_bounds(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "brush-entities.bsp"
            entities = (b'{ "classname" "worldspawn" }'
                        b'{ "classname" "func_bomb_target" "model" "*1" }'
                        b'{ "classname" "func_buyzone" "model" "*0" }\0')
            world_model = struct.pack("<9f7i", -64,-32,0, 64,32,96, 0,0,0, 0,0,0,0, 0,0,1)
            brush_model = struct.pack("<9f7i", -64,-32,0, 64,32,96, 0,0,0, 0,0,0,0, 0,0,1)
            make_bsp(path, entities, world_model + brush_model)
            summary = inspect_bsp(path)["entity_summary"]
            self.assertEqual(summary["bomb_targets"][0]["brush_model"]["bounds_min"], [-64.0,-32.0,0.0])
            self.assertEqual(summary["buy_zones"][0]["brush_model"]["bounds_max"], [64.0,32.0,96.0])

    def test_point_contents_uses_expanded_collision_hull(self):
        planes = [(0.0, 0.0, 1.0, 0.0, 2)]
        clipnodes = [(0, -2, -1)]
        self.assertEqual(_point_contents(0, [0.0, 0.0, 1.0], planes, clipnodes), -2)
        self.assertEqual(_point_contents(0, [0.0, 0.0, -1.0], planes, clipnodes), -1)
        self.assertEqual(_point_contents(-3, [0.0, 0.0, 0.0], planes, clipnodes), -3)

    def test_reports_player_spawn_contents_for_collision_hulls(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "spawn-contents.bsp"
            entities = (
                b'{\n"classname" "worldspawn"\n}\n'
                b'{\n"classname" "info_player_start"\n"origin" "0 0 1"\n}\n'
                b'{\n"classname" "info_player_deathmatch"\n"origin" "0 0 -1"\n}\0'
            )
            model = struct.pack(
                "<9f7i",
                -64,-64,-64, 64,64,64, 0,0,0,
                0,0,0,0, 1,0,1,
            )
            make_bsp(path, entity_blob=entities, model_blob=model)
            data = bytearray(path.read_bytes())
            clipnode_offset = struct.unpack_from("<i", data, 4 + 9 * 8)[0]
            struct.pack_into("<i2h", data, clipnode_offset, 0, -2, -1)
            path.write_bytes(data)
            result = inspect_bsp(path)
            audit = result["entity_summary"]["spawn_collision_audit"]
            self.assertEqual(audit["tested_spawn_count"], 2)
            self.assertEqual(audit["solid_spawn_count_by_hull"]["1"], 1)
            self.assertEqual(audit["spawns"][0]["hull_contents"]["1"], -2)
            self.assertEqual(audit["spawns"][1]["hull_contents"]["1"], -1)

    def test_reports_collision_hull_structure(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "collision.bsp"
            make_bsp(path)
            result = inspect_bsp(path)
            collision = result["collision_summary"]
            self.assertEqual(collision["plane_count"], 1)
            self.assertEqual(collision["render_node_count"], 1)
            self.assertEqual(collision["clipnode_count"], 1)
            self.assertEqual(collision["leaf_count"], 1)
            self.assertEqual(collision["hulls"][0]["reachable_node_count"], 0)
            self.assertEqual(collision["hulls"][1]["reachable_node_count"], 0)

    def test_rejects_out_of_range_clipnode_child(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad-clipnode.bsp"
            make_bsp(path)
            data = bytearray(path.read_bytes())
            clipnode_offset = struct.unpack_from("<i", data, 4 + 9 * 8)[0]
            struct.pack_into("<i2h", data, clipnode_offset, 0, 4, -1)
            path.write_bytes(data)
            with self.assertRaisesRegex(Bsp30Error, "missing child clipnode"):
                inspect_bsp(path)

    def test_rejects_clipnode_cycles_reachable_from_model_hull(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "clipnode-cycle.bsp"
            model = struct.pack("<9f7i", *(0.0 for _ in range(9)), 0,0,0,0,1,0,1)
            make_bsp(path, model_blob=model)
            data = bytearray(path.read_bytes())
            clipnode_offset = struct.unpack_from("<i", data, 4 + 9 * 8)[0]
            struct.pack_into("<i2h", data, clipnode_offset, 0, 0, -1)
            path.write_bytes(data)
            with self.assertRaisesRegex(Bsp30Error, "contains a cycle"):
                inspect_bsp(path)

    def test_rejects_invalid_model_collision_headnode(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad-headnode.bsp"
            model = struct.pack("<9f7i", *(0.0 for _ in range(9)), 0, 5,0,0,1,0,1)
            make_bsp(path, model_blob=model)
            with self.assertRaisesRegex(Bsp30Error, "hull 1 references missing node"):
                inspect_bsp(path)

    def test_rejects_non_finite_world_vertex(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "nan.bsp"
            make_bsp(path)
            data = bytearray(path.read_bytes())
            header_size = 4 + LUMP_COUNT * 8
            vertex_lump_offset = struct.unpack_from("<i", data, 4 + 3 * 8)[0]
            struct.pack_into("<f", data, vertex_lump_offset, float("nan"))
            path.write_bytes(data)
            with self.assertRaisesRegex(Bsp30Error, "non-finite coordinates"):
                inspect_bsp(path)

    def test_rejects_non_goldsrc_version(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.bsp"
            path.write_bytes(struct.pack("<i", 29) + bytes(120))
            with self.assertRaises(Bsp30Error):
                inspect_bsp(path)

if __name__ == "__main__":
    unittest.main()
