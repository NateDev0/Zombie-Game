"""Seeded procedural house interiors: rooms, doorways, loot, and chests.

Generation is deterministic from (world_seed, house_id), so a given saved world
always produces the same interior, while a brand-new world is different.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import pygame

from game.assets import (
    ASSETS_DIR,
    create_ammo_icon,
    create_armour_icon,
    create_chest_sprite,
    create_medkit_icon,
    load_image,
)
from game.coordinates import WorldPosition, WorldRect

LOOT_ICON_SIZE = 46
CHEST_SIZE = 70

_ICON_CACHE: dict[str, pygame.Surface] = {}
_CHEST_CACHE: dict[bool, pygame.Surface] = {}
_AK_ICON: pygame.Surface | None = None


def _ak_icon() -> pygame.Surface:
    """The AK-47 sprite, used both as floor loot and the picked-up weapon icon."""
    global _AK_ICON
    if _AK_ICON is None:
        raw = load_image(ASSETS_DIR / "AK47.png", alpha=True)
        scale = 70 / max(raw.get_width(), raw.get_height())
        _AK_ICON = pygame.transform.smoothscale(
            raw, (max(1, int(raw.get_width() * scale)), max(1, int(raw.get_height() * scale)))
        )
    return _AK_ICON


def _loot_icon(kind: str) -> pygame.Surface:
    if kind == "gun":
        return _ak_icon()
    if kind not in _ICON_CACHE:
        if kind == "ammo":
            img = create_ammo_icon(LOOT_ICON_SIZE)
        elif kind == "armour":
            img = create_armour_icon(LOOT_ICON_SIZE)
        else:
            img = create_medkit_icon(LOOT_ICON_SIZE)
        _ICON_CACHE[kind] = img
    return _ICON_CACHE[kind]


def _chest_sprite(opened: bool) -> pygame.Surface:
    if opened not in _CHEST_CACHE:
        _CHEST_CACHE[opened] = create_chest_sprite(CHEST_SIZE, opened=opened)
    return _CHEST_CACHE[opened]


@dataclass
class LootItem:
    id: str
    name: str
    kind: str  # "ammo" | "armour" | "medkit" | "gun"
    amount: int
    position: WorldPosition | None
    icon: pygame.Surface
    taken: bool = False


@dataclass
class Chest:
    position: WorldPosition
    contents: list[LootItem]
    opened: bool = False


@dataclass
class HouseLayout:
    surface: pygame.Surface
    walkable_rects: list[WorldRect]
    spawn: WorldPosition
    exit_pos: WorldPosition
    loot: list[LootItem]
    chests: list[Chest] = field(default_factory=list)
    zombie_spawns: list[WorldPosition] = field(default_factory=list)
    width: int = 0
    height: int = 0

    def chest_near(self, pos: WorldPosition, radius: float = 160) -> Chest | None:
        for chest in self.chests:
            if not chest.opened and chest.position.distance_to(pos) <= radius:
                return chest
        return None

    def open_chest(self, chest: Chest) -> None:
        chest.opened = True
        n = max(1, len(chest.contents))
        for i, item in enumerate(chest.contents):
            ang = (i / n) * math.tau
            item.position = chest.position.offset(math.cos(ang) * 95, math.sin(ang) * 95 - 10)
            self.loot.append(item)
        chest.contents = []

    def nearest_loot(self, pos: WorldPosition, radius: float = 95) -> LootItem | None:
        """The closest un-taken floor item within reach (for E-to-pick-up)."""
        best: LootItem | None = None
        best_dist = radius
        for item in self.loot:
            if item.taken or item.position is None:
                continue
            d = item.position.distance_to(pos)
            if d <= best_dist:
                best, best_dist = item, d
        return best

    def draw(self, screen: pygame.Surface, camera) -> None:
        for chest in self.chests:
            camera.draw_sprite(screen, _chest_sprite(chest.opened), chest.position)
        for item in self.loot:
            if not item.taken and item.position is not None:
                camera.draw_sprite(screen, item.icon, item.position)


def _make_loot(rng: random.Random, position: WorldPosition | None, in_chest: bool = False) -> LootItem:
    if in_chest:
        kind = rng.choices(["ammo", "armour", "medkit", "gun"], weights=[32, 26, 24, 18])[0]
    else:
        kind = rng.choices(["ammo", "armour", "medkit", "gun"], weights=[44, 22, 25, 9])[0]

    if kind == "ammo":
        name, amount, item_id = "Ammo", rng.choice([15, 30, 30, 45]), "ammo"
    elif kind == "armour":
        name, amount, item_id = "Armour", rng.choice([15, 25, 40]), "armour"
    elif kind == "medkit":
        name, amount, item_id = "Medkit", 40, "medkit"
    else:  # only the AK-47 exists as a working weapon for now
        name, amount, item_id = "AK-47", 1, "ak47"

    return LootItem(item_id, name, kind, amount, position, _loot_icon(kind))


def _rand_point(rng: random.Random, rect: WorldRect, inset: float = 55) -> WorldPosition:
    x = rng.uniform(rect.x + inset, rect.x + rect.width - inset)
    y = rng.uniform(rect.y + inset, rect.y + rect.height - inset)
    return WorldPosition(x, y)


def generate_house(
    world_seed: int,
    house_id: str,
    width: int = 1240,
    height: int = 820,
) -> HouseLayout:
    rng = random.Random(f"{world_seed}|{house_id}")
    margin = 70
    cols = rng.choice([2, 3, 3])
    rows = rng.choice([2, 2, 3])
    cellw = (width - 2 * margin) // cols
    cellh = (height - 2 * margin) // rows
    wall = 40
    door_gap = 150

    rooms: dict[tuple[int, int], WorldRect] = {}
    for c in range(cols):
        for r in range(rows):
            x = margin + c * cellw + wall // 2
            y = margin + r * cellh + wall // 2
            rooms[(c, r)] = WorldRect(x, y, cellw - wall, cellh - wall)

    # Maze (randomized DFS) so every room is reachable.
    edges: set[frozenset] = set()
    visited = {(rng.randrange(cols), rng.randrange(rows))}
    stack = list(visited)
    while stack:
        c, r = stack[-1]
        nbrs = [
            (c + dc, r + dr)
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1))
            if 0 <= c + dc < cols and 0 <= r + dr < rows and (c + dc, r + dr) not in visited
        ]
        if nbrs:
            nxt = rng.choice(nbrs)
            edges.add(frozenset(((c, r), nxt)))
            visited.add(nxt)
            stack.append(nxt)
        else:
            stack.pop()

    # A few extra doorways create loops between rooms.
    for c in range(cols):
        for r in range(rows):
            for nc, nr in ((c + 1, r), (c, r + 1)):
                if nc < cols and nr < rows:
                    e = frozenset(((c, r), (nc, nr)))
                    if e not in edges and rng.random() < 0.18:
                        edges.add(e)

    doors: list[WorldRect] = []
    for e in edges:
        (ac, ar), (bc, br) = sorted(e)
        if ac == bc:  # vertically stacked rooms -> horizontal doorway
            boundary_y = margin + max(ar, br) * cellh
            cx = margin + ac * cellw + cellw // 2
            doors.append(WorldRect(cx - door_gap // 2, boundary_y - wall, door_gap, wall * 2))
        else:  # side-by-side rooms -> vertical doorway
            boundary_x = margin + max(ac, bc) * cellw
            cy = margin + ar * cellh + cellh // 2
            doors.append(WorldRect(boundary_x - wall, cy - door_gap // 2, wall * 2, door_gap))

    walkable_rects = list(rooms.values()) + doors

    # Render the interior to a surface.
    surface = pygame.Surface((width, height))
    surface.fill((46, 42, 38))
    floor = (122, 100, 74)
    board = (108, 88, 64)
    for rect in rooms.values():
        area = (int(rect.x), int(rect.y), int(rect.width), int(rect.height))
        pygame.draw.rect(surface, floor, area)
        for bx in range(int(rect.x), int(rect.x + rect.width), 64):
            pygame.draw.line(surface, board, (bx, int(rect.y)), (bx, int(rect.y + rect.height)), 1)
        pygame.draw.rect(surface, (72, 64, 54), area, 4)
    for d in doors:
        pygame.draw.rect(surface, floor, (int(d.x), int(d.y), int(d.width), int(d.height)))

    entrance_cell = (cols // 2, rows - 1)
    eroom = rooms[entrance_cell]
    spawn = WorldPosition(eroom.x + eroom.width / 2, eroom.y + eroom.height * 0.65)
    exit_pos = WorldPosition(eroom.x + eroom.width / 2, eroom.y + eroom.height - 34)

    loot: list[LootItem] = []
    chests: list[Chest] = []
    zombie_spawns: list[WorldPosition] = []
    for cell, rect in rooms.items():
        is_entrance = cell == entrance_cell
        count = rng.choices([0, 1, 2, 3], weights=[25, 40, 25, 10])[0]
        if is_entrance:
            count = min(count, 1)
        for _ in range(count):
            loot.append(_make_loot(rng, _rand_point(rng, rect)))
        if not is_entrance and rng.random() < 0.4:
            contents = [_make_loot(rng, None, in_chest=True) for _ in range(rng.randint(1, 3))]
            chests.append(Chest(_rand_point(rng, rect, inset=90), contents))
        if not is_entrance and rng.random() < 0.38 and len(zombie_spawns) < 4:
            zombie_spawns.append(_rand_point(rng, rect, inset=70))

    return HouseLayout(
        surface=surface,
        walkable_rects=walkable_rects,
        spawn=spawn,
        exit_pos=exit_pos,
        loot=loot,
        chests=chests,
        zombie_spawns=zombie_spawns,
        width=width,
        height=height,
    )
