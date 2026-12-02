import unittest
from pathlib import Path

import pygame


class UnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    def test_hitbox_is_configured_size_and_independent_from_sprite(self) -> None:
        from entities.unit import Unit
        from systems.asset_manager import AssetManager

        project_root = Path(__file__).resolve().parents[1]
        unit = Unit("player", "tank", 300, AssetManager(project_root))

        self.assertEqual(unit.rect.size, (64, 64))
        self.assertEqual(unit.render_rect.size, (80, 80))
        self.assertEqual(unit.rect.midbottom, (300, 425))
        self.assertEqual(unit.render_rect.midbottom, (300, 425))

    def test_direction_and_movement_depend_on_team_and_state(self) -> None:
        from entities.unit import Unit
        from systems.asset_manager import AssetManager

        assets = AssetManager(Path(__file__).resolve().parents[1])
        player = Unit("player", "melee", 100, assets)
        enemy = Unit("enemy", "melee", 900, assets)

        player.update(0.5)
        enemy.update(0.5)

        self.assertEqual(player.x, 140)
        self.assertEqual(enemy.x, 860)
        self.assertEqual((player.direction, enemy.direction), (1, -1))

        player.state = Unit.ATTACK
        enemy.state = Unit.DEAD
        player.update(1.0)
        enemy.update(1.0)

        self.assertEqual((player.x, enemy.x), (140, 860))


if __name__ == "__main__":
    unittest.main()
