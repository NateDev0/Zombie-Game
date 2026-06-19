"""World coordinate system for map positions and interactables."""

from __future__ import annotations

from dataclasses import dataclass
import math

import pygame


@dataclass(frozen=True)
class WorldPosition:
    """A position on the full map in world pixels."""

    x: float
    y: float

    def as_tuple(self) -> tuple[float, float]:
        return (self.x, self.y)

    def as_int_tuple(self) -> tuple[int, int]:
        return (int(self.x), int(self.y))

    def distance_to(self, other: WorldPosition) -> float:
        return math.hypot(self.x - other.x, self.y - other.y)

    def offset(self, dx: float, dy: float) -> WorldPosition:
        return WorldPosition(self.x + dx, self.y + dy)


@dataclass
class WorldRect:
    """Axis-aligned rectangle in world space."""

    x: float
    y: float
    width: float
    height: float

    @property
    def center(self) -> WorldPosition:
        return WorldPosition(self.x + self.width / 2, self.y + self.height / 2)

    def contains(self, position: WorldPosition) -> bool:
        return (
            self.x <= position.x <= self.x + self.width
            and self.y <= position.y <= self.y + self.height
        )

    def clamp_position(self, position: WorldPosition) -> WorldPosition:
        return WorldPosition(
            max(self.x, min(position.x, self.x + self.width)),
            max(self.y, min(position.y, self.y + self.height)),
        )


def point_in_polygon(position: WorldPosition, polygon: list[tuple[float, float]]) -> bool:
    """Return True if a world position is inside a polygon (ray-casting)."""
    if len(polygon) < 3:
        return False

    x, y = position.x, position.y
    inside = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        intersects = ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / (yj - yi) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def world_bounds(map_width: int, map_height: int) -> WorldRect:
    return WorldRect(0, 0, map_width, map_height)


def clamp_to_map(
    position: WorldPosition, map_width: int, map_height: int, margin: float = 0
) -> WorldPosition:
    """Keep a position inside the map, optionally inset by margin."""
    bounds = world_bounds(map_width, map_height)
    if margin > 0:
        bounds = WorldRect(margin, margin, map_width - margin * 2, map_height - margin * 2)
    return bounds.clamp_position(position)


def screen_to_world(
    screen_pos: pygame.Vector2,
    camera_offset: pygame.Vector2,
    zoom: float,
) -> WorldPosition:
    """Convert a screen pixel to a world coordinate."""
    return WorldPosition(
        screen_pos.x / zoom + camera_offset.x,
        screen_pos.y / zoom + camera_offset.y,
    )


def world_to_screen(
    world_pos: WorldPosition,
    camera_offset: pygame.Vector2,
    zoom: float,
) -> pygame.Vector2:
    """Convert a world coordinate to a screen pixel."""
    return pygame.Vector2(
        (world_pos.x - camera_offset.x) * zoom,
        (world_pos.y - camera_offset.y) * zoom,
    )
