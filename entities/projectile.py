from entities.base import Base
from entities.unit import Unit
from config import PROJECTILE_SPEED


class Projectile:
    def __init__(
        self,
        x: float,
        y: float,
        target: Unit | Base,
        damage: int,
        speed: float = PROJECTILE_SPEED,
    ) -> None:
        if damage < 0:
            raise ValueError("Projectile damage cannot be negative")
        if speed <= 0:
            raise ValueError("Projectile speed must be positive")

        self.x = float(x)
        self.y = float(y)
        self.target = target
        self.damage = damage
        self.speed = float(speed)
        self.direction = 1 if target.rect.centerx >= self.x else -1
        self.active = True

    def update(self, dt: float) -> bool:
        if dt < 0:
            raise ValueError("Delta time cannot be negative")
        if not self.active:
            return False
        if not self.target.alive:
            self.active = False
            return False

        self.x += self.direction * self.speed * dt
        target_rect = self.target.rect
        if self.direction > 0 and self.x >= target_rect.left:
            return True
        if self.direction < 0 and self.x <= target_rect.right:
            return True
        return False


class Meteor:
    def __init__(
        self, x: float, y: float, target_y: float, fall_seconds: float = 0.5
    ) -> None:
        if fall_seconds <= 0:
            raise ValueError("Meteor fall duration must be positive")

        self.x = float(x)
        self.start_y = float(y)
        self.y = float(y)
        self.target_y = float(target_y)
        self.fall_seconds = float(fall_seconds)
        self.elapsed = 0.0
        self.active = True

    def update(self, dt: float) -> bool:
        if dt < 0:
            raise ValueError("Delta time cannot be negative")
        if not self.active:
            return False

        self.elapsed = min(self.fall_seconds, self.elapsed + dt)
        progress = self.elapsed / self.fall_seconds
        self.y = self.start_y + (self.target_y - self.start_y) * progress
        if progress >= 1.0:
            self.y = self.target_y
            self.active = False
            return True
        return False
