import unittest


class BaseTests(unittest.TestCase):
    def test_damage_clamps_health_and_reports_destruction(self) -> None:
        from entities.base import Base

        base = Base("player", 20, 425)

        self.assertEqual(base.rect.topleft, (20, 305))
        self.assertEqual(base.rect.bottom, 425)
        self.assertFalse(base.take_damage(275))
        self.assertEqual(base.hp, 725)
        self.assertTrue(base.take_damage(800))
        self.assertEqual(base.hp, 0)
        self.assertTrue(base.is_destroyed)


if __name__ == "__main__":
    unittest.main()
