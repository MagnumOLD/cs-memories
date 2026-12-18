import unittest

from tools.art_pipeline.audit_wad_catalog import audit_catalog


class AuditWadCatalogTests(unittest.TestCase):
    def setUp(self):
        self.bsp = {
            "source": "de_dust2.bsp",
            "bsp_version": 30,
            "external_face_reference_count": 15,
            "textures": [
                {"index": 0, "name": "SandWall", "external": True, "width": 128, "height": 128, "face_reference_count": 5},
                {"index": 1, "name": "CRATE", "storage": "external_wad", "width": 64, "height": 64, "face_reference_count": 7},
                {"index": 2, "name": None, "embedded": False, "face_reference_count": 3},
                {"index": 3, "name": "embedded", "embedded": True},
            ],
        }
        self.wads = [
            {"source": "cs_dust.wad", "source_bytes": 100, "exported_count": 2, "skipped": [],
             "exported": [
                 {"name": "sandwall", "width": 128, "height": 128},
                 {"name": "crate", "width": 64, "height": 64},
                 {"name": "Unused", "width": 32, "height": 32},
             ]},
        ]

    def test_complete_case_insensitive_match(self):
        report = audit_catalog(self.bsp, self.wads)
        self.assertEqual(report["status"], "incomplete")  # unnamed external slot remains unresolved
        self.assertEqual(report["matched_texture_count"], 2)
        self.assertEqual(report["missing_texture_names"], [])
        self.assertEqual(report["unused_wad_texture_names"], ["unused"])
        self.assertEqual(report["external_face_reference_count"], 15)
        self.assertEqual(report["matched_external_face_reference_count"], 12)
        self.assertEqual(report["unresolved_external_face_references"], 3)

    def test_missing_texture_is_reported(self):
        self.wads[0]["exported"] = self.wads[0]["exported"][:1]
        report = audit_catalog(self.bsp, self.wads)
        self.assertEqual(report["missing_texture_names"], ["crate"])
        self.assertEqual(report["unresolved_external_face_references"], 10)

    def test_dimension_conflict_is_reported(self):
        self.wads[0]["exported"][0]["width"] = 256
        report = audit_catalog(self.bsp, self.wads)
        self.assertIn("sandwall", report["dimension_conflicts"])

    def test_duplicate_wad_names_are_reported(self):
        self.wads.append({"source": "other.wad", "exported": [{"name": "SANDWALL", "width": 128, "height": 128}]})
        report = audit_catalog(self.bsp, self.wads)
        self.assertEqual(report["duplicate_wad_texture_names"]["sandwall"], ["cs_dust.wad", "other.wad"])

    def test_preserves_goldsrc_animated_texture_name_markers(self):
        bsp = {
            "bsp_version": 30,
            "textures": [
                {"index": 0, "name": "+0~fifties_lgt2", "external": True, "width": 16, "height": 16},
                {"index": 1, "name": "+a~fifties_lgt2", "external": True, "width": 16, "height": 16}
            ]
        }
        wads = [{"source": "halflife.wad", "exported": [
            {"name": "+0~fifties_lgt2", "width": 16, "height": 16},
            {"name": "+a~fifties_lgt2", "width": 16, "height": 16}
        ]}]
        report = audit_catalog(bsp, wads)
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["matched_texture_count"], 2)
        self.assertEqual(report["missing_texture_names"], [])

    def test_external_face_reference_count_is_distinct_from_unresolved_count(self):
        bsp = {
            "textures": [
                {"index": 0, "name": "USED", "external": True, "face_reference_count": 42},
                {"index": 1, "name": "MISSING", "external": True, "face_reference_count": 9}
            ]
        }
        wads = [{"source": "halflife.wad", "exported": [
            {"name": "USED", "width": 32, "height": 32}
        ]}]
        report = audit_catalog(bsp, wads)
        self.assertEqual(report["external_face_reference_count"], 51)
        self.assertEqual(report["matched_external_face_reference_count"], 42)
        self.assertEqual(report["unresolved_external_face_references"], 9)
        usage = {item["name"]: item for item in report["external_texture_usage"]}
        self.assertEqual(usage["USED"]["status"], "matched")
        self.assertEqual(usage["USED"]["source_wads"], ["halflife.wad"])
        self.assertEqual(usage["USED"]["face_reference_count"], 42)
        self.assertEqual(usage["MISSING"]["status"], "missing")

    def test_aggregates_face_area_world_bounds_and_uv_coverage(self):
        bsp = {
            "textures": [
                {"index": 0, "name": "USED", "external": True, "width": 64, "height": 64,
                 "face_reference_count": 2},
                {"index": 1, "name": "ZERO", "external": True, "width": 16, "height": 16,
                 "face_reference_count": 0}
            ],
            "face_texture_mappings": [
                {"face_index": 10, "miptex_index": 0, "polygon_area": 12.0, "vertices": [
                    {"position": [0.0, 0.0, 0.0], "uv_wrapped": [0.1, 0.2]},
                    {"position": [2.0, 0.0, 0.0], "uv_wrapped": [0.8, 0.2]},
                    {"position": [2.0, 3.0, 0.0], "uv_wrapped": [0.8, 0.9]}
                ]},
                {"face_index": 11, "miptex_index": 0, "polygon_area": 8.0, "vertices": [
                    {"position": [-1.0, 1.0, 1.0], "uv_wrapped": [0.0, 0.0]},
                    {"position": [1.0, 1.0, 1.0], "uv_wrapped": [0.5, 0.0]},
                    {"position": [1.0, 2.0, 1.0], "uv_wrapped": [0.5, 0.5]}
                ]}
            ]
        }
        wads = [{"source": "cs_dust.wad", "exported": [
            {"name": "USED", "width": 64, "height": 64},
            {"name": "ZERO", "width": 16, "height": 16}
        ]}]
        report = audit_catalog(bsp, wads)
        self.assertEqual(report["status"], "complete")
        usage = {item["name"]: item for item in report["external_texture_usage"]}
        self.assertEqual(usage["USED"]["face_mapping_count"], 2)
        self.assertTrue(usage["USED"]["face_mapping_count_matches"])
        self.assertEqual(usage["USED"]["total_polygon_area"], 20.0)
        self.assertEqual(usage["USED"]["world_bounds"],
                         {"min": [-1.0, 0.0, 0.0], "max": [2.0, 3.0, 1.0]})
        self.assertEqual(usage["USED"]["uv_wrapped_bounds"],
                         {"min": [0.0, 0.0], "max": [0.8, 0.9]})
        self.assertIsNone(usage["ZERO"]["world_bounds"])

    def test_empty_external_catalog_is_complete(self):
        report = audit_catalog({"textures": []}, self.wads)
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["external_texture_slot_count"], 0)


if __name__ == "__main__":
    unittest.main()
