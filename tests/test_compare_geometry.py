import json
import tempfile
import unittest
from pathlib import Path

from tools.art_pipeline.compare_geometry import compare_geometry, GeometryComparisonError


def report(*, max_x=2.0, hitbox_max_x=2.0, triangles=1):
    return {
        "coordinate_policy": {"units": "original GoldSrc model units", "space": "MDL model-local", "rescale_applied": False},
        "counts": {"triangles": triangles},
        "bones": [
            {"bone_index": 0, "name": "root", "parent_index": -1},
            {"bone_index": 1, "name": "arm", "parent_index": 0},
        ],
        "hitboxes": [
            {"bone_name": "arm", "group": 1, "min": [0.0, 0.0, 0.0],
             "max": [hitbox_max_x, 1.0, 1.0]},
        ],
        "bodyparts": [
            {"name": "body", "models": [
                {"name": "player", "vertex_bounds_model_space": {
                    "min": [0.0, 0.0, 0.0], "max": [max_x, 2.0, 3.0]}}
            ]}
        ],
    }


class GeometryComparisonTests(unittest.TestCase):
    def write_json(self, path, value):
        path.write_text(json.dumps(value), encoding="utf-8")

    def test_identical_dimensions_pass_even_when_polygon_count_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative = root / "source.json", root / "derivative.json"
            self.write_json(source, report(triangles=10))
            self.write_json(derivative, report(triangles=5000))
            result = compare_geometry(source, derivative)
            self.assertEqual(result["status"], "passed")
            self.assertTrue(result["diagnostics"]["polygon_count_is_diagnostic_only"])

    def test_detects_scale_and_proportion_change(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative = root / "source.json", root / "derivative.json"
            self.write_json(source, report())
            self.write_json(derivative, report(max_x=2.2))
            result = compare_geometry(source, derivative)
            self.assertEqual(result["status"], "rejected")
            self.assertFalse(result["models"]["body/player"]["passed"])

    def test_detects_hitbox_drift_and_missing_bone(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative = root / "source.json", root / "derivative.json"
            original = report()
            changed = report(hitbox_max_x=2.5)
            changed["bones"] = changed["bones"][:1]
            self.write_json(source, original)
            self.write_json(derivative, changed)
            result = compare_geometry(source, derivative)
            self.assertEqual(result["status"], "rejected")
            checks = {item["name"]: item for item in result["checks"]}
            self.assertFalse(checks["bone names and hierarchy"]["passed"])
            self.assertFalse(checks["hitbox bounds"]["passed"])

    def test_explicit_landmarks_are_checked(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative, landmarks = root / "s.json", root / "d.json", root / "landmarks.json"
            self.write_json(source, report())
            self.write_json(derivative, report())
            self.write_json(landmarks, {"landmarks": [
                {"id": "weapon-scratch", "source": [1, 2, 3],
                 "derivative": [1.001, 2, 3], "tolerance": 0.01}
            ]})
            result = compare_geometry(source, derivative, landmarks_path=landmarks)
            self.assertEqual(result["status"], "passed")
            self.assertTrue(result["landmarks"][0]["passed"])

    def test_rejects_mismatched_coordinate_units(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative = root / "s.json", root / "d.json"
            self.write_json(source, report())
            changed = report()
            changed["coordinate_policy"]["units"] = "centimeters"
            self.write_json(derivative, changed)
            result = compare_geometry(source, derivative)
            self.assertEqual(result["status"], "rejected")
            self.assertFalse(result["checks"][0]["passed"])

    def test_detects_attachment_transform_and_animation_timing_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative = root / "s.json", root / "d.json"
            original = report()
            changed = report()
            original["attachments"] = [{"name": "muzzle", "bone_name": "weapon",
                "origin": [1.0, 2.0, 3.0], "vectors": [[1,0,0], [0,1,0], [0,0,1]]}]
            original["sequences"] = [{"label": "idle", "fps": 30.0, "frame_count": 40,
                "bounds_min": [-1,-1,-1], "bounds_max": [1,1,1]}]
            changed["attachments"] = [{"name": "muzzle", "bone_name": "weapon",
                "origin": [1.5, 2.0, 3.0], "vectors": [[1,0,0], [0,1,0], [0,0,1]]}]
            changed["sequences"] = [{"label": "idle", "fps": 24.0, "frame_count": 36,
                "bounds_min": [-1,-1,-1], "bounds_max": [1,1,1]}]
            self.write_json(source, original)
            self.write_json(derivative, changed)
            result = compare_geometry(source, derivative)
            self.assertEqual(result["status"], "rejected")
            checks = {item["name"]: item for item in result["checks"]}
            self.assertFalse(checks["attachment identities, bones and transforms"]["passed"])
            self.assertFalse(checks["animation sequence identities and timing"]["passed"])

    def test_detects_per_frame_animation_motion_drift(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative = root / "s.json", root / "d.json"
            original = report()
            changed = report()
            original["sequences"] = [{
                "label": "walk", "fps": 30.0, "frame_count": 2,
                "bounds_min": [-1,-1,-1], "bounds_max": [1,1,1],
                "animation": {"status": "decoded", "decoded_blends": [{
                    "blend_index": 0, "bones": [{
                        "bone_name": "root",
                        "position": [[0.0, 1.0], [0.0, 0.0], [0.0, 0.0]],
                        "rotation": [[0.0, 0.0], [0.0, 0.0], [0.0, 0.0]]
                    }]
                }]}
            }]
            changed["sequences"] = json.loads(json.dumps(original["sequences"]))
            changed["sequences"][0]["animation"]["decoded_blends"][0]["bones"][0]["position"][0][1] = 0.5
            self.write_json(source, original)
            self.write_json(derivative, changed)
            result = compare_geometry(source, derivative)
            self.assertEqual(result["status"], "rejected")
            motion = result["sequences"]["walk"]["animation_motion"]
            self.assertFalse(motion["passed"])
            self.assertEqual(motion["max_absolute_error"], 0.5)
            self.assertEqual(motion["compared_samples"], 12)

    def test_rejects_non_finite_coordinates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, derivative = root / "s.json", root / "d.json"
            malformed = report()
            malformed["bodyparts"][0]["models"][0]["vertex_bounds_model_space"]["max"][0] = float("nan")
            self.write_json(source, malformed)
            self.write_json(derivative, report())
            with self.assertRaises(GeometryComparisonError):
                compare_geometry(source, derivative)


if __name__ == "__main__":
    unittest.main()
