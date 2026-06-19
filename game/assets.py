"""Generate placeholder map and character images for development."""

from __future__ import annotations

from pathlib import Path

import pygame

from game.constants import MAP_HEIGHT, MAP_WIDTH, PLAYER_SIZE


ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
ARMOURY_DIR = ASSETS_DIR / "armoury_images"
BOSS_SPRITES_DIR = ASSETS_DIR / "zombie_boss_sprites"


def ensure_assets() -> tuple[Path, Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    map_path = ASSETS_DIR / "map.png"
    player_path = ASSETS_DIR / "player.png"

    if not map_path.exists():
        _create_map_image(map_path)
    if not player_path.exists():
        _create_player_image(player_path)

    return map_path, player_path


def _create_map_image(path: Path) -> None:
    surface = pygame.Surface((MAP_WIDTH, MAP_HEIGHT))
    surface.fill((34, 48, 34))

    # Grass variation tiles
    for y in range(0, MAP_HEIGHT, 64):
        for x in range(0, MAP_WIDTH, 64):
            shade = 30 + ((x // 64 + y // 64) % 3) * 6
            tile_color = (shade, shade + 18, shade)
            pygame.draw.rect(surface, tile_color, (x, y, 64, 64))

    # Coordinate grid every 200 pixels (useful for placing interactables later)
    grid_color = (55, 75, 55)
    for x in range(0, MAP_WIDTH, 200):
        pygame.draw.line(surface, grid_color, (x, 0), (x, MAP_HEIGHT), 1)
    for y in range(0, MAP_HEIGHT, 200):
        pygame.draw.line(surface, grid_color, (0, y), (MAP_WIDTH, y), 1)

    # Paths and landmarks to make movement feel grounded
    pygame.draw.rect(surface, (92, 78, 58), (1400, 0, 180, MAP_HEIGHT))
    pygame.draw.rect(surface, (92, 78, 58), (0, 1050, MAP_WIDTH, 140))
    pygame.draw.circle(surface, (48, 62, 92), (800, 600), 120)
    pygame.draw.circle(surface, (58, 72, 102), (2400, 1700), 90)
    pygame.draw.rect(surface, (70, 55, 45), (500, 400, 220, 160))
    pygame.draw.rect(surface, (70, 55, 45), (2500, 500, 260, 180))

    pygame.image.save(surface, str(path))


def _create_player_image(path: Path) -> None:
    surface = pygame.Surface(PLAYER_SIZE, pygame.SRCALPHA)
    body_color = (70, 130, 210)
    outline_color = (20, 40, 80)

    pygame.draw.circle(surface, body_color, (24, 14), 10)
    pygame.draw.rect(surface, body_color, (14, 22, 20, 20), border_radius=4)
    pygame.draw.circle(surface, outline_color, (24, 14), 10, 2)
    pygame.draw.rect(surface, outline_color, (14, 22, 20, 20), 2, border_radius=4)

    pygame.image.save(surface, str(path))


def create_interactable_sprite(color: tuple[int, int, int], label: str) -> pygame.Surface:
    surface = pygame.Surface((40, 40), pygame.SRCALPHA)
    pygame.draw.rect(surface, color, (4, 12, 32, 24), border_radius=4)
    pygame.draw.circle(surface, color, (20, 10), 8)
    font = pygame.font.SysFont("consolas", 11, bold=True)
    text = font.render(label[:1].upper(), True, (255, 255, 255))
    surface.blit(text, text.get_rect(center=(20, 22)))
    return surface


def create_key_icon(size: int = 64) -> pygame.Surface:
    """Draw a simple gold key (used for the boss drop and hotbar icon)."""
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    gold = (235, 205, 70)
    edge = (150, 120, 30)
    cy = int(size * 0.5)

    bow_center = (int(size * 0.28), cy)
    bow_r = int(size * 0.2)
    pygame.draw.circle(surface, gold, bow_center, bow_r, max(2, int(bow_r * 0.55)))

    shaft_top = cy - int(size * 0.05)
    shaft_h = max(2, int(size * 0.1))
    shaft_len = int(size * 0.5)
    shaft_x = bow_center[0]
    pygame.draw.rect(surface, gold, (shaft_x, shaft_top, shaft_len, shaft_h))

    tip_x = shaft_x + shaft_len
    pygame.draw.rect(surface, gold, (tip_x - int(size * 0.14), shaft_top, int(size * 0.06), int(size * 0.22)))
    pygame.draw.rect(surface, gold, (tip_x - int(size * 0.04), shaft_top, int(size * 0.06), int(size * 0.3)))

    pygame.draw.circle(surface, edge, bow_center, bow_r, 2)
    return surface


def create_ammo_icon(size: int = 48) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    box = (60, 50, 30)
    brass = (220, 180, 70)
    pygame.draw.rect(s, box, (int(size * 0.18), int(size * 0.45), int(size * 0.64), int(size * 0.4)), border_radius=3)
    for i in range(3):
        x = int(size * (0.26 + i * 0.18))
        pygame.draw.rect(s, brass, (x, int(size * 0.18), int(size * 0.1), int(size * 0.32)))
        pygame.draw.rect(s, (180, 140, 50), (x, int(size * 0.18), int(size * 0.1), int(size * 0.1)))
    return s


def create_medkit_icon(size: int = 48) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.rect(s, (235, 235, 235), (int(size * 0.15), int(size * 0.2), int(size * 0.7), int(size * 0.6)), border_radius=5)
    pygame.draw.rect(s, (200, 50, 50), (int(size * 0.44), int(size * 0.3), int(size * 0.12), int(size * 0.4)))
    pygame.draw.rect(s, (200, 50, 50), (int(size * 0.3), int(size * 0.44), int(size * 0.4), int(size * 0.12)))
    return s


def create_armour_icon(size: int = 48) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    pts = [
        (size * 0.5, size * 0.12),
        (size * 0.85, size * 0.28),
        (size * 0.72, size * 0.8),
        (size * 0.5, size * 0.9),
        (size * 0.28, size * 0.8),
        (size * 0.15, size * 0.28),
    ]
    pygame.draw.polygon(s, (90, 150, 210), pts)
    pygame.draw.polygon(s, (40, 80, 140), pts, 3)
    return s


def create_gun_icon(size: int = 48) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    metal = (70, 70, 80)
    grip = (60, 45, 35)
    pygame.draw.rect(s, metal, (int(size * 0.12), int(size * 0.4), int(size * 0.68), int(size * 0.14)))
    pygame.draw.rect(s, grip, (int(size * 0.2), int(size * 0.52), int(size * 0.14), int(size * 0.28)))
    pygame.draw.rect(s, metal, (int(size * 0.55), int(size * 0.3), int(size * 0.12), int(size * 0.16)))
    return s


def create_chest_sprite(size: int = 64, opened: bool = False) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    wood = (140, 92, 48)
    dark = (90, 58, 30)
    gold = (220, 180, 70)
    body = pygame.Rect(int(size * 0.12), int(size * 0.4), int(size * 0.76), int(size * 0.45))
    pygame.draw.rect(s, wood, body, border_radius=4)
    pygame.draw.rect(s, dark, body, 3, border_radius=4)
    if opened:
        lid = pygame.Rect(int(size * 0.12), int(size * 0.18), int(size * 0.76), int(size * 0.16))
        pygame.draw.rect(s, dark, lid, border_radius=4)
    else:
        lid = pygame.Rect(int(size * 0.12), int(size * 0.28), int(size * 0.76), int(size * 0.18))
        pygame.draw.rect(s, wood, lid, border_radius=6)
        pygame.draw.rect(s, dark, lid, 3, border_radius=6)
        pygame.draw.rect(s, gold, (int(size * 0.46), int(size * 0.36), int(size * 0.08), int(size * 0.18)))
    return s


def load_image(path: Path, alpha: bool = False) -> pygame.Surface:
    """Load an image, converting it for fast blitting."""
    surface = pygame.image.load(str(path))
    return surface.convert_alpha() if alpha else surface.convert()
