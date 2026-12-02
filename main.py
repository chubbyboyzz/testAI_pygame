import asyncio
import logging
import random
from dataclasses import dataclass
from pathlib import Path

import pygame

from config import (
    BASE_HP,
    BASE_WIDTH,
    COLOR_BLACK,
    COLOR_ENEMY,
    COLOR_GOLD,
    COLOR_GROUND,
    COLOR_PLAYER,
    COLOR_WHITE,
    ENEMY_BASE_X,
    FPS,
    GOLD_PER_SECOND,
    GROUND_Y,
    MAX_DT,
    METEOR_DARKEN_DURATION,
    METEOR_MESSAGE_DURATION,
    PLAYER_BASE_X,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    STARTING_GOLD,
    ULTIMATE_COOLDOWN,
    ULTIMATE_SHAKE_DURATION,
    UNIT_STATS,
)
from entities.base import Base
from entities.projectile import Meteor
from entities.unit import Unit
from systems.asset_manager import AssetManager
from systems.combat import CombatSystem
from systems.spawner import SpawnerSystem


MENU_START_RECT = pygame.Rect(330, 282, 340, 64)
UNIT_BUTTON_RECTS = {
    "melee": pygame.Rect(224, 438, 160, 48),
    "ranger": pygame.Rect(392, 438, 160, 48),
    "tank": pygame.Rect(560, 438, 160, 48),
}
ULTIMATE_BUTTON_RECT = pygame.Rect(728, 438, 248, 48)
GAME_OVER_RESTART_RECT = pygame.Rect(245, 350, 235, 58)
GAME_OVER_MENU_RECT = pygame.Rect(520, 350, 235, 58)
LOGGER = logging.getLogger(__name__)


@dataclass
class FloatingText:
    text: str
    x: float
    y: float
    color: tuple[int, int, int]
    timer: float = 1.0
    duration: float = 1.0


