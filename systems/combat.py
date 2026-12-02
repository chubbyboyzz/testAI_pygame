from entities.base import Base
from entities.projectile import Projectile
from entities.unit import Unit
from config import ULTIMATE_DAMAGE


class CombatSystem:
    def update(
        self,
        units: list[Unit],
        bases: list[Base],
        projectiles: list[Projectile],
        dt: float,
    ) -> None:
        if dt < 0:
            raise ValueError("Delta time cannot be negative")

        for unit in units:
            if not unit.alive:
                unit.state = Unit.DEAD
                unit.target = None
                continue

            target = self._find_target(unit, units, bases)
            unit.target = target
            unit.state = Unit.ATTACK if target is not None else Unit.MOVE
            unit.update(dt)

            if target is None or unit.attack_timer > 0:
                continue

            if unit.unit_type == "ranger":
                projectiles.append(
                    Projectile(
                        unit.rect.centerx,
                        unit.rect.centery,
                        target,
                        unit.stats["damage"],
                    )
                )
            else:
                target.take_damage(unit.stats["damage"])
            unit.attack_timer = unit.stats["attack_cd"]

        remaining_projectiles = []
        for projectile in projectiles:
            if projectile.update(dt):
                if projectile.target.alive:
                    projectile.target.take_damage(projectile.damage)
                projectile.active = False
            if projectile.active:
                remaining_projectiles.append(projectile)
        projectiles[:] = remaining_projectiles

    @staticmethod
    def apply_meteor_damage(enemy_units: list[Unit]) -> None:
        for unit in enemy_units:
            if unit.team == "enemy" and unit.alive:
                unit.take_damage(ULTIMATE_DAMAGE)

    @staticmethod
    def _find_target(
        unit: Unit, units: list[Unit], bases: list[Base]
    ) -> Unit | Base | None:
        candidates: list[tuple[int, Unit | Base]] = []
        for target in units:
            if target is unit or target.team == unit.team or not target.alive:
                continue

            delta = target.x - unit.x
            if delta * unit.direction < 0:
                continue
            if unit.direction > 0:
                distance = target.rect.left - unit.rect.right
            else:
                distance = unit.rect.left - target.rect.right
            edge_distance = max(0, distance)
            if edge_distance <= unit.stats["range"]:
                candidates.append((edge_distance, target))

        for target in bases:
            if target.team == unit.team or not target.alive:
                continue

            target_center = target.rect.centerx
            if (target_center - unit.x) * unit.direction < 0:
                continue
            if unit.direction > 0:
                distance = target.rect.left - unit.rect.right
            else:
                distance = unit.rect.left - target.rect.right
            edge_distance = max(0, distance)
            if edge_distance <= unit.stats["range"]:
                candidates.append((edge_distance, target))

        if not candidates:
            return None
        return min(candidates, key=lambda candidate: candidate[0])[1]
