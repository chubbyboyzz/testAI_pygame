import pygame

from config import BASE_HP, BASE_WIDTH, GROUND_Y


class Base:
    HEIGHT = 120

    def __init__(
        self, team: str, x: float, y: float = GROUND_Y, width: int = BASE_WIDTH
    ) -> None:
        if team not in {"player", "enemy"}:
            raise ValueError(f"Unknown team: {team}")
        if width <= 0:
            raise ValueError("Base width must be positive")

        self.team = team
        self.x = float(x)
        self.y = float(y)
        self.width = width
        self.hp = BASE_HP
        self.max_hp = BASE_HP

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            round(self.x),
            round(self.y) - self.HEIGHT,
            self.width,
            self.HEIGHT,
        )

    @property
    def is_destroyed(self) -> bool:
        return self.hp <= 0

    @property
    def alive(self) -> bool:
        return not self.is_destroyed

    def take_damage(self, amount: int) -> bool:
        if amount < 0:
            raise ValueError("Damage cannot be negative")
        self.hp = max(0, self.hp - amount)
        return self.is_destroyed
