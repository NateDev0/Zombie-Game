"""Bullets fired by the player's weapon."""

from __future__ import annotations

import pygame

from game.constants import BULLET_LIFETIME, BULLET_RADIUS, BULLET_SPEED
from game.coordinates import WorldPosition


class Bullet:
    def __init__(self, position: WorldPosition, direction: pygame.Vector2, damage: int) -> None:
        self.position = position
        self.velocity = direction.normalize() * BULLET_SPEED if direction.length_squared() else pygame.Vector2(BULLET_SPEED, 0)
        self.damage = damage
        self.age = 0.0
        self.alive = True

    def update(self, dt: float) -> None:
        self.position = self.position.offset(self.velocity.x * dt, self.velocity.y * dt)
        self.age += dt
        if self.age >= BULLET_LIFETIME:
            self.alive = False

    def draw(self, screen: pygame.Surface, camera) -> None:
        screen_pos = camera.world_to_screen(self.position)
        radius = max(2, int(BULLET_RADIUS * camera.zoom))
        pygame.draw.circle(
            screen, (255, 230, 120), (int(screen_pos.x), int(screen_pos.y)), radius
        )
        pygame.draw.circle(
            screen, (255, 170, 40), (int(screen_pos.x), int(screen_pos.y)), radius, 1
        )
