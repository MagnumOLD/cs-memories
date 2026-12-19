import hashlib
import json
import unittest

from tools.art_pipeline.validate_bsp_collision_baseline import (
    CollisionBaselineError,
    validate_collision_baseline,
)


class BspCollisionBaselineTests(unittest.TestCase):
    def setUp(self):
        roots = [[0, 10, 20, 30], [1, 11, 21, 31]]
        roots_hash = hashlib.sha256(
            json.dumps(roots, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest()
        self.baseline = {
            "source_bsp_sha256": "a" * 64,
            "collision": {
                "clipnode_count": 8,
                "clipnode_lump_sha256": "b" * 64,
                "collision_plane_index_count": 4,
                "collision_plane_records_sha256": "c" * 64,
                "model_count": 2,
                "model_collision_roots_sha256": roots_hash,
                "hulls": [
                    {"hull": 1, "root_count": 2, "reachable_node_count": 6,
                     "terminal_leaf_or_contents_counts": {"-2": 3, "-1": 4},
                     "maximum_tree_depth": 4},
                    {"hull": 2, "root_count": 2, "reachable_node_count": 5,
                     "terminal_leaf_or_contents_counts": {"-2": 2, "-1": 3},
                     "maximum_tree_depth": 3},
                    {"hull": 3, "root_count": 2, "reachable_node_count": 7,
                     "terminal_leaf_or_contents_counts": {"-2": 4, "-1": 4},
                     "maximum_tree_depth": 5},
                ],
            },
        }
        self.report = {
            "source_sha256": "a" * 64,
            "collision_summary": {
                "clipnode_count": 8,
                "clipnode_lump_sha256": "b" * 64,
                "collision_plane_index_count": 4,
                "collision_plane_records_sha256": "c" * 64,
                "model_hull_headnodes": [
                    {"model_index": 0, "headnodes": [0, 10, 20, 30]},
                    {"model_index": 1, "headnodes": [1, 11, 21, 31]},
                ],
                "hulls": [
                    {"hull": 0, "root_count": 2, "reachable_node_count": 4,
                     "terminal_leaf_or_contents_counts": {"-1": 4}, "maximum_tree_depth": 3},
                    {"hull": 1, "root_count": 2, "reachable_node_count": 6,
                     "terminal_leaf_or_contents_counts": {"-2": 3, "-1": 4}, "maximum_tree_depth": 4},
                    {"hull": 2, "root_count": 2, "reachable_node_count": 5,
                     "terminal_leaf_or_contents_counts": {"-2": 2, "-1": 3}, "maximum_tree_depth": 3},
                    {"hull": 3, "root_count": 2, "reachable_node_count": 7,
                     "terminal_leaf_or_contents_counts": {"-2": 4, "-1": 4}, "maximum_tree_depth": 5},
                ],
            },
        }

    def test_accepts_exact_collision_signature(self):
        result = validate_collision_baseline(self.report, self.baseline)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["collision_hulls_checked"], [1, 2, 3])

    def test_rejects_source_bsp_hash_mismatch(self):
        report = {**self.report, "source_sha256": "d" * 64}
        with self.assertRaisesRegex(CollisionBaselineError, "source BSP SHA-256 mismatch"):
            validate_collision_baseline(report, self.baseline)

    def test_rejects_changed_clipnode_lump(self):
        report = json.loads(json.dumps(self.report))
        report["collision_summary"]["clipnode_lump_sha256"] = "e" * 64
        with self.assertRaisesRegex(CollisionBaselineError, "collision signature differs"):
            validate_collision_baseline(report, self.baseline)

    def test_rejects_changed_collision_roots(self):
        report = json.loads(json.dumps(self.report))
        report["collision_summary"]["model_hull_headnodes"][1]["headnodes"][2] = 22
        with self.assertRaisesRegex(CollisionBaselineError, "collision signature differs"):
            validate_collision_baseline(report, self.baseline)

    def test_rejects_changed_hull_topology(self):
        report = json.loads(json.dumps(self.report))
        report["collision_summary"]["hulls"][2]["reachable_node_count"] = 99
        with self.assertRaisesRegex(CollisionBaselineError, "collision signature differs"):
            validate_collision_baseline(report, self.baseline)

    def test_rejects_missing_collision_hull(self):
        report = json.loads(json.dumps(self.report))
        report["collision_summary"]["hulls"] = report["collision_summary"]["hulls"][:3]
        with self.assertRaisesRegex(CollisionBaselineError, "missing hull 3"):
            validate_collision_baseline(report, self.baseline)


if __name__ == "__main__":
    unittest.main()
