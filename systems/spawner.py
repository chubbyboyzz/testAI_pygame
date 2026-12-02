import math
import random

from entities.unit import Unit
from systems.asset_manager import AssetManager
from config import KILL_REWARD_FRACTION, UNIT_STATS


ENEMY_WAVES = (
    (30.0, 4.0, {"melee": 80, "ranger": 20, "tank": 0}),
    (75.0, 3.0, {"melee": 50, "ranger": 35, "tank": 15}),
    (120.0, 2.2, {"melee": 35, "ranger": 35, "tank": 30}),
    (math.inf, 1.5, {"melee": 30, "ranger": 40, "tank": 30}),
)


class SpawnerSystem:
    def __init__(self, rng: random.Random, assets: AssetManager) -> None:
        self.rng = rng
        self.assets = assets
        self.enemy_spawn_timer = 0.0

    def try_spawn_player(
        self,
        unit_type: str,
        spawn_x: float,
        gold: int,
        cooldown_remaining: float,
    ) -> tuple[Unit | None, int, float]:
        stats = UNIT_STATS.get(unit_type)
        if stats is None:
            raise ValueError(f"Unknown unit type: {unit_type}")
        if gold < stats["cost"] or cooldown_remaining > 0:
            return None, gold, cooldown_remaining

        unit = Unit("player", unit_type, spawn_x, self.assets)
        return unit, gold - stats["cost"], stats["spawn_cd"]

    @staticmethod
    def get_enemy_wave(
        elapsed_seconds: float,
    ) -> tuple[float, dict[str, int]]:
        if elapsed_seconds < 0:
            raise ValueError("Elapsed time cannot be negative")

        for boundary, interval, probabilities in ENEMY_WAVES:
            if elapsed_seconds < boundary:
                return interval, probabilities.copy()
        raise RuntimeError("No enemy wave configured for elapsed time")

    def update_enemy(
        self, dt: float, elapsed_seconds: float, spawn_x: float
    ) -> list[Unit]:
        if dt < 0:
            raise ValueError("Delta time cannot be negative")

        interval, _ = self.get_enemy_wave(elapsed_seconds)
        self.enemy_spawn_timer += dt
        spawned_units = []
        while self.enemy_spawn_timer >= interval:
            self.enemy_spawn_timer -= interval
            spawned_units.append(self.spawn_enemy(elapsed_seconds, spawn_x))
        return spawned_units

    def spawn_enemy(self, elapsed_seconds: float, spawn_x: float) -> Unit:
        _, probabilities = self.get_enemy_wave(elapsed_seconds)
        roll = self.rng.randrange(100)
        threshold = 0
        for unit_type in ("melee", "ranger", "tank"):
            threshold += probabilities[unit_type]
            if roll < threshold:
                return Unit("enemy", unit_type, spawn_x, self.assets)

        raise ValueError("Enemy wave probabilities must total 100")

    @staticmethod
    def kill_reward(unit_type: str) -> int:
        stats = UNIT_STATS.get(unit_type)
        if stats is None:
            raise ValueError(f"Unknown unit type: {unit_type}")
        return math.floor(stats["cost"] * KILL_REWARD_FRACTION)
