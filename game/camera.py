"""Camera that follows the player and shows a zoomed-in view of the map."""

from __future__ import annotations

import pygame

from game.coordinates import WorldPosition, world_to_screen
from game.constants import SCREEN_HEIGHT, SCREEN_WIDTH


class Camera:
    """Tracks a world position and converts between world and screen space."""

    def __init__(
        self,
        screen_width: int = SCREEN_WIDTH,
        screen_height: int = SCREEN_HEIGHT,
        world_width: int = 0,
        world_height: int = 0,
        zoom: float = 1.0,
    ) -> None:
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.world_width = world_width
        self.world_height = world_height
        self.zoom = zoom
        self.offset = pygame.Vector2(0, 0)

    def follow(self, target: WorldPosition) -> None:
        """Center the camera on a world position, clamped to map edges.

        ``offset`` is the top-left corner of the view in world space, so we
        place the target at the center by subtracting half the visible area.
        """
        view_w = self.screen_width / self.zoom
        view_h = self.screen_height / self.zoom

        self.offset.x = target.x - view_w / 2
        self.offset.y = target.y - view_h / 2

        # Keep the view inside the map. If the map is smaller than the view on
        # an axis, center the map on that axis instead.
        if self.world_width >= view_w:
            self.offset.x = max(0, min(self.offset.x, self.world_width - view_w))
        else:
            self.offset.x = (self.world_width - view_w) / 2

        if self.world_height >= view_h:
            self.offset.y = max(0, min(self.offset.y, self.world_height - view_h))
        else:
            self.offset.y = (self.world_height - view_h) / 2

    def world_to_screen(self, position: WorldPosition) -> pygame.Vector2:
        return world_to_screen(position, self.offset, self.zoom)

    def screen_to_world(self, screen_pos: pygame.Vector2) -> WorldPosition:
        from game.coordinates import screen_to_world

        return screen_to_world(screen_pos, self.offset, self.zoom)

    def visible_world_rect(self) -> pygame.Rect:
        """World-space rectangle currently visible on screen."""
        width = self.screen_width / self.zoom
        height = self.screen_height / self.zoom
        return pygame.Rect(self.offset.x, self.offset.y, width, height)

    def draw_map(self, screen: pygame.Surface, map_surface: pygame.Surface) -> None:
        """Render the zoomed, cropped portion of the map image."""
        visible = self.visible_world_rect()

        source = pygame.Rect(
            int(visible.x),
            int(visible.y),
            int(visible.width),
            int(visible.height),
        )
        source.clamp_ip(map_surface.get_rect())

        if source.width <= 0 or source.height <= 0:
            return

        cropped = map_surface.subsurface(source)
        scaled = pygame.transform.smoothscale(cropped, (self.screen_width, self.screen_height))
        screen.blit(scaled, (0, 0))

    def draw_sprite(
        self,
        screen: pygame.Surface,
        sprite: pygame.Surface,
        world_pos: WorldPosition,
        anchor: str = "center",
    ) -> None:
        """Draw a world sprite at its screen position, scaled by the zoom level.

        The sprite's pixel size is treated as a world-space size, so it scales
        with the map as the camera zooms in and out.
        """
        screen_pos = self.world_to_screen(world_pos)

        scaled_width = max(1, int(sprite.get_width() * self.zoom))
        scaled_height = max(1, int(sprite.get_height() * self.zoom))
        scaled = pygame.transform.smoothscale(sprite, (scaled_width, scaled_height))

        if anchor == "center":
            rect = scaled.get_rect(center=(int(screen_pos.x), int(screen_pos.y)))
        else:
            rect = scaled.get_rect(topleft=(int(screen_pos.x), int(screen_pos.y)))

        screen.blit(scaled, rect)
