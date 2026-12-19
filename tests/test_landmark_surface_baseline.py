import unittest

from tools.art_pipeline.validate_landmark_surface_baseline import (
    SurfaceBaselineError,
    validate_surface_matches,
)


class LandmarkSurfaceBaselineTests(unittest.TestCase):
    def setUp(self):
        self.expected = {
            "source_bsp_sha256": "a" * 64,
            "landmarks": [
                {"texture_name": "TEX_A", "landmark_id": "mark",
                 "status": "matched", "expected_face_indices": [12]},
                {"texture_name": "TEX_B", "landmark_id": "unused",
                 "status": "texture_slot_unused", "expected_face_indices": []},
            ],
        }
        self.observed = {
            "source_bsp_sha256": "a" * 64,
            "landmarks": [
                {"texture_name": "TEX_A", "landmark_id": "mark",
                 "status": "matched", "matched_face_indices": [12]},
                {"texture_name": "TEX_B", "landmark_id": "unused",
                 "status": "texture_slot_unused", "matched_face_indices": []},
            ],
        }

    def test_accepts_exact_status_and_face_mapping(self):
        result = validate_surface_matches(self.observed, self.expected)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["matched_landmark_count"], 1)
        self.assertEqual(result["texture_slot_unused_count"], 1)

    def test_rejects_wrong_source_bsp_hash(self):
        observed = {**self.observed, "source_bsp_sha256": "b" * 64}
        with self.assertRaisesRegex(SurfaceBaselineError, "SHA-256 mismatch"):
            validate_surface_matches(observed, self.expected)

    def test_rejects_status_regression(self):
        observed = {**self.observed, "landmarks": [
            {**self.observed["landmarks"][0], "status": "texture_not_referenced"},
            self.observed["landmarks"][1],
        ]}
        with self.assertRaisesRegex(SurfaceBaselineError, "differs from approved baseline"):
            validate_surface_matches(observed, self.expected)

    def test_rejects_changed_face_assignment(self):
        observed = {**self.observed, "landmarks": [
            {**self.observed["landmarks"][0], "matched_face_indices": [13]},
            self.observed["landmarks"][1],
        ]}
        with self.assertRaisesRegex(SurfaceBaselineError, "differs from approved baseline"):
            validate_surface_matches(observed, self.expected)

    def test_rejects_missing_or_unexpected_landmarks(self):
        observed = {**self.observed, "landmarks": self.observed["landmarks"][:1]}
        with self.assertRaisesRegex(SurfaceBaselineError, "inventory mismatch"):
            validate_surface_matches(observed, self.expected)


if __name__ == "__main__":
    unittest.main()
