import unittest

from tools.art_pipeline.match_uv_landmarks import LandmarkMatchError, match_uv_landmarks


def manifest(texture="WALL", bbox=None):
    return {
        "texture_name": texture,
        "source_dimensions": [100, 100],
        "landmarks": [{
            "id": "crack",
            "source_uv_bbox": bbox or [0.4, 0.4, 0.6, 0.6]
        }]
    }


def face(index, name="WALL", coords=None):
    coords = coords or [(20, 20), (80, 20), (80, 80), (20, 80)]
    return {
        "face_index": index,
        "texture_name": name,
        "polygon_area": 100.0,
        "polygon_vertex_average": [10.0, 20.0, 30.0],
        "vertices": [
            {"texture_s": s, "texture_t": t, "position": [float(i), float(i + 1), 0.0]}
            for i, (s, t) in enumerate(coords)
        ]
    }


class UvLandmarkSurfaceMatchTests(unittest.TestCase):
    def test_matches_landmark_region_and_returns_face_identity(self):
        bsp = {"bsp_version": 30, "source_sha256": "a" * 64,
               "face_texture_mappings": [face(7)]}
        result = match_uv_landmarks(bsp, [manifest()])
        item = result["landmarks"][0]
        self.assertEqual(item["status"], "matched")
        self.assertEqual(item["matched_face_indices"], [7])
        self.assertEqual(item["matched_face_count"], 1)
        self.assertEqual(item["tile_intersection_count"], 1)
        self.assertEqual(item["matches"][0]["world_vertex_average"], [10.0, 20.0, 30.0])

    def test_matches_repeated_texture_tile_with_integer_uv_offset(self):
        bsp = {"face_texture_mappings": [face(12, coords=[
            (120, 20), (180, 20), (180, 80), (120, 80)
        ])]}
        result = match_uv_landmarks(bsp, [manifest()])
        match = result["landmarks"][0]["matches"][0]
        self.assertEqual(match["tile_offset"], [1, 0])
        self.assertAlmostEqual(match["landmark_coverage"], 1.0)
        self.assertAlmostEqual(match["overlap_fraction"], 1.0 / 9.0)

    def test_matches_negative_repeat_tile_offsets(self):
        bsp = {"face_texture_mappings": [face(19, coords=[
            (-80, -80), (-20, -80), (-20, -20), (-80, -20)
        ])]}
        result = match_uv_landmarks(bsp, [manifest(bbox=[0.2, 0.2, 0.8, 0.8])])
        match = result["landmarks"][0]["matches"][0]
        self.assertEqual(match["tile_offset"], [-1, -1])
        self.assertAlmostEqual(match["landmark_coverage"], 1.0)

    def test_reports_texture_not_referenced_by_bsp(self):
        result = match_uv_landmarks({"face_texture_mappings": []}, [manifest("NOT_USED")])
        self.assertEqual(result["landmarks"][0]["status"], "texture_not_referenced")
        self.assertEqual(result["unreferenced_texture_landmark_count"], 1)

    def test_distinguishes_declared_but_unused_texture_slot(self):
        bsp = {
            "textures": [{"index": 39, "name": "WALL", "face_reference_count": 0}],
            "face_texture_mappings": []
        }
        result = match_uv_landmarks(bsp, [manifest()])
        item = result["landmarks"][0]
        self.assertEqual(item["status"], "texture_slot_unused")
        self.assertEqual(item["bsp_texture_slot_index"], 39)
        self.assertEqual(item["bsp_slot_face_reference_count"], 0)
        self.assertEqual(result["unused_texture_slot_landmark_count"], 1)

    def test_reports_referenced_texture_without_landmark_surface_overlap(self):
        bsp = {"face_texture_mappings": [face(4, coords=[
            (0, 0), (10, 0), (10, 10), (0, 10)
        ])]}
        result = match_uv_landmarks(bsp, [manifest()])
        self.assertEqual(result["landmarks"][0]["status"], "no_face_uses_landmark_region")

    def test_rejects_invalid_landmark_bounds(self):
        with self.assertRaisesRegex(LandmarkMatchError, "invalid source_uv_bbox"):
            match_uv_landmarks({"face_texture_mappings": []},
                               [manifest(bbox=[0.8, 0.8, 0.2, 0.2])])

    def test_rejects_excessive_repeat_tile_work(self):
        bsp = {"face_texture_mappings": [face(1, coords=[
            (-100000, -100000), (100000, -100000),
            (100000, 100000), (-100000, 100000)
        ])]}
        with self.assertRaisesRegex(LandmarkMatchError, "repeat-tile checks"):
            match_uv_landmarks(bsp, [manifest()])


if __name__ == "__main__":
    unittest.main()
