import logging
from pathlib import Path

import pygame

from config import (
    BGM_PATH,
    COLOR_BLACK,
    COLOR_FALLBACK,
    SPRITE_RENDER_SIZES,
)


LOGGER = logging.getLogger(__name__)

CELL_SIZES = {
    "melee": (64, 64),
    "ranger": (192, 192),
    "tank": (320, 320),
}

ANIMATION_FILES = {
    "ranger": {
        "IDLE": "Archer_Idle.png",
        "MOVE": "Archer_Run.png",
        "ATTACK": "Archer_Shoot.png",
        "DEFENCE": "Archer_Idle.png",
        "DEAD": "Archer_Idle.png",
    },
    "tank": {
        "IDLE": "Lancer_Idle.png",
        "MOVE": "Lancer_Run.png",
        "ATTACK": "Lancer_Right_Attack.png",
        "DEFENCE": "Lancer_Right_Defence.png",
        "DEAD": "Lancer_Idle.png",
    },
}

MELEE_ANIMATION_FILES = {
    "blue": {
        "IDLE": "knight_idle_strip.png",
        "MOVE": "knight_walk_strip.png",
        "ATTACK": "knight_attack_strip.png",
        "DEFENCE": "knight_hurt_strip.png",
        "DEAD": "knight_death_strip.png",
    },
    "red": {
        "IDLE": "skeleton_warrior_idle_strip.png",
        "MOVE": "skeleton_warrior_walk_strip.png",
        "ATTACK": "skeleton_warrior_attack_strip.png",
        "DEFENCE": "skeleton_warrior_hurt_strip.png",
        "DEAD": "skeleton_warrior_death_strip.png",
    },
}

STATE_ALIASES = {
    "RUN": "MOVE",
    "WALK": "MOVE",
    "SHOOT": "ATTACK",
    "RIGHT_ATTACK": "ATTACK",
    "DEFEND": "DEFENCE",
    "DEFENSE": "DEFENCE",
}


