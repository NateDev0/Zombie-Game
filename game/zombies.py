"""Overworld zombies that spawn around the player and chase them."""

from __future__ import annotations

import math
import random

import pygame

from game.assets import ASSETS_DIR, load_image
from game.constants import (
    COLOR_HP_BACK,
    ZOMBIE_ATTACK_COOLDOWN,
    ZOMBIE_CONTACT_RANGE,
    ZOMBIE_DAMAGE,
    ZOMBIE_HEALTH,
    ZOMBIE_MAX,
    ZOMBIE_SIZE,
    ZOMBIE_SPAWN_INTERVAL,
    ZOMBIE_SPAWN_MAX_DIST,
    ZOMBIE_SPAWN_MIN_DIST,
    ZOMBIE_SPEED,
)
from game.coordinates import WorldPosition, point_in_polygon


def _scale_to(sprite: pygame.Surface, size: int) -> pygame.Surface:
    w, h = sprite.get_width(), sprite.get_height()
    scale = min(size / w, size / h)
    return pygame.transform.smoothscale(sprite, (max(1, int(w * scale)), max(1, int(h * scale))))


def make_zombie_sprite() -> pygame.Surface:
    """Load and scale the zombie sprite (shared by the horde and house zombies)."""
    return _scale_to(load_image(ASSETS_DIR / "zombie.png", alpha=True), ZOMBIE_SIZE)


class Zombie:
    def __init__(self, sprite: pygame.Surface, position: WorldPosition) -> None:
        self._base_sprite = sprite
        self.sprite = sprite
        self.half_w = sprite.get_width() / 2
        self.half_h = sprite.get_height() / 2
        self.position = position
        self.max_hp = ZOMBIE_HEALTH
        self.hp = ZOMBIE_HEALTH
        self.alive = True
        self.attack_cooldown = 0.0
        self.facing = 1

    def hitbox(self) -> pygame.Rect:
        rect = pygame.Rect(0, 0, int(self.half_w * 1.4), int(self.half_h * 1.7))
        rect.center = (int(self.position.x), int(self.position.y))
        return rect

    def take_damage(self, amount: int) -> None:
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def update(self, dt: float, player, scene) -> None:
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)

        dx = player.world_position.x - self.position.x
        dy = player.world_position.y - self.position.y
        dist = math.hypot(dx, dy)
        if dx < -2:
            self.facing = -1
        elif dx > 2:
            self.facing = 1

        if dist > ZOMBIE_CONTACT_RANGE and dist > 0:
            step = ZOMBIE_SPEED * dt
            self.position = self.position.offset(dx / dist * step, dy / dist * step)

        if dist <= ZOMBIE_CONTACT_RANGE + 6 and self.attack_cooldown <= 0:
            player.take_damage(ZOMBIE_DAMAGE)
            self.attack_cooldown = ZOMBIE_ATTACK_COOLDOWN

    def draw(self, screen: pygame.Surface, camera) -> None:
        sprite = self._base_sprite
        if self.facing < 0:
            sprite = pygame.transform.flip(sprite, True, False)
        camera.draw_sprite(screen, sprite, self.position)

        # Small health bar above wounded zombies.
        if self.hp < self.max_hp:
            screen_pos = camera.world_to_screen(self.position)
            w = int(self.half_w * 2 * camera.zoom)
            h = max(3, int(5 * camera.zoom))
            x = int(screen_pos.x - w / 2)
            y = int(screen_pos.y - self.half_h * camera.zoom - h - 4)
            pygame.draw.rect(screen, COLOR_HP_BACK, (x, y, w, h))
            pygame.draw.rect(screen, (200, 70, 70), (x, y, int(w * self.hp / self.max_hp), h))


class Horde:
    """Spawns and manages the overworld zombies."""

    def __init__(self) -> None:
        self._sprite = make_zombie_sprite()
        self.zombies: list[Zombie] = []
        self.spawn_timer = ZOMBIE_SPAWN_INTERVAL * 0.5

    def clear(self) -> None:
        self.zombies.clear()

    def _spawn_position(self, player, scene) -> WorldPosition | None:
        for _ in range(12):
            angle = random.uniform(0, math.tau)
            dist = random.uniform(ZOMBIE_SPAWN_MIN_DIST, ZOMBIE_SPAWN_MAX_DIST)
            x = player.world_position.x + math.cos(angle) * dist
            y = player.world_position.y + math.sin(angle) * dist
            x = max(40, min(x, scene.width - 40))
            y = max(40, min(y, scene.height - 40))
            pos = WorldPosition(x, y)
            blocked = any(point_in_polygon(pos, poly) for poly in scene.blocked_polygons)
            if not blocked:
                return pos
        return None

    def update(self, dt: float, player, scene) -> None:
        self.spawn_timer -= dt
        if self.spawn_timer <= 0 and len(self.zombies) < ZOMBIE_MAX:
            pos = self._spawn_position(player, scene)
            if pos is not None:
                self.zombies.append(Zombie(self._sprite, pos))
            self.spawn_timer = ZOMBIE_SPAWN_INTERVAL + random.uniform(-0.8, 1.2)

        for zombie in self.zombies:
            zombie.update(dt, player, scene)
        self.zombies = [z for z in self.zombies if z.alive]

    def draw(self, screen: pygame.Surface, camera) -> None:
        for zombie in self.zombies:
            zombie.draw(screen, camera)
