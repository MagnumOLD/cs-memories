import copy
import unittest

from tools.art_pipeline.audit_bsp_gameplay import compare_bsp_gameplay, BspGameplayAuditError


BASE_HASH = "15945389528d113562ede0a2c80647ebfa799079ed1c05a25379bcf84e4e9286"


def report(source_hash=BASE_HASH, face_count=5383, vertex_count=6555):
    return {
        "source_sha256": source_hash,
        "bsp_version": 30,
        "texture_count": 44,
        "embedded_texture_count": 15,
        "external_texture_slots": 29,
        "geometry_summary": {
            "face_count": face_count, "vertex_count": vertex_count, "bsp_model_count": 43,
            "world_bounds_from_faces": {"min": [-2048, -2048, -256], "max": [2048, 2048, 512]}
        },
        "entity_summary": {
            "class_counts": {"info_player_start": 20, "info_player_deathmatch": 20,
                             "func_bomb_target": 2, "func_buyzone": 2},
            "player_spawns": ([{"classname": "info_player_start", "origin": [float(i * 16), 0.0, 0.0]}
                               for i in range(20)] +
                              [{"classname": "info_player_deathmatch", "origin": [float(i * 16), 128.0, 0.0]}
                               for i in range(20)]),
            "bomb_targets": [
                {"classname": "func_bomb_target", "model": "*1", "origin": [100.0, 100.0, 0.0],
                 "brush_model": {"model_index": 1, "bounds_min": [0,0,0], "bounds_max": [128,128,64]}},
                {"classname": "func_bomb_target", "model": "*2", "origin": [-100.0, 100.0, 0.0],
                 "brush_model": {"model_index": 2, "bounds_min": [-128,0,0], "bounds_max": [0,128,64]}}
            ],
            "buy_zones": [
                {"classname": "func_buyzone", "model": "*3", "origin": [0.0, 0.0, 0.0],
                 "brush_model": {"model_index": 3, "bounds_min": [-64,-64,0], "bounds_max": [64,64,96]}},
                {"classname": "func_buyzone", "model": "*4", "origin": [256.0, 0.0, 0.0],
                 "brush_model": {"model_index": 4, "bounds_min": [192,-64,0], "bounds_max": [320,64,96]}}
            ]
        }
    }


def manifest():
    return {"approved_baseline": {
        "source_sha256": BASE_HASH,
        "bsp_version": 30,
        "gameplay_coordinate_tolerance": 0.01,
        "expected_counts": {"ct_spawns": 20, "t_spawns": 20, "bomb_targets": 2,
                            "buy_zones": 2, "bsp_models": 43, "faces": 5383,
                            "vertices": 6555, "texture_slots": 44,
                            "embedded_texture_slots": 15, "external_texture_slots": 29}
    }}


class BspGameplayAuditTests(unittest.TestCase):
    def test_identical_gameplay_invariants_pass(self):
        original = report()
        result = compare_bsp_gameplay(original, copy.deepcopy(original), manifest())
        self.assertEqual(result["status"], "passed")
        self.assertTrue(all(item["passed"] for item in result["checks"]))

    def test_allows_render_mesh_complexity_to_change(self):
        original = report()
        candidate = report(face_count=18000, vertex_count=22000)
        result = compare_bsp_gameplay(original, candidate, manifest())
        self.assertEqual(result["status"], "passed")
        self.assertTrue(result["diagnostics"]["face_count_is_diagnostic_only"])
        self.assertTrue(result["diagnostics"]["vertex_count_is_diagnostic_only"])

    def test_rejects_spawn_drift_and_missing_spawn(self):
        original = report()
        candidate = copy.deepcopy(original)
        candidate["entity_summary"]["player_spawns"].pop()
        candidate["entity_summary"]["class_counts"]["info_player_deathmatch"] = 19
        candidate["entity_summary"]["player_spawns"][0]["origin"][0] += 12.0
        result = compare_bsp_gameplay(original, candidate, manifest())
        self.assertEqual(result["status"], "rejected")
        checks = {item["name"]: item for item in result["checks"]}
        self.assertFalse(checks["CT/T spawn counts"]["passed"])
        self.assertFalse(checks["spawn positions and uniqueness"]["passed"])

    def test_rejects_bombsite_or_buyzone_volume_change(self):
        original = report()
        candidate = copy.deepcopy(original)
        candidate["entity_summary"]["bomb_targets"][0]["brush_model"]["bounds_max"][0] += 32
        result = compare_bsp_gameplay(original, candidate, manifest())
        self.assertEqual(result["status"], "rejected")
        checks = {item["name"]: item for item in result["checks"]}
        self.assertFalse(checks["bombsite and buy-zone brush volumes"]["passed"])

    def test_rejects_malformed_manifest_counts_and_tolerance(self):
        original = report()
        bad_counts = manifest()
        bad_counts["approved_baseline"]["expected_counts"]["ct_spawns"] = True
        with self.assertRaisesRegex(BspGameplayAuditError, "expected count"):
            compare_bsp_gameplay(original, original, bad_counts)
        bad_tolerance = manifest()
        bad_tolerance["approved_baseline"]["gameplay_coordinate_tolerance"] = True
        with self.assertRaisesRegex(BspGameplayAuditError, "coordinate_tolerance"):
            compare_bsp_gameplay(original, original, bad_tolerance)

    def test_rejects_wrong_approved_baseline_hash(self):
        with self.assertRaisesRegex(BspGameplayAuditError, "does not match the approved map"):
            compare_bsp_gameplay(report("0" * 64), report(), manifest())

    def test_rejects_duplicate_spawn_positions(self):
        original = report()
        candidate = copy.deepcopy(original)
        candidate["entity_summary"]["player_spawns"][1]["origin"] = [0.0, 0.0, 0.0]
        result = compare_bsp_gameplay(original, candidate, manifest())
        self.assertEqual(result["status"], "rejected")
        checks = {item["name"]: item for item in result["checks"]}
        self.assertFalse(checks["spawn positions and uniqueness"]["passed"])

    def test_rejects_spawn_outside_map_bounds(self):
        original = report()
        candidate = copy.deepcopy(original)
        candidate["entity_summary"]["player_spawns"][0]["origin"] = [9000.0, 0.0, 0.0]
        result = compare_bsp_gameplay(original, candidate, manifest())
        self.assertEqual(result["status"], "rejected")
        checks = {item["name"]: item for item in result["checks"]}
        self.assertFalse(checks["spawn positions and uniqueness"]["passed"])

    def test_rejects_unresolved_bombsite_or_buyzone_brush_model(self):
        original = report()
        candidate = copy.deepcopy(original)
        candidate["entity_summary"]["buy_zones"][0].pop("brush_model")
        with self.assertRaisesRegex(BspGameplayAuditError, "no resolved brush_model"):
            compare_bsp_gameplay(original, candidate, manifest())


if __name__ == "__main__":
    unittest.main()
