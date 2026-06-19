"""The armoury boss: an animated, arm-swinging zombie with multiple attacks.

Attacks
-------
* swipe  - a close-range double-arm smash.
* slam   - the boss leaps toward the player and lands, sending two shockwaves
           racing along the floor that must be jumped over.
* acid   - the boss lobs acid that lands on the floor and lingers for 10s,
           hurting the player while they stand in it.
"""

from __future__ import annotations

import math
import random

import pygame

from game.assets import BOSS_SPRITES_DIR, load_image
from game.constants import (
    ACID_FOOT_BAND,
    ACID_PUDDLE_DURATION,
    ACID_PUDDLE_WIDTH,
    ACID_TICK_INTERVAL,
    BOSS_ACID_DAMAGE,
    BOSS_ACID_THROW_SPEED,
    BOSS_ACID_WINDUP,
    BOSS_ATTACK_COOLDOWN,
    BOSS_ATTACK_DAMAGE,
    BOSS_ATTACK_RANGE,
    BOSS_ATTACK_WINDUP,
    BOSS_ENGAGE_RANGE,
    BOSS_MAX_HEALTH,
    BOSS_MOVE_SPEED,
    BOSS_SLAM_DAMAGE,
    BOSS_SLAM_JUMP_SPEED,
    BOSS_SLAM_WINDUP,
    BOSS_TOUCH_COOLDOWN,
    BOSS_TOUCH_DAMAGE,
    GRAVITY,
    SHOCKWAVE_CLEAR_HEIGHT,
    SHOCKWAVE_LIFETIME,
    SHOCKWAVE_SPEED,
    SHOCKWAVE_WIDTH,
)
from game.coordinates import WorldPosition

# How big the boss is relative to its raw artwork.
_RAW_BODY_HEIGHT = 398
BOSS_BODY_HEIGHT = 470  # world pixels
BOSS_SCALE = BOSS_BODY_HEIGHT / _RAW_BODY_HEIGHT

# The arms are drawn smaller than the body so they look proportional.
ARM_SCALE = BOSS_SCALE * 0.5

# Shoulder attachment points relative to the boss center (world pixels).
LEFT_SHOULDER_OFFSET = (-70, -95)
RIGHT_SHOULDER_OFFSET = (80, -95)
# Pivot (shoulder) point inside each raw arm image.
LEFT_ARM_PIVOT_RAW = (300, 40)
RIGHT_ARM_PIVOT_RAW = (210, 40)

# Where hazards are drawn vertically, relative to the floor (player center max).
_HAZARD_FOOT_RATIO = 0.6


def _blit_rotated(
    surface: pygame.Surface,
    image: pygame.Surface,
    screen_pivot: tuple[float, float],
    image_pivot: tuple[float, float],
    angle: float,
) -> None:
    """Blit `image` rotated by `angle` degrees about `image_pivot`,
    placing that pivot at `screen_pivot`."""
    rect = image.get_rect(
        topleft=(screen_pivot[0] - image_pivot[0], screen_pivot[1] - image_pivot[1])
    )
    offset = pygame.math.Vector2(screen_pivot) - rect.center
    rotated_offset = offset.rotate(-angle)
    center = (screen_pivot[0] - rotated_offset.x, screen_pivot[1] - rotated_offset.y)
    rotated = pygame.transform.rotate(image, angle)
    surface.blit(rotated, rotated.get_rect(center=center))


