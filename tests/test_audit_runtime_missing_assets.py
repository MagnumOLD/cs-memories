import unittest

from tools.art_pipeline.audit_runtime_missing_assets import (
    classify_asset,
    inventory_missing_assets,
)


class RuntimeMissingAssetInventoryTests(unittest.TestCase):
    def test_deduplicates_and_categorizes_runtime_missing_assets(self):
        log = "\n".join([
            "Error: Could not load model models/v_ak47.mdl from disk",
            "Error: Could not load model models/v_ak47.mdl from disk",
            "Error: Could not load model models/player/leet/leet.mdl from disk",
            "Error: Could not load model models/shield/v_shield_usp.mdl from disk",
            "Error: Could not load model sprites/smokepuff.spr from disk",
            "Error: Could not load model models/rshell.mdl from disk",
        ])
        result = inventory_missing_assets(log)
        self.assertEqual(result["unique_missing_asset_count"], 5)
        self.assertEqual(result["category_counts"], {
            "player_model": 1,
            "shell_effect_model": 1,
            "shield_model": 1,
            "sprite": 1,
            "view_model": 1,
        })

    def test_ignores_unrelated_runtime_errors(self):
        result = inventory_missing_assets("Could not load map de_dust2\nnetwork error")
        self.assertEqual(result["unique_missing_asset_count"], 0)
        self.assertEqual(result["missing_assets"], [])

    def test_classifies_world_and_player_weapon_models(self):
        self.assertEqual(classify_asset("models/w_ak47.mdl"), "world_model")
        self.assertEqual(classify_asset("models/p_ak47.mdl"), "player_weapon_model")


if __name__ == "__main__":
    unittest.main()
