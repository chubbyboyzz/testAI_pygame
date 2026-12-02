import unittest
from pathlib import Path

import pygame


class CombatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

        from systems.asset_manager import AssetManager

        cls.assets = AssetManager(Path(__file__).resolve().parents[1])

    def make_unit(self, team: str, unit_type: str, x: float):
        from entities.unit import Unit

        return Unit(team, unit_type, x, self.assets)

    def test_selects_nearest_opposing_unit_within_edge_range(self) -> None:
        from systems.combat import CombatSystem

        attacker = self.make_unit("player", "melee", 100)
        nearest = self.make_unit("enemy", "melee", 183)
        farther = self.make_unit("enemy", "melee", 210)

        CombatSystem().update([attacker, nearest, farther], [], [], 0.0)

        self.assertEqual(attacker.state, attacker.ATTACK)
        self.assertIs(attacker.target, nearest)

    def test_attack_range_excludes_target_one_pixel_beyond_hitbox_gap(self) -> None:
        from systems.combat import CombatSystem

        attacker = self.make_unit("player", "melee", 100)
        opponent = self.make_unit("enemy", "melee", 184)

        CombatSystem().update([attacker, opponent], [], [], 0.0)

        self.assertEqual(attacker.state, attacker.MOVE)
        self.assertIsNone(attacker.target)

    def test_targets_enemy_base_when_no_unit_is_in_front(self) -> None:
        from entities.base import Base
        from systems.combat import CombatSystem

        attacker = self.make_unit("player", "melee", 821)
        enemy_base = Base("enemy", 880, 425)

        CombatSystem().update([attacker], [enemy_base], [], 0.0)

        self.assertIs(attacker.target, enemy_base)
        self.assertEqual(attacker.state, attacker.ATTACK)

    def test_returns_to_move_when_target_leaves_range(self) -> None:
        from systems.combat import CombatSystem

        attacker = self.make_unit("player", "melee", 100)
        opponent = self.make_unit("enemy", "melee", 183)
        combat = CombatSystem()

        combat.update([attacker, opponent], [], [], 0.0)
        opponent.x = 300
        combat.update([attacker, opponent], [], [], 0.0)

        self.assertEqual(attacker.state, attacker.MOVE)
        self.assertIsNone(attacker.target)

    def test_melee_attack_applies_damage_on_cooldown(self) -> None:
        from systems.combat import CombatSystem

        attacker = self.make_unit("player", "melee", 100)
        opponent = self.make_unit("enemy", "melee", 183)
        combat = CombatSystem()

        combat.update([attacker, opponent], [], [], 0.0)
        self.assertEqual(opponent.hp, 85)

        combat.update([attacker, opponent], [], [], 0.5)
        self.assertEqual(opponent.hp, 85)

        combat.update([attacker, opponent], [], [], 0.5)
        self.assertEqual(opponent.hp, 70)

    def test_ranger_projectile_hits_its_target(self) -> None:
        from systems.combat import CombatSystem

        attacker = self.make_unit("player", "ranger", 100)
        opponent = self.make_unit("enemy", "melee", 250)
        projectiles = []
        combat = CombatSystem()

        combat.update([attacker, opponent], [], projectiles, 0.0)
        self.assertEqual(len(projectiles), 1)
        self.assertEqual(opponent.hp, 100)

        combat.update([attacker, opponent], [], projectiles, 0.25)

        self.assertEqual(opponent.hp, 80)
        self.assertEqual(projectiles, [])

    def test_projectile_is_discarded_when_target_dies_midflight(self) -> None:
        from entities.projectile import Projectile
        from systems.combat import CombatSystem

        dead_target = self.make_unit("enemy", "melee", 200)
        other_target = self.make_unit("enemy", "melee", 250)
        projectile = Projectile(100, 200, dead_target, 20)
        self.assertFalse(projectile.update(0.05))
        self.assertGreater(projectile.x, 100)
        position_before_target_dies = projectile.x
        dead_target.take_damage(1000)
        projectiles = [projectile]

        CombatSystem().update(
            [dead_target, other_target], [], projectiles, 0.01
        )

        self.assertFalse(projectile.active)
        self.assertEqual(projectile.x, position_before_target_dies)
        self.assertEqual(other_target.hp, other_target.max_hp)
        self.assertEqual(projectiles, [])

    def test_meteor_impacts_once_and_damages_each_live_enemy(self) -> None:
        from entities.projectile import Meteor
        from systems.combat import CombatSystem

        enemy_one = self.make_unit("enemy", "melee", 500)
        enemy_two = self.make_unit("enemy", "ranger", 600)
        dead_enemy = self.make_unit("enemy", "tank", 700)
        dead_enemy.take_damage(1000)
        meteor = Meteor(500, 0, 425)

        self.assertFalse(meteor.update(0.49))
        self.assertTrue(meteor.update(0.01))
        self.assertFalse(meteor.update(0.1))
        self.assertEqual(meteor.y, 425)

        CombatSystem().apply_meteor_damage([enemy_one, enemy_two, dead_enemy])

        self.assertEqual(enemy_one.hp, 20)
        self.assertEqual(enemy_two.hp, 0)
        self.assertEqual(dead_enemy.hp, 0)


if __name__ == "__main__":
    unittest.main()