class Shockwave:
    """A wave that travels along the floor; jump over it to avoid damage."""

    def __init__(self, x: float, floor_y: float, foot_y: float, direction: int) -> None:
        self.x = x
        self.floor_y = floor_y
        self.foot_y = foot_y
        self.direction = direction
        self.age = 0.0
        self.alive = True
        self.struck = False

    def update(self, dt: float) -> None:
        self.x += self.direction * SHOCKWAVE_SPEED * dt
        self.age += dt
        if self.age >= SHOCKWAVE_LIFETIME:
            self.alive = False

    def hits(self, player) -> bool:
        if player.world_position.y < self.floor_y - SHOCKWAVE_CLEAR_HEIGHT:
            return False  # high enough in the air to clear it
        return abs(player.world_position.x - self.x) <= SHOCKWAVE_WIDTH

    def draw(self, screen: pygame.Surface, camera) -> None:
        center = camera.world_to_screen(WorldPosition(self.x, self.foot_y))
        height = int(70 * camera.zoom)
        width = int(SHOCKWAVE_WIDTH * 1.8 * camera.zoom)
        fade = max(0, 255 - int(self.age / SHOCKWAVE_LIFETIME * 200))
        surf = pygame.Surface((width * 2, height * 2), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, (235, 235, 255, fade), surf.get_rect(), max(2, int(3 * camera.zoom)))
        pygame.draw.ellipse(
            surf, (160, 200, 255, fade // 2), surf.get_rect().inflate(-width, -height)
        )
        screen.blit(surf, surf.get_rect(center=(int(center.x), int(center.y - height))))


class AcidPuddle:
    def __init__(self, x: float, floor_y: float, foot_y: float) -> None:
        self.x = x
        self.floor_y = floor_y
        self.foot_y = foot_y
        self.age = 0.0
        self.tick_timer = 0.0
        self.alive = True

    def update(self, dt: float) -> None:
        self.age += dt
        self.tick_timer = max(0.0, self.tick_timer - dt)
        if self.age >= ACID_PUDDLE_DURATION:
            self.alive = False

    def covers(self, player) -> bool:
        if player.world_position.y < self.floor_y - ACID_FOOT_BAND:
            return False
        return abs(player.world_position.x - self.x) <= ACID_PUDDLE_WIDTH / 2

    def ready_to_tick(self) -> bool:
        if self.tick_timer <= 0:
            self.tick_timer = ACID_TICK_INTERVAL
            return True
        return False

    def draw(self, screen: pygame.Surface, camera) -> None:
        center = camera.world_to_screen(WorldPosition(self.x, self.foot_y))
        w = int(ACID_PUDDLE_WIDTH * camera.zoom)
        h = int(46 * camera.zoom)
        alpha = 220 if self.age < ACID_PUDDLE_DURATION - 2 else 120
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, (120, 220, 60, alpha), surf.get_rect())
        pygame.draw.ellipse(surf, (70, 160, 40, alpha), surf.get_rect().inflate(-w // 4, -h // 4))
        screen.blit(surf, surf.get_rect(center=(int(center.x), int(center.y))))


class AcidProjectile:
    def __init__(self, x: float, y: float, vx: float, vy: float, floor_y: float) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.floor_y = floor_y
        self.alive = True
        self.landed = False

    def update(self, dt: float) -> None:
        self.vy += GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y >= self.floor_y:
            self.alive = False
            self.landed = True

    def draw(self, screen: pygame.Surface, camera) -> None:
        pos = camera.world_to_screen(WorldPosition(self.x, self.y))
        r = max(4, int(18 * camera.zoom))
        pygame.draw.circle(screen, (140, 230, 70), (int(pos.x), int(pos.y)), r)
        pygame.draw.circle(screen, (80, 170, 40), (int(pos.x), int(pos.y)), r, 2)


class Boss:
    def __init__(self, position: WorldPosition) -> None:
        body = load_image(BOSS_SPRITES_DIR / "zombie_boss_body.png", alpha=True)
        left = load_image(BOSS_SPRITES_DIR / "zombie_boss_left_arm.png", alpha=True)
        right = load_image(BOSS_SPRITES_DIR / "zombie_boss_right_arm.png", alpha=True)

        self.body = self._scale(body, BOSS_SCALE)
        self.left_arm = self._scale(left, ARM_SCALE)
        self.right_arm = self._scale(right, ARM_SCALE)

        self.left_pivot = (LEFT_ARM_PIVOT_RAW[0] * ARM_SCALE, LEFT_ARM_PIVOT_RAW[1] * ARM_SCALE)
        self.right_pivot = (RIGHT_ARM_PIVOT_RAW[0] * ARM_SCALE, RIGHT_ARM_PIVOT_RAW[1] * ARM_SCALE)

        self.position = position  # center of the body
        self.base_y = position.y  # resting (grounded) center y
        self.vy = 0.0  # vertical velocity (used by the slam leap)
        self.leap_vx = 0.0

        self.max_hp = BOSS_MAX_HEALTH
        self.hp = BOSS_MAX_HEALTH
        self.alive = True

        self.state = "chase"
        self.state_timer = 0.0
        self.attack_cooldown = 1.2
        self.touch_cooldown = 0.0
        self.struck = False
        self.anim_time = 0.0

        self.shockwaves: list[Shockwave] = []
        self.acid_puddles: list[AcidPuddle] = []
        self.acid_projectiles: list[AcidProjectile] = []

        # Cache of zoom-scaled sprites so we don't rescale every frame.
        self._zoom_cache: float | None = None
        self._body_z = self.body
        self._left_z = self.left_arm
        self._right_z = self.right_arm
        self._left_pivot_z = self.left_pivot
        self._right_pivot_z = self.right_pivot

    @staticmethod
    def _scale(image: pygame.Surface, factor: float) -> pygame.Surface:
        w = max(1, int(image.get_width() * factor))
        h = max(1, int(image.get_height() * factor))
        return pygame.transform.smoothscale(image, (w, h))

    # --- combat helpers ----------------------------------------------------
    def hitbox(self) -> pygame.Rect:
        w = self.body.get_width() * 0.55
        h = self.body.get_height() * 0.8
        rect = pygame.Rect(0, 0, int(w), int(h))
        rect.center = (int(self.position.x), int(self.position.y))
        return rect

    def take_damage(self, amount: int) -> None:
        if not self.alive:
            return
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def _floor_y(self, scene) -> float:
        b = scene.walkable_bounds
        return b.y + b.height

    def _foot_y(self, scene, player) -> float:
        return self._floor_y(scene) + player.half_height * _HAZARD_FOOT_RATIO

    # --- AI ----------------------------------------------------------------
    def update(self, dt: float, player, scene) -> None:
        if not self.alive:
            # Hazards still play out so lingering acid/shockwaves finish.
            self._update_hazards(dt, player, scene)
            return

        self.anim_time += dt
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        self.touch_cooldown = max(0.0, self.touch_cooldown - dt)

        floor_y = self._floor_y(scene)
        px = player.world_position.x
        dx = px - self.position.x
        distance = abs(dx)
        facing = 1 if dx >= 0 else -1

        if self.state == "chase":
            if distance > BOSS_ATTACK_RANGE * 0.8:
                self._walk(facing * BOSS_MOVE_SPEED * dt, scene)
            if self.attack_cooldown <= 0 and distance <= BOSS_ENGAGE_RANGE:
                self._choose_attack(distance)

        elif self.state == "swipe_windup":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "swipe_strike"
                self.state_timer = 0.18
                self.struck = False

        elif self.state == "swipe_strike":
            self.state_timer -= dt
            if not self.struck:
                self.struck = True
                if self._melee_hits(player):
                    player.take_damage(BOSS_ATTACK_DAMAGE)
            if self.state_timer <= 0:
                self._enter_cooldown()

        elif self.state == "slam_windup":
            self.state_timer -= dt
            if self.state_timer <= 0:
                # Launch toward the player.
                self.vy = -BOSS_SLAM_JUMP_SPEED
                air_time = 2 * BOSS_SLAM_JUMP_SPEED / GRAVITY
                self.leap_vx = max(-700, min(700, dx / air_time))
                self.state = "slam_air"

        elif self.state == "slam_air":
            self.vy += GRAVITY * dt
            self.position = self.position.offset(self.leap_vx * dt, self.vy * dt)
            self.position = WorldPosition(
                max(150, min(self.position.x, scene.width - 150)), self.position.y
            )
            if self.position.y >= self.base_y:
                self.position = WorldPosition(self.position.x, self.base_y)
                self.vy = 0.0
                foot_y = self._foot_y(scene, player)
                self.shockwaves.append(Shockwave(self.position.x, floor_y, foot_y, -1))
                self.shockwaves.append(Shockwave(self.position.x, floor_y, foot_y, 1))
                self._enter_cooldown()

        elif self.state == "acid_windup":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self._spit_acid(player, scene)
                self._enter_cooldown()

        elif self.state == "cooldown":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "chase"

        # Contact damage when overlapping the player (grounded only).
        if (
            self.state not in ("slam_air",)
            and self.touch_cooldown <= 0
            and self.hitbox().colliderect(player_hitbox(player))
        ):
            player.take_damage(BOSS_TOUCH_DAMAGE)
            self.touch_cooldown = BOSS_TOUCH_COOLDOWN

        self._update_hazards(dt, player, scene)

    def _walk(self, dx: float, scene) -> None:
        new_x = max(150, min(self.position.x + dx, scene.width - 150))
        self.position = WorldPosition(new_x, self.position.y)

    def _choose_attack(self, distance: float) -> None:
        if distance <= BOSS_ATTACK_RANGE:
            # Up close the boss mostly swings its arms; specials are rarer.
            choice = random.choices(
                ["swipe", "slam", "acid"], weights=[72, 14, 14]
            )[0]
        else:
            # Too far to swing: usually close the distance, occasionally a special.
            choice = random.choices(
                ["approach", "slam", "acid"], weights=[58, 20, 22]
            )[0]
            if choice == "approach":
                self.attack_cooldown = 0.3  # short pause, then keep chasing
                return

        if choice == "swipe":
            self.state = "swipe_windup"
            self.state_timer = BOSS_ATTACK_WINDUP
        elif choice == "slam":
            self.state = "slam_windup"
            self.state_timer = BOSS_SLAM_WINDUP
        else:
            self.state = "acid_windup"
            self.state_timer = BOSS_ACID_WINDUP

    def _enter_cooldown(self) -> None:
        self.state = "cooldown"
        self.state_timer = BOSS_ATTACK_COOLDOWN
        self.attack_cooldown = BOSS_ATTACK_COOLDOWN

    def _melee_hits(self, player) -> bool:
        dx = abs(player.world_position.x - self.position.x)
        dy = abs(player.world_position.y - self.position.y)
        return dx <= BOSS_ATTACK_RANGE + 60 and dy <= self.body.get_height() * 0.6

    def _spit_acid(self, player, scene) -> None:
        floor_y = self._floor_y(scene)
        mouth = self.position.offset(0, -self.body.get_height() * 0.25)
        target_x = player.world_position.x
        vy = -BOSS_ACID_THROW_SPEED
        # Time for the lob to fall back to the floor from the mouth height.
        a = 0.5 * GRAVITY
        b = vy
        c = mouth.y - floor_y
        disc = max(0.0, b * b - 4 * a * c)
        t = (-b + math.sqrt(disc)) / (2 * a) if a else 1.0
        vx = (target_x - mouth.x) / t if t > 0 else 0.0
        self.acid_projectiles.append(AcidProjectile(mouth.x, mouth.y, vx, vy, floor_y))

    def _update_hazards(self, dt: float, player, scene) -> None:
        floor_y = self._floor_y(scene)
        foot_y = self._foot_y(scene, player)

        for wave in self.shockwaves:
            wave.update(dt)
            if not wave.struck and wave.hits(player):
                wave.struck = True
                player.take_damage(BOSS_SLAM_DAMAGE)
        self.shockwaves = [w for w in self.shockwaves if w.alive]

        for proj in self.acid_projectiles:
            proj.update(dt)
            if proj.landed:
                self.acid_puddles.append(AcidPuddle(proj.x, floor_y, foot_y))
        self.acid_projectiles = [p for p in self.acid_projectiles if p.alive]

        for puddle in self.acid_puddles:
            puddle.update(dt)
            if puddle.covers(player) and puddle.ready_to_tick():
                player.take_damage(BOSS_ACID_DAMAGE)
        self.acid_puddles = [p for p in self.acid_puddles if p.alive]

    # --- arm animation -----------------------------------------------------
    def _arm_angles(self) -> tuple[float, float]:
        idle = math.sin(self.anim_time * 2.0) * 5.0
        if self.state in ("swipe_windup", "slam_windup", "acid_windup"):
            t = max(0.0, self.state_timer)
            base = {"swipe_windup": BOSS_ATTACK_WINDUP, "slam_windup": BOSS_SLAM_WINDUP, "acid_windup": BOSS_ACID_WINDUP}[self.state]
            progress = 1.0 - t / base if base else 1.0
            raise_amt = 50.0 * progress
            return idle + raise_amt, idle - raise_amt
        if self.state == "swipe_strike":
            return idle - 60.0, idle + 60.0
        if self.state in ("slam_air",):
            return idle + 35.0, idle - 35.0
        return idle, -idle

    # --- rendering ---------------------------------------------------------
    def draw(self, screen: pygame.Surface, camera) -> None:
        # Floor hazards first so the boss/player stand in front of them.
        for puddle in self.acid_puddles:
            puddle.draw(screen, camera)

        if self.alive:
            self._draw_body(screen, camera)

        for wave in self.shockwaves:
            wave.draw(screen, camera)
        for proj in self.acid_projectiles:
            proj.draw(screen, camera)

    def _ensure_zoom_cache(self, zoom: float) -> None:
        if self._zoom_cache == zoom:
            return
        self._zoom_cache = zoom
        self._body_z = self._scale(self.body, zoom)
        self._left_z = self._scale(self.left_arm, zoom)
        self._right_z = self._scale(self.right_arm, zoom)
        self._left_pivot_z = (self.left_pivot[0] * zoom, self.left_pivot[1] * zoom)
        self._right_pivot_z = (self.right_pivot[0] * zoom, self.right_pivot[1] * zoom)

    def _draw_body(self, screen: pygame.Surface, camera) -> None:
        zoom = camera.zoom
        self._ensure_zoom_cache(zoom)
        left_angle, right_angle = self._arm_angles()

        left_attach = self.position.offset(*LEFT_SHOULDER_OFFSET)
        right_attach = self.position.offset(*RIGHT_SHOULDER_OFFSET)

        left_screen = camera.world_to_screen(left_attach)
        right_screen = camera.world_to_screen(right_attach)
        body_screen = camera.world_to_screen(self.position)

        # Both arms are drawn behind the body so they never cover it.
        _blit_rotated(
            screen, self._left_z, (left_screen.x, left_screen.y), self._left_pivot_z, left_angle
        )
        _blit_rotated(
            screen, self._right_z, (right_screen.x, right_screen.y), self._right_pivot_z, right_angle
        )
        screen.blit(
            self._body_z, self._body_z.get_rect(center=(int(body_screen.x), int(body_screen.y)))
        )


def player_hitbox(player) -> pygame.Rect:
    rect = pygame.Rect(0, 0, int(player.half_width * 1.4), int(player.half_height * 1.8))
    rect.center = (int(player.world_position.x), int(player.world_position.y))
    return rect
