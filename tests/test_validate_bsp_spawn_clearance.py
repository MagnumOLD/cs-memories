import copy
import unittest

from tools.art_pipeline.validate_bsp_spawn_clearance import (
    SpawnClearanceError,
    validate_spawn_clearance,
)


class BspSpawnClearanceTests(unittest.TestCase):
    def setUp(self):
        self.report = {
            "entity_summary": {
                "spawn_collision_audit": {
                    "tested_spawn_count": 2,
                    "hulls_tested": [1, 2, 3],
                    "contents_counts_by_hull": {
                        "1": {"-1": 2}, "2": {"-1": 2}, "3": {"-1": 2}
                    },
                    "solid_spawn_count_by_hull": {"1": 0, "2": 0, "3": 0},
                    "spawns": [
                        {"classname": "info_player_start", "origin": [0, 0, 1],
                         "hull_contents": {"1": -1, "2": -1, "3": -1}},
                        {"classname": "info_player_deathmatch", "origin": [0, 0, -1],
                         "hull_contents": {"1": -1, "2": -1, "3": -1}},
                    ],
                }
            }
        }

    def test_accepts_clear_standing_and_crouched_spawns(self):
        result = validate_spawn_clearance(self.report, expected_spawns=2)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["standing_hull_solid_spawn_count"], 0)
        self.assertEqual(result["crouched_hull_solid_spawn_count"], 0)

    def test_rejects_spawn_inside_solid_standing_hull(self):
        report = copy.deepcopy(self.report)
        report["entity_summary"]["spawn_collision_audit"]["spawns"][0]["hull_contents"]["1"] = -2
        report["entity_summary"]["spawn_collision_audit"]["solid_spawn_count_by_hull"]["1"] = 1
        with self.assertRaisesRegex(SpawnClearanceError, "CONTENTS_SOLID"):
            validate_spawn_clearance(report)

    def test_rejects_spawn_count_mismatch(self):
        with self.assertRaisesRegex(SpawnClearanceError, "expected 3 tested spawns"):
            validate_spawn_clearance(self.report, expected_spawns=3)

    def test_rejects_inconsistent_reported_solid_count(self):
        report = copy.deepcopy(self.report)
        report["entity_summary"]["spawn_collision_audit"]["solid_spawn_count_by_hull"]["1"] = 1
        with self.assertRaisesRegex(SpawnClearanceError, "solid count mismatch"):
            validate_spawn_clearance(report)

    def test_rejects_missing_standing_or_crouched_hull_declaration(self):
        report = copy.deepcopy(self.report)
        report["entity_summary"]["spawn_collision_audit"]["hulls_tested"] = [3]
        with self.assertRaisesRegex(SpawnClearanceError, "does not declare both"):
            validate_spawn_clearance(report)

    def test_rejects_inconsistent_contents_distribution(self):
        report = copy.deepcopy(self.report)
        report["entity_summary"]["spawn_collision_audit"]["contents_counts_by_hull"]["1"] = {"-1": 1}
        with self.assertRaisesRegex(SpawnClearanceError, "contents count mismatch"):
            validate_spawn_clearance(report)

    def test_rejects_non_object_spawn_record(self):
        report = copy.deepcopy(self.report)
        report["entity_summary"]["spawn_collision_audit"]["spawns"][0] = None
        with self.assertRaisesRegex(SpawnClearanceError, "record is not an object"):
            validate_spawn_clearance(report)

    def test_rejects_missing_collision_audit(self):
        with self.assertRaisesRegex(SpawnClearanceError, "missing spawn_collision_audit"):
            validate_spawn_clearance({"entity_summary": {}})


if __name__ == "__main__":
    unittest.main()
