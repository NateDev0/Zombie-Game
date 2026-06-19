"""Scenes, interactables, and world objects positioned by coordinates.

A ``Scene`` is one explorable area (the outdoor map, an armoury room, etc.).
Each scene has its own background image and therefore its own coordinate
system, its own walkable bounds, blocked (no-walk) polygons, and its own
interactables. The ``SceneManager`` tracks which scene is active and handles
moving the player between scenes.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pygame

from game.coordinates import WorldPosition, WorldRect, point_in_polygon
from game.constants import (
    CAMERA_ZOOM,
    COLOR_HIGHLIGHT,
    INTERACT_RANGE,
    PLAYER_SIZE,
    PLAYER_SPEED,
)


@dataclass
class Interactable:
    """Something the player can interact with at a fixed world position.

    If ``target_scene`` is set, pressing the interact key while nearby moves
    the player to that scene (optionally at ``target_spawn``).
    """

    id: str
    name: str
    position: WorldPosition
    sprite: pygame.Surface | None = None
    interact_radius: float = INTERACT_RANGE
    target_scene: str | None = None
    target_spawn: WorldPosition | None = None
    prompt: str = "Press E"

    def is_near(self, player_position: WorldPosition) -> bool:
        return self.position.distance_to(player_position) <= self.interact_radius

    def draw(self, screen: pygame.Surface, camera, player_position: WorldPosition) -> None:
        if self.sprite is not None:
            camera.draw_sprite(screen, self.sprite, self.position)

        if self.is_near(player_position):
            screen_pos = camera.world_to_screen(self.position)
            radius = int(self.interact_radius * camera.zoom)
            pygame.draw.circle(
                screen,
                COLOR_HIGHLIGHT,
                (int(screen_pos.x), int(screen_pos.y)),
                radius,
                2,
            )


@dataclass
class Scene:
    """One explorable area with its own coordinate system."""

    id: str
    map_surface: pygame.Surface
    spawn: WorldPosition
    walkable_bounds: WorldRect | None = None
    # If set, the player may only stand inside one of these rectangles (used by
    # procedurally generated multi-room interiors). Falls back to walkable_bounds.
    walkable_rects: list[WorldRect] | None = None
    blocked_polygons: list[list[tuple[float, float]]] = field(default_factory=list)
    interactables: list[Interactable] = field(default_factory=list)
    bounds_margin: float = 12.0
    # Per-scene camera zoom and character size. None falls back to the
    # global defaults (used by the outdoor world map).
    zoom: float | None = None
    player_world_size: float | None = None
    # "topdown" (free movement) or "platformer" (gravity + jump).
    movement_mode: str = "topdown"
    # Horizontal walk speed in world px/s. None falls back to PLAYER_SPEED.
    # Zoomed-out scenes need a higher value to feel as fast on screen.
    walk_speed: float | None = None
    # Speed while holding Shift. None falls back to walk_speed (no sprint).
    sprint_speed: float | None = None
    # Walking off the far-left / far-right edge transitions here: (scene_id, spawn).
    left_exit: tuple[str, WorldPosition] | None = None
    right_exit: tuple[str, WorldPosition] | None = None

    def __post_init__(self) -> None:
        self.width = self.map_surface.get_width()
        self.height = self.map_surface.get_height()
        if self.walkable_bounds is None:
            self.walkable_bounds = WorldRect(0, 0, self.width, self.height)
        if self.zoom is None:
            self.zoom = CAMERA_ZOOM
        if self.player_world_size is None:
            self.player_world_size = PLAYER_SIZE[0]
        if self.walk_speed is None:
            self.walk_speed = PLAYER_SPEED
        if self.sprint_speed is None:
            self.sprint_speed = self.walk_speed

    def is_walkable(self, position: WorldPosition) -> bool:
        """True if the player's center may occupy this position."""
        if self.walkable_rects is not None:
            inside = any(
                r.x <= position.x <= r.x + r.width and r.y <= position.y <= r.y + r.height
                for r in self.walkable_rects
            )
            if not inside:
                return False
        else:
            b = self.walkable_bounds
            m = self.bounds_margin
            if not (
                b.x + m <= position.x <= b.x + b.width - m
                and b.y + m <= position.y <= b.y + b.height - m
            ):
                return False

        for polygon in self.blocked_polygons:
            if point_in_polygon(position, polygon):
                return False
        return True

    def get_nearby_interactable(self, position: WorldPosition) -> Interactable | None:
        """Return the closest in-range interactable, if any."""
        nearest: Interactable | None = None
        nearest_distance: float | None = None
        for item in self.interactables:
            if item.is_near(position):
                distance = item.position.distance_to(position)
                if nearest_distance is None or distance < nearest_distance:
                    nearest_distance = distance
                    nearest = item
        return nearest

    def draw(self, screen: pygame.Surface, camera, player_position: WorldPosition) -> None:
        camera.draw_map(screen, self.map_surface)
        for item in self.interactables:
            item.draw(screen, camera, player_position)


class SceneManager:
    """Tracks the active scene and moves the player between scenes."""

    def __init__(self, scenes: dict[str, Scene], current_id: str, player) -> None:
        self.scenes = scenes
        self.current_id = current_id
        self.player = player
        self._apply_scene(self.current, self.current.spawn)

    @property
    def current(self) -> Scene:
        return self.scenes[self.current_id]

    def _apply_scene(self, scene: Scene, spawn: WorldPosition | None) -> None:
        self.player.set_world_size(scene.player_world_size)
        self.player.position = spawn or scene.spawn
        self.player.reset_motion()

    def go_to(self, scene_id: str, spawn: WorldPosition | None = None) -> None:
        scene = self.scenes[scene_id]
        self.current_id = scene_id
        self._apply_scene(scene, spawn)

    def try_interact(self) -> Interactable | None:
        """Interact with the nearest interactable; returns it if found."""
        item = self.current.get_nearby_interactable(self.player.position)
        if item is None:
            return None
        if item.target_scene is not None:
            self.go_to(item.target_scene, item.target_spawn)
        return item