class GameSession:
    MENU = "MENU"
    PLAYING = "PLAYING"
    GAME_OVER = "GAME_OVER"

    def __init__(self, assets: AssetManager) -> None:
        self.assets = assets
        self.combat = CombatSystem()
        self._reset_match()

    def start(self) -> None:
        self._reset_match()
        self.state = self.PLAYING
        self.banner_text = "TRẬN CHIẾN BẮT ĐẦU!"
        self.banner_timer = 2.5

    def restart(self) -> None:
        self.start()

    def return_to_menu(self) -> None:
        self._reset_match()

    def spawn_player(self, unit_type: str) -> Unit | None:
        if self.state != self.PLAYING:
            return None

        unit, gold, cooldown = self.spawner.try_spawn_player(
            unit_type,
            PLAYER_BASE_X + BASE_WIDTH + 24,
            self.gold,
            self.spawn_cooldowns.get(unit_type, 0.0),
        )
        self.gold = gold
        if unit is not None:
            self.units.append(unit)
            self.spawn_cooldowns[unit_type] = cooldown
        return unit

    def activate_ultimate(self) -> bool:
        if (
            self.state != self.PLAYING
            or self.ultimate_cooldown_remaining > 0
            or self.meteor is not None
        ):
            return False

        self.ultimate_cooldown_remaining = ULTIMATE_COOLDOWN
        self.meteor = Meteor(
            SCREEN_WIDTH / 2,
            -50,
            GROUND_Y - 10,
        )
        self.meteor_message_timer = METEOR_MESSAGE_DURATION
        self.meteor_darken_timer = METEOR_DARKEN_DURATION
        self.shake_timer = ULTIMATE_SHAKE_DURATION
        return True

    def update(self, dt: float) -> None:
        if dt < 0:
            raise ValueError("Delta time cannot be negative")
        if self.state != self.PLAYING:
            return

        dt = min(dt, MAX_DT)
        self.elapsed_seconds += dt
        self._advance_timers(dt)
        self._update_economy(dt)
        self._update_phase_banner()

        self.units.extend(
            self.spawner.update_enemy(
                dt,
                self.elapsed_seconds,
                ENEMY_BASE_X - 24,
            )
        )
        health_before = {
            unit: unit.hp for unit in self.units if unit.alive
        }
        health_before.update(
            (base, base.hp) for base in (self.player_base, self.enemy_base)
        )
        self.combat.update(
            self.units,
            [self.player_base, self.enemy_base],
            self.projectiles,
            dt,
        )
        self._record_damage(health_before)
        self._process_dead_units()
        self._update_meteor(dt)
        self._check_scenario_events()
        self._check_game_over()

    def _advance_timers(self, dt: float) -> None:
        for unit_type, cooldown in self.spawn_cooldowns.items():
            self.spawn_cooldowns[unit_type] = max(0.0, cooldown - dt)
        self.ultimate_cooldown_remaining = max(
            0.0, self.ultimate_cooldown_remaining - dt
        )
        self.banner_timer = max(0.0, self.banner_timer - dt)
        self.meteor_message_timer = max(0.0, self.meteor_message_timer - dt)
        self.meteor_darken_timer = max(0.0, self.meteor_darken_timer - dt)
        self.shake_timer = max(0.0, self.shake_timer - dt)
        for text in self.floating_texts:
            text.timer -= dt
            text.y -= 24 * dt
        self.floating_texts = [
            text for text in self.floating_texts if text.timer > 0
        ]

    def _update_economy(self, dt: float) -> None:
        income = self._income_fraction + dt * GOLD_PER_SECOND
        earned = int(income + 1e-9)
        self.gold += earned
        self._income_fraction = income - earned

    def _update_phase_banner(self) -> None:
        boundaries = (30.0, 75.0, 120.0)
        phase = sum(self.elapsed_seconds >= boundary for boundary in boundaries)
        if phase <= self.phase_index:
            return

        banners = (
            "ĐỊCH TĂNG CƯỜNG CUNG THỦ & KHIÊN SẮT!",
            "CẢNH BÁO: QUÂN ĐOÀN ĐỎ TỔNG TẤN CÔNG!",
            "TỬ CHIẾN! TỐC ĐỘ SINH LÍNH TỐI ĐA!",
        )
        self.phase_index = phase
        self.banner_text = banners[phase - 1]
        self.banner_timer = 2.5

    def _process_dead_units(self) -> None:
        survivors = []
        for unit in self.units:
            if unit.alive:
                survivors.append(unit)
                continue
            if unit.team == "enemy":
                self.kill_count += 1
                reward = self.spawner.kill_reward(unit.unit_type)
                self.gold += reward
                self._add_floating_text(
                    f"+{reward}G", unit.x, unit.render_rect.top, COLOR_GOLD
                )
        self.units = survivors

    def _update_meteor(self, dt: float) -> None:
        if self.meteor is None or not self.meteor.update(dt):
            return

        health_before = {unit: unit.hp for unit in self.units if unit.alive}
        self.combat.apply_meteor_damage(self.units)
        self._record_damage(health_before)
        self.meteor = None
        self._process_dead_units()

    def _record_damage(self, health_before: dict[Unit | Base, int]) -> None:
        for target, old_hp in health_before.items():
            damage = old_hp - target.hp
            if damage <= 0:
                continue
            x = target.x if isinstance(target, Unit) else target.rect.centerx
            self._add_floating_text(
                f"-{damage}", x, target.rect.top - 10, COLOR_WHITE
            )

    def _add_floating_text(
        self, text: str, x: float, y: float, color: tuple[int, int, int]
    ) -> None:
        self.floating_texts.append(FloatingText(text, x, y, color))

    def _check_scenario_events(self) -> None:
        if (
            not self.last_stand_triggered
            and self.enemy_base.alive
            and self.enemy_base.hp / BASE_HP < 0.3
        ):
            self.last_stand_triggered = True
            self.units.extend(
                Unit("enemy", unit_type, ENEMY_BASE_X - 24, self.assets)
                for unit_type in ("tank", "ranger", "ranger")
            )
            self.banner_text = "NHÀ ĐỊCH SẮP SẬP! CHÚNG ĐANG PHẢN CÔNG!"
            self.banner_timer = 2.5

        self.player_danger = self.player_base.hp / BASE_HP < 0.3

    def _check_game_over(self) -> None:
        if self.player_base.alive and self.enemy_base.alive:
            return
        self.state = self.GAME_OVER
        self.player_won = self.enemy_base.is_destroyed

    def _reset_match(self) -> None:
        self.state = self.MENU
        self.player_base = Base("player", PLAYER_BASE_X)
        self.enemy_base = Base("enemy", ENEMY_BASE_X)
        self.units = []
        self.projectiles = []
        self.gold = STARTING_GOLD
        self.elapsed_seconds = 0.0
        self.kill_count = 0
        self.spawn_cooldowns = {"melee": 0.0, "ranger": 0.0, "tank": 0.0}
        self.ultimate_cooldown_remaining = 0.0
        self._income_fraction = 0.0
        self.phase_index = 0
        self.last_stand_triggered = False
        self.player_danger = False
        self.meteor = None
        self.meteor_message_timer = 0.0
        self.meteor_darken_timer = 0.0
        self.shake_timer = 0.0
        self.banner_text = ""
        self.banner_timer = 0.0
        self.floating_texts = []
        self.spawner = SpawnerSystem(random.Random(), self.assets)
        self.player_won = None


