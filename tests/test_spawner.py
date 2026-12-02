import random
import unittest
from pathlib import Path

import pygame


class SpawnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        from systems.asset_manager import AssetManager

        cls.assets = AssetManager(Path(__file__).resolve().parents[1])

    def make_spawner(self, seed: int = 0):
        from systems.spawner import SpawnerSystem

        return SpawnerSystem(random.Random(seed), self.assets)

    def test_player_spawn_requires_gold_and_cooldown(self) -> None:
        spawner = self.make_spawner()

        unit, gold, cooldown = spawner.try_spawn_player(
            "ranger", 100, 24, 0.0
        )
        self.assertIsNone(unit)
        self.assertEqual((gold, cooldown), (24, 0.0))

        unit, gold, cooldown = spawner.try_spawn_player(
            "ranger", 100, 50, 0.5
        )
        self.assertIsNone(unit)
        self.assertEqual((gold, cooldown), (50, 0.5))

    def test_player_spawn_deducts_cost_and_starts_unit_cooldown(self) -> None:
        spawner = self.make_spawner()

        unit, gold, cooldown = spawner.try_spawn_player(
            "tank", 100, 50, 0.0
        )

        if unit is None:
            self.fail("A valid player spawn should create a unit")
        self.assertEqual(unit.team, "player")
        self.assertEqual(unit.unit_type, "tank")
        self.assertEqual(unit.x, 100)
        self.assertEqual((gold, cooldown), (10, 4.0))

    def test_kill_rewards_are_floored_half_cost(self) -> None:
        spawner = self.make_spawner()

        self.assertEqual(spawner.kill_reward("melee"), 7)
        self.assertEqual(spawner.kill_reward("ranger"), 12)
        self.assertEqual(spawner.kill_reward("tank"), 20)

    def test_enemy_wave_boundaries_match_scenario(self) -> None:
        spawner = self.make_spawner()
        cases = (
            (0.0, (4.0, {"melee": 80, "ranger": 20, "tank": 0})),
            (29.99, (4.0, {"melee": 80, "ranger": 20, "tank": 0})),
            (30.0, (3.0, {"melee": 50, "ranger": 35, "tank": 15})),
            (74.99, (3.0, {"melee": 50, "ranger": 35, "tank": 15})),
            (75.0, (2.2, {"melee": 35, "ranger": 35, "tank": 30})),
            (119.99, (2.2, {"melee": 35, "ranger": 35, "tank": 30})),
            (120.0, (1.5, {"melee": 30, "ranger": 40, "tank": 30})),
        )

        for elapsed, expected in cases:
            with self.subTest(elapsed=elapsed):
                self.assertEqual(spawner.get_enemy_wave(elapsed), expected)

    def test_enemy_selection_is_seeded_and_spawn_timer_respects_interval(self) -> None:
        spawner = self.make_spawner(seed=0)

        self.assertEqual(spawner.update_enemy(3.99, 0.0, 900), [])
        spawned = spawner.update_enemy(0.01, 0.0, 900)

        self.assertEqual(len(spawned), 1)
        self.assertEqual(spawned[0].unit_type, "melee")
        self.assertEqual(spawned[0].team, "enemy")
        self.assertEqual(spawned[0].x, 900)


if __name__ == "__main__":
    unittest.main()
