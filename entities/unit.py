from typing import TYPE_CHECKING

import pygame

from config import GROUND_Y, SPRITE_RENDER_SIZES, UNIT_STATS
from systems.asset_manager import AssetManager

if TYPE_CHECKING:
    from entities.base import Base


class Unit:
    MOVE = "MOVE"
    ATTACK = "ATTACK"
    DEAD = "DEAD"

    ANIMATION_FPS = 10.0
    VALID_STATES = {MOVE, ATTACK, DEAD}

    def __init__(
        self, team: str, unit_type: str, x: float, assets: AssetManager
    ) -> None:
        if team not in {"player", "enemy"}:
            raise ValueError(f"Unknown team: {team}")
        if unit_type not in UNIT_STATS:
            raise ValueError(f"Unknown unit type: {unit_type}")

        self.team = team
        self.unit_type = unit_type
        self.x = float(x)
        self.y = float(GROUND_Y)
        self.direction = 1 if team == "player" else -1
        self.stats = UNIT_STATS[unit_type]
        self.max_hp = self.stats["hp"]
        self.hp = self.max_hp
        self.attack_timer = 0.0
        self.target: Unit | Base | None = None
        self.anim_timer = 0.0
        self.frame_index = 0
        self._state = self.MOVE
        self._animation_state = ""
        self._assets = assets
        self.frames: list[pygame.Surface] = []
        self._sync_animation()

    @property
    def state(self) -> str:
        return self._state

    @state.setter
    def state(self, value: str) -> None:
        if value not in self.VALID_STATES:
            raise ValueError(f"Unknown unit state: {value}")
        if value == self.DEAD:
            self.hp = 0
        elif self.hp <= 0:
            value = self.DEAD
        self._state = value
        self._sync_animation()

    @property
    def rect(self) -> pygame.Rect:
        width, height = self.stats["size"]
        return pygame.Rect(
            round(self.x - width / 2),
            round(self.y) - height,
            width,
            height,
        )

    @property
    def render_rect(self) -> pygame.Rect:
        width, height = SPRITE_RENDER_SIZES[self.unit_type]
        return pygame.Rect(
            round(self.x - width / 2),
            round(self.y) - height,
            width,
            height,
        )

    @property
    def image(self) -> pygame.Surface:
        self._sync_animation()
        return self.frames[self.frame_index]

    @property
    def alive(self) -> bool:
        return self.state != self.DEAD and self.hp > 0

    def set_state(self, value: str) -> None:
        self.state = value

    def take_damage(self, amount: int) -> bool:
        if amount < 0:
            raise ValueError("Damage cannot be negative")
        if not self.alive:
            return False
        self.hp = max(0, self.hp - amount)
        if self.hp == 0:
            self.state = self.DEAD
            return True
        return False

    def update(self, dt: float) -> None:
        if dt < 0:
            raise ValueError("Delta time cannot be negative")
        self._sync_animation()
        if self.state == self.DEAD:
            return

        if self.state == self.MOVE:
            self.x += self.direction * self.stats["speed"] * dt
        elif self.state == self.ATTACK:
            self.attack_timer = max(0.0, self.attack_timer - dt)

        self.anim_timer += dt
        frame_duration = 1.0 / self.ANIMATION_FPS
        while self.anim_timer >= frame_duration:
            self.anim_timer -= frame_duration
            self.frame_index = (self.frame_index + 1) % len(self.frames)

    def _sync_animation(self) -> None:
        if self._animation_state == self.state and self.frames:
            return

        self.frames = self._assets.get_animation(
            self.unit_type, self.team, self.state
        )
        self._animation_state = self.state
        self.frame_index = 0
        self.anim_timer = 0.0