class GameRenderer:
    def __init__(self, assets: AssetManager) -> None:
        pygame.font.init()
        self.assets = assets
        self.font = pygame.font.SysFont("Arial", 20)
        self.small_font = pygame.font.SysFont("Arial", 15)
        self.title_font = pygame.font.SysFont("Arial", 54, bold=True)
        self.heading_font = pygame.font.SysFont("Arial", 30, bold=True)
        self._shake_rng = random.Random()
        self.background = assets.get_static(
            "background/Gemini_Generated_Image_a2ieusa2ieusa2ie.png",
            (SCREEN_WIDTH, SCREEN_HEIGHT),
        )

    def draw(self, surface: pygame.Surface, session: GameSession) -> None:
        surface.blit(self.background, (0, 0))
        if session.state == GameSession.MENU:
            self._draw_menu(surface)
        else:
            self._draw_battlefield(surface, session)
            if session.state == GameSession.PLAYING:
                self._draw_hud(surface, session)
                self._draw_banner(surface, session)
                self._draw_meteor_effects(surface, session)
                self._draw_danger_alert(surface, session)
            else:
                self._draw_game_over(surface, session)
        if session.shake_timer > 0:
            frame = surface.copy()
            surface.fill(COLOR_BLACK)
            surface.blit(
                frame,
                (self._shake_rng.randint(-4, 4), self._shake_rng.randint(-3, 3)),
            )

    def _draw_menu(self, surface: pygame.Surface) -> None:
        self._draw_panel(surface, pygame.Rect(115, 70, 770, 360), 225)
        self._draw_centered(
            surface, "MINI WAR", self.title_font, COLOR_GOLD, 150
        )
        self._draw_centered(
            surface,
            "Phá hủy pháo đài địch để giành chiến thắng",
            self.font,
            COLOR_WHITE,
            215,
        )
        self._draw_button(
            surface, MENU_START_RECT, "BẮT ĐẦU (ENTER)", COLOR_PLAYER
        )
        self._draw_centered(
            surface,
            "[1] Kiếm sĩ (15G)  |  [2] Cung thủ (25G)  |  [3] Khiên sắt (40G)",
            self.small_font,
            COLOR_WHITE,
            385,
        )
        self._draw_centered(
            surface,
            "[SPACE] Mưa Thiên Thạch (Hồi chiêu 20s)",
            self.small_font,
            COLOR_GOLD,
            410,
        )

    def _draw_battlefield(
        self, surface: pygame.Surface, session: GameSession
    ) -> None:
        pygame.draw.rect(
            surface,
            (28, 30, 34),
            pygame.Rect(0, GROUND_Y, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y),
        )
        pygame.draw.line(
            surface, COLOR_GROUND, (0, GROUND_Y), (SCREEN_WIDTH, GROUND_Y), 4
        )
        self._draw_castle(surface, session.player_base.x, COLOR_PLAYER, False)
        self._draw_castle(surface, session.enemy_base.x, COLOR_ENEMY, True)
        self._draw_base_health(surface, session.player_base, COLOR_PLAYER)
        self._draw_base_health(surface, session.enemy_base, COLOR_ENEMY)

        for unit in session.units:
            if not unit.alive:
                continue
            surface.blit(unit.image, unit.render_rect)
            if unit.hp < unit.max_hp:
                self._draw_health_bar(
                    surface,
                    pygame.Rect(unit.render_rect.x, unit.render_rect.y - 7, unit.render_rect.width, 4),
                    unit.hp,
                    unit.max_hp,
                    COLOR_PLAYER if unit.team == "player" else COLOR_ENEMY,
                )

        for projectile in session.projectiles:
            if projectile.active:
                pygame.draw.circle(
                    surface, COLOR_GOLD, (round(projectile.x), round(projectile.y)), 4
                )

        if session.meteor is not None:
            pygame.draw.line(
                surface,
                COLOR_GOLD,
                (round(session.meteor.x), round(session.meteor.y - 25)),
                (round(session.meteor.x), round(session.meteor.y + 12)),
                5,
            )
            pygame.draw.circle(
                surface, COLOR_WHITE, (round(session.meteor.x), round(session.meteor.y)), 8
            )

        self._draw_floating_texts(surface, session)

    def _draw_castle(
        self,
        surface: pygame.Surface,
        x: float,
        color: tuple[int, int, int],
        mirrored: bool,
    ) -> None:
        left = round(x) - 8
        body = pygame.Rect(left + 15, GROUND_Y - 128, 82, 128)
        tower = pygame.Rect(left + 25, GROUND_Y - 174, 62, 54)
        pygame.draw.rect(surface, (49, 55, 66), body, border_radius=5)
        pygame.draw.rect(surface, (82, 91, 104), body, width=3, border_radius=5)
        pygame.draw.rect(surface, (74, 81, 93), tower, border_radius=4)
        pygame.draw.rect(surface, color, tower, width=3, border_radius=4)
        roof = [
            (tower.left - 7, tower.top + 4),
            (tower.centerx, tower.top - 28),
            (tower.right + 7, tower.top + 4),
        ]
        if mirrored:
            roof = [(left + 112 - (point[0] - left), point[1]) for point in roof]
        pygame.draw.polygon(surface, color, roof)
        for index in range(4):
            crenel = pygame.Rect(body.left + index * 22, body.top - 9, 14, 14)
            pygame.draw.rect(surface, (82, 91, 104), crenel)
        gate = pygame.Rect(body.centerx - 13, body.bottom - 42, 26, 42)
        pygame.draw.rect(surface, (27, 30, 36), gate, border_radius=12)
        pygame.draw.line(
            surface, color, (tower.centerx, tower.top - 27), (tower.centerx, tower.top - 54), 3
        )
        flag = pygame.Rect(tower.centerx, tower.top - 52, 25, 13)
        if mirrored:
            flag.right = tower.centerx
        pygame.draw.rect(surface, color, flag)

    def _draw_base_health(
        self, surface: pygame.Surface, base: Base, color: tuple[int, int, int]
    ) -> None:
        rect = pygame.Rect(round(base.x) - 20, GROUND_Y - 198, 140, 13)
        self._draw_health_bar(surface, rect, base.hp, base.max_hp, color)
        label = self.small_font.render(
            f"{base.hp}/{base.max_hp}", True, COLOR_WHITE
        )
        surface.blit(label, label.get_rect(midtop=(rect.centerx, rect.bottom + 2)))

    @staticmethod
    def _draw_health_bar(
        surface: pygame.Surface,
        rect: pygame.Rect,
        hp: int,
        max_hp: int,
        color: tuple[int, int, int],
    ) -> None:
        pygame.draw.rect(surface, (32, 34, 39), rect, border_radius=3)
        fill_width = round(rect.width * max(0, hp) / max_hp)
        if fill_width:
            pygame.draw.rect(
                surface,
                color,
                pygame.Rect(rect.x, rect.y, fill_width, rect.height),
                border_radius=3,
            )

    def _draw_hud(self, surface: pygame.Surface, session: GameSession) -> None:
        self._draw_panel(surface, pygame.Rect(0, 0, SCREEN_WIDTH, 86), 225)
        self._draw_text(surface, f"Vàng: {session.gold}", (18, 12), COLOR_GOLD, self.heading_font)
        self._draw_text(
            surface,
            f"Thời gian: {self._format_time(session.elapsed_seconds)}",
            (18, 52),
            COLOR_WHITE,
            self.small_font,
        )
        self._draw_text(surface, "Vệ Binh Thành Xanh", (320, 14), COLOR_PLAYER, self.font)
        self._draw_text(surface, "Quân Đoàn Đỏ", (750, 14), COLOR_ENEMY, self.font)
        for unit_type, rect in UNIT_BUTTON_RECTS.items():
            cost = UNIT_STATS[unit_type]["cost"]
            cooldown = session.spawn_cooldowns[unit_type]
            label = self._unit_label(unit_type)
            suffix = (
                f" {cost}G | {cooldown:.1f}s"
                if cooldown > 0
                else f" {cost}G"
            )
            self._draw_button(
                surface,
                rect,
                f"[{self._unit_key(unit_type)}] {label}{suffix}",
                COLOR_PLAYER,
            )

        ultimate_suffix = (
            f" {session.ultimate_cooldown_remaining:.1f}s"
            if session.ultimate_cooldown_remaining > 0
            else " SẴN SÀNG"
        )
        self._draw_button(
            surface,
            ULTIMATE_BUTTON_RECT,
            "[SPACE] Mưa Thiên Thạch" + ultimate_suffix,
            COLOR_GOLD,
        )

    def _draw_banner(self, surface: pygame.Surface, session: GameSession) -> None:
        if session.banner_timer <= 0 or not session.banner_text:
            return
        self._draw_panel(surface, pygame.Rect(175, 102, 650, 46), 220)
        self._draw_centered(
            surface, session.banner_text, self.font, COLOR_GOLD, 125
        )

    def _draw_meteor_effects(
        self, surface: pygame.Surface, session: GameSession
    ) -> None:
        if session.meteor_darken_timer > 0:
            overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 60))
            surface.blit(overlay, (0, 0))
        if session.meteor_message_timer > 0:
            self._draw_centered(
                surface, "MƯA THIÊN THẠCH!", self.heading_font, COLOR_GOLD, 185
            )

    def _draw_danger_alert(
        self, surface: pygame.Surface, session: GameSession
    ) -> None:
        if session.player_danger and int(session.elapsed_seconds * 4) % 2 == 0:
            self._draw_centered(
                surface,
                "CẢNH BÁO: PHÁO ĐÀI SẮP THẤT THỦ!",
                self.font,
                COLOR_ENEMY,
                165,
            )

    def _draw_game_over(
        self, surface: pygame.Surface, session: GameSession
    ) -> None:
        self._draw_panel(surface, pygame.Rect(145, 105, 710, 300), 235)
        won = bool(session.player_won)
        title = "CHIẾN THẮNG!" if won else "THẤT BẠI!"
        color = COLOR_GOLD if won else COLOR_ENEMY
        self._draw_centered(surface, title, self.title_font, color, 170)
        if won:
            stats = (
                f"Thời gian trận đấu: {self._format_time(session.elapsed_seconds)}"
                f" | Lính địch đã diệt: {session.kill_count}"
            )
            restart_label = "CHƠI LẠI (R)"
        else:
            stats = (
                f"Pháo đài đã thất thủ sau "
                f"{self._format_time(session.elapsed_seconds)}"
                f" | Lính địch đã diệt: {session.kill_count}"
            )
            restart_label = "THỬ LẠI (R)"
        self._draw_centered(surface, stats, self.small_font, COLOR_WHITE, 240)
        self._draw_button(
            surface, GAME_OVER_RESTART_RECT, restart_label, COLOR_PLAYER
        )
        self._draw_button(
            surface, GAME_OVER_MENU_RECT, "VỀ MENU (ESC)", (90, 98, 112)
        )

    def _draw_floating_texts(
        self, surface: pygame.Surface, session: GameSession
    ) -> None:
        for text in session.floating_texts:
            image = self.small_font.render(text.text, True, text.color)
            image.set_alpha(round(255 * text.timer / text.duration))
            surface.blit(image, (round(text.x), round(text.y)))

    @staticmethod
    def _draw_panel(
        surface: pygame.Surface, rect: pygame.Rect, alpha: int
    ) -> None:
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        panel.fill((18, 21, 28, alpha))
        surface.blit(panel, rect)
        pygame.draw.rect(surface, (112, 121, 135), rect, width=2, border_radius=8)

    def _draw_button(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        text: str,
        color: tuple[int, int, int],
    ) -> None:
        pygame.draw.rect(surface, (24, 27, 34), rect, border_radius=8)
        pygame.draw.rect(surface, color, rect, width=2, border_radius=8)
        label = self.small_font.render(text, True, COLOR_WHITE)
        surface.blit(label, label.get_rect(center=rect.center))

    def _draw_text(
        self,
        surface: pygame.Surface,
        text: str,
        position: tuple[int, int],
        color: tuple[int, int, int],
        font: pygame.font.Font,
    ) -> None:
        surface.blit(font.render(text, True, color), position)

    def _draw_centered(
        self,
        surface: pygame.Surface,
        text: str,
        font: pygame.font.Font,
        color: tuple[int, int, int],
        center_y: int,
    ) -> None:
        image = font.render(text, True, color)
        surface.blit(image, image.get_rect(center=(SCREEN_WIDTH // 2, center_y)))

    @staticmethod
    def _format_time(seconds: float) -> str:
        minutes, remaining_seconds = divmod(max(0, int(seconds)), 60)
        return f"{minutes:02d}:{remaining_seconds:02d}"

    @staticmethod
    def _unit_label(unit_type: str) -> str:
        return {"melee": "Kiếm sĩ", "ranger": "Cung thủ", "tank": "Khiên sắt"}[
            unit_type
        ]

    @staticmethod
    def _unit_key(unit_type: str) -> int:
        return {"melee": 1, "ranger": 2, "tank": 3}[unit_type]


def handle_event(event: pygame.event.Event, session: GameSession) -> bool:
    if event.type == pygame.QUIT:
        return False
    if event.type == pygame.KEYDOWN:
        if session.state == GameSession.MENU and event.key in {
            pygame.K_RETURN,
            pygame.K_KP_ENTER,
        }:
            session.start()
        elif session.state == GameSession.PLAYING:
            unit_keys = {
                pygame.K_1: "melee",
                pygame.K_2: "ranger",
                pygame.K_3: "tank",
            }
            if event.key in unit_keys:
                session.spawn_player(unit_keys[event.key])
            elif event.key == pygame.K_SPACE:
                session.activate_ultimate()
        elif session.state == GameSession.GAME_OVER:
            if event.key == pygame.K_r:
                session.restart()
            elif event.key == pygame.K_ESCAPE:
                session.return_to_menu()

    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        if session.state == GameSession.MENU and MENU_START_RECT.collidepoint(event.pos):
            session.start()
        elif session.state == GameSession.PLAYING:
            for unit_type, rect in UNIT_BUTTON_RECTS.items():
                if rect.collidepoint(event.pos):
                    session.spawn_player(unit_type)
                    break
            else:
                if ULTIMATE_BUTTON_RECT.collidepoint(event.pos):
                    session.activate_ultimate()
        elif session.state == GameSession.GAME_OVER:
            if GAME_OVER_RESTART_RECT.collidepoint(event.pos):
                session.restart()
            elif GAME_OVER_MENU_RECT.collidepoint(event.pos):
                session.return_to_menu()
    return True


def _start_music(assets: AssetManager) -> bool:
    try:
        if pygame.mixer.get_init() is None:
            pygame.mixer.init()
        if not assets.load_bgm():
            return False
        pygame.mixer.music.set_volume(0.4)
        pygame.mixer.music.play(-1)
    except (OSError, pygame.error) as error:
        LOGGER.warning("Could not start background music: %s", error)
        return False
    return True


async def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("MINI WAR: SIEGE OF THE VALLEY")
    clock = pygame.time.Clock()
    assets = AssetManager(Path(__file__).resolve().parent)
    session = GameSession(assets)
    renderer = GameRenderer(assets)
    running = True
    music_attempted = False
    music_available = False
    music_volume = None

    try:
        while running:
            dt = min(clock.tick(FPS) / 1000.0, MAX_DT)
            for event in pygame.event.get():
                if (
                    not music_attempted
                    and event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN)
                ):
                    music_attempted = True
                    music_available = _start_music(assets)
                if not handle_event(event, session):
                    running = False

            session.update(dt)
            if music_available:
                desired_volume = (
                    0.15 if session.state == GameSession.GAME_OVER else 0.4
                )
                if desired_volume != music_volume:
                    try:
                        pygame.mixer.music.set_volume(desired_volume)
                    except pygame.error as error:
                        LOGGER.warning(
                            "Could not change background music volume: %s", error
                        )
                        music_available = False
                    else:
                        music_volume = desired_volume

            renderer.draw(screen, session)
            pygame.display.flip()
            await asyncio.sleep(0)
    finally:
        pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