class AssetManager:
    def __init__(self, project_root: Path) -> None:
        self.project_root = Path(project_root).resolve()
        self.assets_directory = self.project_root / "assets"
        self._asset_paths: dict[str, Path] = {}
        self._asset_names: dict[str, Path] = {}
        self._static_cache: dict[tuple[Path, tuple[int, int]], pygame.Surface] = {}
        self._animation_cache: dict[
            tuple[str, str, str], list[pygame.Surface]
        ] = {}

        if self.assets_directory.exists():
            for path in sorted(self.assets_directory.rglob("*")):
                if path.is_file():
                    relative_path = path.relative_to(self.assets_directory)
                    self._asset_paths[relative_path.as_posix().casefold()] = path
                    self._asset_names.setdefault(path.name.casefold(), path)

    def get_static(self, name: str, size: tuple[int, int]) -> pygame.Surface:
        if size[0] <= 0 or size[1] <= 0:
            raise ValueError("Surface dimensions must be positive")

        image_path = self._resolve_asset_path(name)
        cache_key = (image_path, size)
        cached_surface = self._static_cache.get(cache_key)
        if cached_surface is not None:
            return cached_surface

        source = self._load_image(image_path)
        if source is None:
            return self._fallback_surface(size)

        scaled = pygame.transform.scale(source, size)
        self._static_cache[cache_key] = scaled
        return scaled

    def get_animation(
        self, unit_type: str, team: str, state: str
    ) -> list[pygame.Surface]:
        normalized_type = unit_type.casefold()
        if normalized_type not in SPRITE_RENDER_SIZES:
            raise ValueError(f"Unknown unit type: {unit_type}")

        team_folder, flip_for_enemy = self._normalize_team(team)
        normalized_state = state.upper()
        normalized_state = STATE_ALIASES.get(normalized_state, normalized_state)
        state_files = (
            MELEE_ANIMATION_FILES[team_folder]
            if normalized_type == "melee"
            else ANIMATION_FILES[normalized_type]
        )
        if normalized_state not in state_files:
            raise ValueError(f"Unknown animation state: {state}")

        cache_key = (normalized_type, team_folder, normalized_state)
        cached_frames = self._animation_cache.get(cache_key)
        if cached_frames is not None:
            return cached_frames

        filename = state_files[normalized_state]
        if normalized_type == "melee":
            melee_folder = "knight" if team_folder == "blue" else "skeleton_warrior"
            relative_path = (
                Path("dark-fantasy-hd")
                / "dark-fantasy-hd-free-sampler"
                / "sprites"
                / melee_folder
                / filename
            )
        else:
            sprite_folder = "archer" if normalized_type == "ranger" else "lancer"
            relative_path = (
                Path("units")
                / "tiny_swords"
                / team_folder
                / sprite_folder
                / filename
            )

        source = self._load_image(self._resolve_asset_path(str(relative_path)))
        render_size = SPRITE_RENDER_SIZES[normalized_type]
        if source is None:
            frames = [self._fallback_surface(render_size)]
        else:
            frames = self._slice_frames(
                source,
                CELL_SIZES[normalized_type],
                render_size,
                flip_for_enemy,
            )
            if not frames:
                frames = [self._fallback_surface(render_size)]

        self._animation_cache[cache_key] = frames
        return frames

    def load_bgm(self) -> bool:
        music_path = self.project_root / BGM_PATH
        try:
            pygame.mixer.music.load(str(music_path))
        except (OSError, pygame.error) as error:
            LOGGER.warning(
                "Could not load background music at %s: %s", music_path, error
            )
            return False
        return True

    def _resolve_asset_path(self, name: str) -> Path:
        path = Path(name)
        if path.is_absolute():
            return path

        is_assets_path = bool(path.parts) and path.parts[0].casefold() == "assets"
        relative_path = Path(*path.parts[1:]) if is_assets_path else path
        indexed_path = self._asset_paths.get(relative_path.as_posix().casefold())
        if indexed_path is not None:
            return indexed_path

        if not is_assets_path and len(relative_path.parts) == 1:
            named_path = self._asset_names.get(relative_path.name.casefold())
            if named_path is not None:
                return named_path
        return self.assets_directory / relative_path

    @staticmethod
    def _normalize_team(team: str) -> tuple[str, bool]:
        normalized_team = team.casefold()
        if normalized_team in {"player", "blue"}:
            return "blue", False
        if normalized_team in {"enemy", "red"}:
            return "red", True
        raise ValueError(f"Unknown team: {team}")

    def _load_image(self, path: Path) -> pygame.Surface | None:
        try:
            return pygame.image.load(str(path))
        except (OSError, pygame.error) as error:
            LOGGER.warning("Could not load image at %s: %s", path, error)
            return None

    @staticmethod
    def _fallback_surface(size: tuple[int, int]) -> pygame.Surface:
        surface = pygame.Surface(size, pygame.SRCALPHA)
        surface.fill(COLOR_FALLBACK)
        if size[0] > 1 and size[1] > 1:
            pygame.draw.rect(surface, COLOR_BLACK, surface.get_rect(), width=1)
        return surface

    @staticmethod
    def _slice_frames(
        sheet: pygame.Surface,
        cell_size: tuple[int, int],
        render_size: tuple[int, int],
        flip_horizontally: bool,
    ) -> list[pygame.Surface]:
        cell_width, cell_height = cell_size
        columns = sheet.get_width() // cell_width
        rows = sheet.get_height() // cell_height
        if columns == 0 or rows == 0:
            return []

        if sheet.get_width() % cell_width or sheet.get_height() % cell_height:
            LOGGER.warning(
                "Sprite sheet dimensions %sx%s are not divisible by cell size %sx%s",
                sheet.get_width(),
                sheet.get_height(),
                cell_width,
                cell_height,
            )

        render_width, render_height = render_size
        frames = []
        for row in range(rows):
            for column in range(columns):
                cell = sheet.subsurface(
                    pygame.Rect(
                        column * cell_width,
                        row * cell_height,
                        cell_width,
                        cell_height,
                    )
                ).copy()
                content_bounds = cell.get_bounding_rect(min_alpha=1)
                if content_bounds.width == 0 or content_bounds.height == 0:
                    continue

                content = cell.subsurface(content_bounds).copy()
                scale = min(
                    render_width / content.get_width(),
                    render_height / content.get_height(),
                )
                scaled_size = (
                    max(1, round(content.get_width() * scale)),
                    max(1, round(content.get_height() * scale)),
                )
                scaled = pygame.transform.scale(content, scaled_size)
                if flip_horizontally:
                    scaled = pygame.transform.flip(scaled, True, False)

                frame = pygame.Surface(render_size, pygame.SRCALPHA)
                frame.blit(
                    scaled,
                    ((render_width - scaled_size[0]) // 2, render_height - scaled_size[1]),
                )
                frames.append(frame)

        return frames
