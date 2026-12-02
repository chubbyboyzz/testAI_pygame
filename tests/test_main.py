import asyncio
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

import pygame


class GameSessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    def make_session(self):
        module_spec = importlib.util.find_spec("main")
        self.assertIsNotNone(module_spec, "main.py must be implemented")

        from main import GameSession
        from systems.asset_manager import AssetManager

        project_root = Path(__file__).resolve().parents[1]
        return GameSession(AssetManager(project_root))

    def load_main(self):
        module_spec = importlib.util.find_spec("main")
        self.assertIsNotNone(module_spec, "main.py must be implemented")

        import main

        return main

    def call_session_method(self, session, name: str, *args):
        method = getattr(session, name, None)
        if not callable(method):
            raise AssertionError(f"GameSession.{name} must exist")
        return method(*args)

    def test_start_and_restart_reset_match_state(self) -> None:
        session = self.make_session()

        self.assertEqual(session.state, "MENU")
        session.start()

        self.assertEqual(session.state, "PLAYING")
        self.assertEqual(session.gold, 50)
        self.assertEqual(session.elapsed_seconds, 0.0)
        self.assertEqual(session.player_base.hp, 1000)
        self.assertEqual(session.enemy_base.hp, 1000)

        session.gold = 1
        session.elapsed_seconds = 42.0
        session.kill_count = 3
        session.player_base.take_damage(500)
        session.enemy_base.take_damage(400)
        session.restart()

        self.assertEqual(session.state, "PLAYING")
        self.assertEqual(session.gold, 50)
        self.assertEqual(session.elapsed_seconds, 0.0)
        self.assertEqual(session.kill_count, 0)
        self.assertEqual(session.player_base.hp, 1000)
        self.assertEqual(session.enemy_base.hp, 1000)

    def test_player_spawn_spends_gold_and_income_accumulates(self) -> None:
        session = self.make_session()
        session.start()

        unit = self.call_session_method(session, "spawn_player", "melee")

        self.assertIsNotNone(unit)
        self.assertEqual(session.gold, 35)
        self.assertIsNone(
            self.call_session_method(session, "spawn_player", "melee")
        )

        for _ in range(10):
            self.call_session_method(session, "update", 0.1)

        self.assertEqual(session.gold, 40)

    def test_last_stand_spawns_its_composition_once(self) -> None:
        session = self.make_session()
        session.start()
        session.enemy_base.hp = 299

        self.call_session_method(session, "update", 0.0)
        first_composition = sorted(unit.unit_type for unit in session.units)
        self.call_session_method(session, "update", 0.0)

        self.assertEqual(first_composition, ["ranger", "ranger", "tank"])
        self.assertEqual(
            sorted(unit.unit_type for unit in session.units), first_composition
        )

    def test_ultimate_damages_enemy_only_after_meteor_impact(self) -> None:
        session = self.make_session()
        session.start()

        from entities.unit import Unit

        enemy = Unit("enemy", "tank", 500, session.assets)
        session.units.append(enemy)

        self.assertTrue(
            self.call_session_method(session, "activate_ultimate")
        )
        self.assertEqual(enemy.hp, 250)

        for _ in range(5):
            self.call_session_method(session, "update", 0.1)

        self.assertEqual(enemy.hp, 170)
        self.assertFalse(
            self.call_session_method(session, "activate_ultimate")
        )

    def test_enemy_base_destruction_ends_match_as_player_victory(self) -> None:
        session = self.make_session()
        session.start()
        session.enemy_base.take_damage(1000)

        self.call_session_method(session, "update", 0.0)

        self.assertEqual(session.state, "GAME_OVER")
        self.assertTrue(session.player_won)

    def test_destroyed_enemy_base_does_not_spawn_last_stand_units(self) -> None:
        session = self.make_session()
        session.start()
        session.enemy_base.take_damage(1000)

        self.call_session_method(session, "update", 0.0)

        self.assertEqual(session.state, "GAME_OVER")
        self.assertTrue(session.player_won)
        self.assertFalse(session.last_stand_triggered)
        self.assertEqual(session.units, [])

    def test_simulation_caps_dt_and_shows_phase_banner(self) -> None:
        session = self.make_session()
        session.start()

        self.call_session_method(session, "update", 5.0)
        self.assertAlmostEqual(session.elapsed_seconds, 0.1)

        session.elapsed_seconds = 29.95
        self.call_session_method(session, "update", 0.1)

        self.assertEqual(
            session.banner_text, "ĐỊCH TĂNG CƯỜNG CUNG THỦ & KHIÊN SẮT!"
        )
        self.assertEqual(session.banner_timer, 2.5)

    def test_enemy_death_awards_gold_and_player_danger_is_detected(self) -> None:
        session = self.make_session()
        session.start()

        from entities.unit import Unit

        enemy = Unit("enemy", "tank", 500, session.assets)
        enemy.take_damage(250)
        session.units.append(enemy)
        session.player_base.hp = 299

        self.call_session_method(session, "update", 0.0)

        self.assertEqual(session.kill_count, 1)
        self.assertEqual(session.gold, 70)
        self.assertTrue(session.player_danger)
        self.assertTrue(
            any(text.text == "+20G" for text in session.floating_texts)
        )

    def test_melee_damage_creates_floating_damage_feedback(self) -> None:
        session = self.make_session()
        session.start()

        from entities.unit import Unit

        attacker = Unit("player", "melee", 100, session.assets)
        target = Unit("enemy", "melee", 183, session.assets)
        session.units.extend((attacker, target))

        self.call_session_method(session, "update", 0.0)

        self.assertEqual(target.hp, 85)
        self.assertTrue(
            any(text.text == "-15" for text in session.floating_texts)
        )

    def test_keyboard_and_mouse_events_drive_match_controls(self) -> None:
        main = self.load_main()
        session = self.make_session()
        handle_event = getattr(main, "handle_event", None)
        if not callable(handle_event):
            raise AssertionError("handle_event must exist")

        handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), session
        )
        self.assertEqual(session.state, "PLAYING")

        handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN, button=1, pos=(300, 460)
            ),
            session,
        )
        self.assertEqual([unit.unit_type for unit in session.units], ["melee"])

        handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE), session
        )
        self.assertIsNotNone(session.meteor)

        session.enemy_base.take_damage(1000)
        session.update(0.0)
        handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r), session
        )
        self.assertEqual(session.state, "PLAYING")

        session.enemy_base.take_damage(1000)
        session.update(0.0)
        handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE), session
        )
        self.assertEqual(session.state, "MENU")

    def test_renderer_draws_menu_playing_and_game_over(self) -> None:
        from main import GameRenderer

        session = self.make_session()
        renderer = GameRenderer(session.assets)
        surface = pygame.Surface((1000, 500))
        for state in ("MENU", "PLAYING", "GAME_OVER"):
            with self.subTest(state=state):
                surface.fill((1, 2, 3))
                if state == "MENU":
                    session.return_to_menu()
                elif state == "PLAYING":
                    session.start()
                else:
                    session.start()
                    session.enemy_base.take_damage(1000)
                    session.update(0.0)

                renderer.draw(surface, session)

                self.assertNotEqual(surface.get_at((500, 250)), (1, 2, 3, 255))

    def test_async_main_renders_and_quits_cleanly_after_user_input(self) -> None:
        from main import main as run_main

        main = self.load_main()
        events = [
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
            pygame.event.Event(pygame.QUIT),
        ]

        with (
            patch("pygame.event.get", return_value=events),
            patch.object(main, "_start_music", return_value=False) as start_music,
        ):
            asyncio.run(run_main())

        start_music.assert_called_once()
        self.assertFalse(pygame.display.get_init())


if __name__ == "__main__":
    unittest.main()
