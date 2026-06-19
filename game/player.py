"""Player character that moves around the map."""

from __future__ import annotations

import pygame

from game.coordinates import WorldPosition
from game.constants import (
    GRAVITY,
    JUMP_CHARGE_EXPONENT,
    JUMP_CHARGE_SHOW_TIME,
    JUMP_CHARGE_TIME,
    JUMP_SPEED,
    MAP_HEIGHT,
    MAP_WIDTH,
    MAX_JUMP_MULTIPLIER,
    PLAYER_MAX_HEALTH,
    PLAYER_SIZE,
)


class Player:
    def __init__(
        self,
        sprite: pygame.Surface,
        start_position: WorldPosition | None = None,
    ) -> None:
        self._source_sprite = sprite
        self.set_world_size(PLAYER_SIZE[0])
        self.position = start_position or WorldPosition(MAP_WIDTH / 2, MAP_HEIGHT / 2)
        self.velocity = pygame.Vector2(0, 0)
        self.vertical_velocity = 0.0
        self.on_ground = False
        self.jump_charge = 0.0  # seconds the jump key has been held
        self.is_charging = False
        self.max_health = PLAYER_MAX_HEALTH
        self.health = PLAYER_MAX_HEALTH
        self.max_armor = 100
        self.armor = 0
        self.facing = 1  # 1 = right, -1 = left (for drawing the weapon)

    @property
    def is_alive(self) -> bool:
        return self.health > 0

    def take_damage(self, amount: int) -> None:
        # Armor absorbs damage first, then health.
        if self.armor > 0:
            absorbed = min(self.armor, amount)
            self.armor -= absorbed
            amount -= absorbed
        self.health = max(0, self.health - amount)

    def add_armor(self, amount: int) -> None:
        self.armor = min(self.max_armor, self.armor + amount)

    def heal(self, amount: int) -> None:
        self.health = min(self.max_health, self.health + amount)

    def heal_full(self) -> None:
        self.health = self.max_health

    @property
    def charge_fraction(self) -> float:
        """How full the jump charge is, from 0.0 to 1.0."""
        return min(self.jump_charge / JUMP_CHARGE_TIME, 1.0)

    @property
    def show_charge_bar(self) -> bool:
        """Only show the charge bar after holding past the tap threshold."""
        return self.is_charging and self.jump_charge >= JUMP_CHARGE_SHOW_TIME

    def reset_motion(self) -> None:
        """Clear momentum (used when changing scenes)."""
        self.velocity.update(0, 0)
        self.vertical_velocity = 0.0
        self.on_ground = False
        self.jump_charge = 0.0
        self.is_charging = False

    def begin_charge(self) -> None:
        """Start charging a jump (call on jump-key press, platformer only)."""
        if self.on_ground:
            self.is_charging = True
            self.jump_charge = 0.0

    def release_jump(self) -> None:
        """Release the charged jump (call on jump-key release)."""
        if self.is_charging and self.on_ground:
            fraction = self.charge_fraction
            multiplier = 1.0 + (fraction**JUMP_CHARGE_EXPONENT) * (
                MAX_JUMP_MULTIPLIER - 1.0
            )
            self.vertical_velocity = -JUMP_SPEED * multiplier
            self.on_ground = False
        self.is_charging = False
        self.jump_charge = 0.0

    def set_world_size(self, size: float) -> None:
        """Scale the character to ``size`` world pixels, preserving aspect ratio.

        Different scenes can use different sizes (e.g. the character appears
        larger inside the armoury than on the zoomed-out world map).
        """
        src_w, src_h = self._source_sprite.get_width(), self._source_sprite.get_height()
        scale = min(size / src_w, size / src_h)
        self.sprite = pygame.transform.smoothscale(
            self._source_sprite,
            (max(1, int(src_w * scale)), max(1, int(src_h * scale))),
        )
        self.half_width = self.sprite.get_width() / 2
        self.half_height = self.sprite.get_height() / 2

    @property
    def world_position(self) -> WorldPosition:
        return self.position

    def handle_input(self) -> None:
        keys = pygame.key.get_pressed()
        self.velocity.update(0, 0)

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            self.velocity.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            self.velocity.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.velocity.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.velocity.x += 1

        if self.velocity.length_squared() > 0:
            self.velocity = self.velocity.normalize()

    def update(self, dt: float, scene) -> None:
        if scene.movement_mode == "platformer":
            self._update_platformer(dt, scene)
        else:
            self._update_topdown(dt, scene)

    @staticmethod
    def _current_speed(scene) -> float:
        """Walk speed, or sprint speed while a Shift key is held."""
        keys = pygame.key.get_pressed()
        sprinting = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        return scene.sprint_speed if sprinting else scene.walk_speed

    def _update_topdown(self, dt: float, scene) -> None:
        """Free 8-directional movement, blocked by non-walkable areas.

        Movement is resolved one axis at a time so the player slides along
        walls and building edges instead of sticking to them.
        """
        self.is_charging = False
        self.jump_charge = 0.0
        self.handle_input()

        speed = self._current_speed(scene)
        dx = self.velocity.x * speed * dt
        dy = self.velocity.y * speed * dt

        candidate = self.position.offset(dx, 0)
        if scene.is_walkable(candidate):
            self.position = candidate

        candidate = self.position.offset(0, dy)
        if scene.is_walkable(candidate):
            self.position = candidate

    def _update_platformer(self, dt: float, scene) -> None:
        """Side-scroller movement: left/right walk, gravity, and jumping."""
        keys = pygame.key.get_pressed()

        # Horizontal movement (A/D or Left/Right).
        direction = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            direction -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            direction += 1

        dx = direction * self._current_speed(scene) * dt
        candidate = self.position.offset(dx, 0)
        if scene.is_walkable(candidate):
            self.position = candidate

        # The floor/ceiling are the bottom/top of the walkable bounds.
        bounds = scene.walkable_bounds
        floor_y = bounds.y + bounds.height
        ceiling_y = bounds.y

        # Charge jump: press W / Up / Space to start charging (begin_charge),
        # release to jump (release_jump) - both driven by key events so the
        # jump always fires on release. Here we only build the charge while
        # the key is held and the player is grounded.
        if self.on_ground and self.is_charging:
            self.jump_charge = min(self.jump_charge + dt, JUMP_CHARGE_TIME)
        elif not self.on_ground:
            self.is_charging = False
            self.jump_charge = 0.0

        # Gravity.
        self.vertical_velocity += GRAVITY * dt
        new_y = self.position.y + self.vertical_velocity * dt

        if new_y >= floor_y:
            new_y = floor_y
            self.vertical_velocity = 0.0
            self.on_ground = True
        elif new_y <= ceiling_y:
            new_y = ceiling_y
            if self.vertical_velocity < 0:
                self.vertical_velocity = 0.0

        self.position = WorldPosition(self.position.x, new_y)

    def draw(self, screen: pygame.Surface, camera) -> None:
        camera.draw_sprite(screen, self.sprite, self.position)
