"""Zombie game entry point."""

from __future__ import annotations

import math
import random
import sys

import pygame

from game.assets import (
    ARMOURY_DIR,
    ASSETS_DIR,
    create_key_icon,
    ensure_assets,
    load_image,
)
from game.boss import Boss, _blit_rotated
from game.camera import Camera
from game.constants import (
    AK47_DAMAGE,
    AK47_FIRE_RATE,
    AK47_MAG_SIZE,
    AK47_RELOAD_TIME,
    CAMERA_ZOOM,
    COLOR_BLACK,
    COLOR_HP_BACK,
    COLOR_HP_BOSS,
    COLOR_HP_PLAYER,
    COLOR_UI_BG,
    COLOR_WHITE,
    FPS,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from game.coordinates import WorldPosition
from game.hotbar import Hotbar, Item
from game.player import Player
from game.projectile import Bullet
from game.zombies import Horde, Zombie, make_zombie_sprite

MEDKIT_HEAL = 40
AK47_START_RESERVE = 90
from game.scenes import (
    ARMOURY_BOSS_SPAWN,
    ARMOURY_DOOR_ID,
    ARMOURY_ROOM_1,
    ARMOURY_ROOM_4,
    OUTDOOR,
    OUTDOOR_SPAWN,
    build_scene_manager,
)


def draw_hud(
    screen: pygame.Surface,
    font: pygame.font.Font,
    player_pos: WorldPosition,
) -> None:
    """Show only the player's live coordinates."""
    panel = pygame.Surface((240, 44), pygame.SRCALPHA)
    panel.fill(COLOR_UI_BG)
    screen.blit(panel, (12, 12))

    text = font.render(f"({player_pos.x:.0f}, {player_pos.y:.0f})", True, COLOR_WHITE)
    screen.blit(text, (24, 22))


def draw_bar(
    screen: pygame.Surface,
    rect: pygame.Rect,
    fraction: float,
    color: tuple[int, int, int],
) -> None:
    fraction = max(0.0, min(1.0, fraction))
    pygame.draw.rect(screen, COLOR_HP_BACK, rect)
    fill = pygame.Rect(rect.x, rect.y, int(rect.width * fraction), rect.height)
    pygame.draw.rect(screen, color, fill)
    pygame.draw.rect(screen, (230, 230, 230), rect, 2)


def draw_player_health(screen: pygame.Surface, font: pygame.font.Font, player) -> None:
    rect = pygame.Rect(12, 64, 240, 22)
    draw_bar(screen, rect, player.health / player.max_health, COLOR_HP_PLAYER)
    label = font.render(f"HP {player.health}/{player.max_health}", True, COLOR_WHITE)
    screen.blit(label, label.get_rect(center=rect.center))

    armor_rect = pygame.Rect(12, 88, 240, 12)
    draw_bar(screen, armor_rect, player.armor / player.max_armor, (90, 150, 210))


def draw_boss_health(screen: pygame.Surface, font: pygame.font.Font, boss) -> None:
    rect = pygame.Rect(SCREEN_WIDTH // 2 - 260, 20, 520, 26)
    draw_bar(screen, rect, boss.hp / boss.max_hp, COLOR_HP_BOSS)
    label = font.render("ZOMBIE BOSS", True, COLOR_WHITE)
    screen.blit(label, label.get_rect(center=(rect.centerx, rect.centery)))


def draw_weapon(
    screen: pygame.Surface,
    camera,
    player,
    weapon_img: pygame.Surface,
    mouse_pos: tuple[int, int],
) -> None:
    """Draw the AK47 held at the player's hands, aimed toward the mouse."""
    player_screen = camera.world_to_screen(player.world_position)
    dx = mouse_pos[0] - player_screen.x
    dy = mouse_pos[1] - player_screen.y
    if dx == 0 and dy == 0:
        dx = 1.0
    angle = -math.degrees(math.atan2(dy, dx))
    length = math.hypot(dx, dy) or 1.0
    ux = dx / length

    target_len_world = player.half_height * 1.5
    scale = target_len_world / weapon_img.get_width()
    sw = max(1, int(weapon_img.get_width() * scale * camera.zoom))
    sh = max(1, int(weapon_img.get_height() * scale * camera.zoom))
    gun = pygame.transform.smoothscale(weapon_img, (sw, sh))

    # The grip is the point the hands hold (in the scaled image).
    grip_x = 0.34 * sw
    grip_y = 0.66 * sh
    if dx < 0:
        gun = pygame.transform.flip(gun, False, True)  # keep it upright aiming left
        grip_y = sh - grip_y

    # Place the grip at the player's hands: slightly forward and below center.
    hand_x = player_screen.x + ux * player.half_width * camera.zoom * 0.25
    hand_y = player_screen.y + player.half_height * camera.zoom * 0.28
    _blit_rotated(screen, gun, (hand_x, hand_y), (grip_x, grip_y), angle)


def draw_ammo(
    screen: pygame.Surface,
    font: pygame.font.Font,
    ammo: int,
    reserve: int,
    reloading: bool,
) -> None:
    """Show the magazine + reserve counter (or a reloading notice)."""
    if reloading:
        text = font.render("RELOADING...", True, (255, 200, 90))
    else:
        color = (235, 235, 235) if ammo > 0 else (235, 90, 90)
        text = font.render(f"{ammo}  |  {reserve}", True, color)

    padding = 12
    panel = pygame.Surface(
        (text.get_width() + padding * 2, text.get_height() + padding), pygame.SRCALPHA
    )
    panel.fill(COLOR_UI_BG)
    panel_rect = panel.get_rect(midbottom=(SCREEN_WIDTH - 90, SCREEN_HEIGHT - 84))
    screen.blit(panel, panel_rect)
    screen.blit(text, text.get_rect(center=panel_rect.center))


def build_light_brush(radius: int) -> pygame.Surface:
    """A soft radial brush (opaque center -> transparent edge) used to cut a
    hole of visibility out of the darkness overlay."""
    brush = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for r in range(radius, 0, -1):
        alpha = int(255 * (1 - r / radius))
        pygame.draw.circle(brush, (255, 255, 255, alpha), (radius, radius), r)
    return brush


def draw_darkness(
    screen: pygame.Surface,
    dark_base: pygame.Surface,
    light_brush: pygame.Surface,
    center: tuple[int, int],
) -> None:
    """Darken the screen except for a circle of light around ``center``."""
    overlay = dark_base.copy()
    r = light_brush.get_width() // 2
    overlay.blit(light_brush, (center[0] - r, center[1] - r), special_flags=pygame.BLEND_RGBA_SUB)
    screen.blit(overlay, (0, 0))


def draw_toasts(screen: pygame.Surface, font: pygame.font.Font, toasts: list) -> None:
    """Draw stacked pickup messages just above the hotbar."""
    base_y = SCREEN_HEIGHT - 110
    for i, (text, _) in enumerate(reversed(toasts[-4:])):
        surf = font.render(text, True, (250, 240, 180))
        rect = surf.get_rect(center=(SCREEN_WIDTH // 2, base_y - i * 26))
        bg = pygame.Surface((rect.width + 16, rect.height + 8), pygame.SRCALPHA)
        bg.fill(COLOR_UI_BG)
        screen.blit(bg, bg.get_rect(center=rect.center))
        screen.blit(surf, rect)


def draw_interact_prompt(
    screen: pygame.Surface,
    font: pygame.font.Font,
    prompt: str,
) -> None:
    """Show a centered prompt near the bottom when an interactable is in range."""
    text = font.render(prompt, True, COLOR_WHITE)
    padding = 14
    panel = pygame.Surface(
        (text.get_width() + padding * 2, text.get_height() + padding), pygame.SRCALPHA
    )
    panel.fill(COLOR_UI_BG)
    panel_rect = panel.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 90))
    screen.blit(panel, panel_rect)
    screen.blit(text, text.get_rect(center=panel_rect.center))


def draw_charge_bar(screen: pygame.Surface, camera, player) -> None:
    """Draw a vertical charge meter beside the player while charging a jump."""
    fraction = player.charge_fraction
    if fraction <= 0:
        return

    screen_pos = camera.world_to_screen(player.world_position)
    half_w = player.half_width * camera.zoom
    half_h = player.half_height * camera.zoom

    bar_w = 16
    bar_h = max(60, int(half_h * 2))
    bar_x = int(screen_pos.x + half_w + 12)
    bar_top = int(screen_pos.y - half_h)

    pygame.draw.rect(screen, (35, 35, 45), (bar_x, bar_top, bar_w, bar_h))
    fill_h = int(bar_h * fraction)
    red = int(80 + 160 * fraction)
    green = int(210 - 150 * fraction)
    pygame.draw.rect(
        screen, (red, green, 60), (bar_x, bar_top + bar_h - fill_h, bar_w, fill_h)
    )
    pygame.draw.rect(screen, (230, 230, 230), (bar_x, bar_top, bar_w, bar_h), 2)


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Zombie Game")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 18, bold=True)

    map_path, player_path = ensure_assets()
    player_sprite = load_image(player_path, alpha=True)

    # Fresh random world each launch -> houses are different every time you play,
    # but stay consistent for the whole session.
    world_seed = random.randrange(1, 2_000_000_000)
    player = Player(player_sprite)
    scenes = build_scene_manager(player, world_seed)
    player.position = scenes.current.spawn

    camera = Camera(
        screen_width=SCREEN_WIDTH,
        screen_height=SCREEN_HEIGHT,
        zoom=CAMERA_ZOOM,
    )

    # Weapon + hotbar.
    ak47_img = load_image(ASSETS_DIR / "AK47.png", alpha=True)
    hotbar = Hotbar()
    hotbar.set_item(0, Item(id="ak47", name="AK-47", icon=ak47_img))
    hotbar.select(0)

    # Key drop + door assets.
    key_icon = create_key_icon(64)
    key_world_sprite = pygame.transform.smoothscale(key_icon, (150, 150))
    room1_open_img = load_image(ARMOURY_DIR / "armoury_room_1_door_open.png")

    # Combat state.
    bullets: list[Bullet] = []
    boss: Boss | None = None
    firing = False
    fire_timer = 0.0
    ak_ammo = AK47_MAG_SIZE
    ak_reserve = AK47_START_RESERVE
    reloading = False
    reload_timer = 0.0

    # Boss reward / door progression.
    boss_defeated = False
    has_key = False
    door_open = False
    key_world_pos: WorldPosition | None = None

    # Overworld zombie horde (active on the outdoor map).
    horde = Horde()
    zombies_hostile = True  # dev toggle (press H): off clears + stops the horde

    # House interiors (procedural loot + zombies).
    zombie_sprite = make_zombie_sprite()
    house_zombies: list[Zombie] = []
    current_house_id: str | None = None
    toasts: list[list] = []  # [text, time_left]

    fade_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade_overlay.fill(COLOR_BLACK)
    fade_speed = 600.0
    edge_threshold = 35

    # House darkness: you can only see a radius around you (dim, not pitch-black).
    house_dark_base = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    house_dark_base.fill((0, 0, 0, 170))
    house_light_brush = build_light_brush(300)

    fade_state: str | None = None  # None, "out", or "in"
    fade_alpha = 0.0
    pending_transition: tuple[str, WorldPosition] | None = None

    running = True
    while running:
        # Clamp dt so a single slow frame can't make the jump physics jump
        # wildly (which felt glitchy once combat rendering was added).
        dt = min(clock.tick(FPS) / 1000.0, 1.0 / 30.0)
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_e and fade_state is None:
                    nearby = scenes.current.get_nearby_interactable(player.world_position)
                    layout = getattr(scenes.current, "house_layout", None)
                    chest = layout.chest_near(player.world_position) if layout else None
                    loot = layout.nearest_loot(player.world_position) if layout else None
                    if chest is not None:
                        layout.open_chest(chest)
                        toasts.append(["Opened a chest", 2.5])
                        # Looting is risky: chests can trigger an ambush.
                        if random.random() < 0.6:
                            for _ in range(random.randint(1, 2)):
                                ang = random.uniform(0, math.tau)
                                spot = player.world_position.offset(
                                    math.cos(ang) * 170, math.sin(ang) * 170
                                )
                                house_zombies.append(Zombie(zombie_sprite, spot))
                            toasts.append(["Ambush!", 2.5])
                    elif loot is not None:
                        loot.taken = True
                        if loot.kind == "ammo":
                            ak_reserve += loot.amount
                            toasts.append([f"+{loot.amount} ammo", 2.5])
                        elif loot.kind == "armour":
                            player.add_armor(loot.amount)
                            toasts.append([f"+{loot.amount} armour", 2.5])
                        else:  # medkit or AK-47 -> into the hotbar
                            placed = False
                            for i in range(9):
                                if hotbar.slots[i] is None:
                                    hotbar.set_item(
                                        i, Item(id=loot.id, name=loot.name, icon=loot.icon)
                                    )
                                    placed = True
                                    break
                            if placed:
                                toasts.append([f"Picked up {loot.name}", 2.5])
                            else:
                                loot.taken = False
                                toasts.append(["Hotbar full!", 2.0])
                    elif nearby is not None and nearby.id == ARMOURY_DOOR_ID:
                        if not door_open and has_key:
                            room1 = scenes.scenes[ARMOURY_ROOM_1]
                            room1.map_surface = room1_open_img
                            room1.width = room1_open_img.get_width()
                            room1.height = room1_open_img.get_height()
                            door_open = True
                            has_key = False
                            for i in range(9):
                                slot = hotbar.slots[i]
                                if slot is not None and slot.id == "key":
                                    hotbar.set_item(i, None)
                                    break
                            room1.interactables = [
                                x for x in room1.interactables if x.id != ARMOURY_DOOR_ID
                            ]
                    else:
                        scenes.try_interact()
                elif pygame.K_1 <= event.key <= pygame.K_9:
                    hotbar.select(event.key - pygame.K_1)
                elif event.key == pygame.K_r:
                    if not reloading and ak_ammo < AK47_MAG_SIZE and ak_reserve > 0:
                        reloading = True
                        reload_timer = AK47_RELOAD_TIME
                elif event.key == pygame.K_f:
                    # Use a medkit: prefer the selected slot, else any in the hotbar.
                    med_slot = None
                    if hotbar.selected_item() is not None and hotbar.selected_item().id == "medkit":
                        med_slot = hotbar.selected
                    else:
                        for i in range(9):
                            if hotbar.slots[i] is not None and hotbar.slots[i].id == "medkit":
                                med_slot = i
                                break
                    if med_slot is None:
                        toasts.append(["No medkit", 1.5])
                    elif player.health >= player.max_health:
                        toasts.append(["Health already full", 1.5])
                    else:
                        player.heal(MEDKIT_HEAL)
                        hotbar.set_item(med_slot, None)
                        toasts.append([f"Used Medkit (+{MEDKIT_HEAL} HP)", 2.5])
                elif event.key == pygame.K_h:
                    zombies_hostile = not zombies_hostile
                    if not zombies_hostile:
                        horde.clear()
                elif event.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                    if fade_state is None and scenes.current.movement_mode == "platformer":
                        player.begin_charge()
            elif event.type == pygame.KEYUP:
                if event.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                    player.release_jump()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if hotbar.is_over(event.pos):
                    hotbar.start_drag(event.pos)
                elif fade_state is None:
                    firing = True
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if hotbar.dragging_index is not None:
                    hotbar.drop(event.pos)
                firing = False

        scene = scenes.current

        # Spawn / clear the boss when entering / leaving the boss room.
        if scenes.current_id == ARMOURY_ROOM_4:
            if boss is None and not boss_defeated:
                boss = Boss(ARMOURY_BOSS_SPAWN)
                bullets.clear()
                player.heal_full()
        elif boss is not None:
            boss = None
            bullets.clear()

        # Spawn house zombies on entering a house; clear them on leaving.
        house_layout = getattr(scene, "house_layout", None)
        if house_layout is not None:
            if current_house_id != scenes.current_id:
                current_house_id = scenes.current_id
                house_zombies = [Zombie(zombie_sprite, p) for p in house_layout.zombie_spawns]
        elif current_house_id is not None:
            current_house_id = None
            house_zombies = []

        selected = hotbar.selected_item()
        ak_equipped = selected is not None and selected.id == "ak47"

        if fade_state is None:
            player.update(dt, scene)

            # Overworld zombies chase the player on the outdoor map.
            if scenes.current_id == OUTDOOR and zombies_hostile:
                horde.update(dt, player, scene)

            # House zombies.
            if house_layout is not None:
                for zombie in house_zombies:
                    zombie.update(dt, player, scene)
                house_zombies = [z for z in house_zombies if z.alive]

            # Reloading (pulls rounds from the reserve).
            if reloading:
                reload_timer -= dt
                if reload_timer <= 0:
                    needed = AK47_MAG_SIZE - ak_ammo
                    take = min(needed, ak_reserve)
                    ak_ammo += take
                    ak_reserve -= take
                    reloading = False

            # Shooting.
            can_fire = (
                firing
                and ak_equipped
                and hotbar.dragging_index is None
                and not reloading
                and ak_ammo > 0
            )
            if can_fire:
                fire_timer -= dt
                if fire_timer <= 0:
                    _spawn_bullet(bullets, camera, player, mouse_pos)
                    ak_ammo -= 1
                    fire_timer = 1.0 / AK47_FIRE_RATE
                    if ak_ammo <= 0 and ak_reserve > 0:
                        reloading = True
                        reload_timer = AK47_RELOAD_TIME
            else:
                fire_timer = 0.0

            # Update bullets and resolve boss hits.
            for bullet in bullets:
                bullet.update(dt)
            if boss is not None and boss.alive:
                hb = boss.hitbox()
                for bullet in bullets:
                    if bullet.alive and hb.collidepoint(bullet.position.x, bullet.position.y):
                        boss.take_damage(bullet.damage)
                        bullet.alive = False
            active_zombies = horde.zombies if scenes.current_id == OUTDOOR else house_zombies
            for zombie in active_zombies:
                if not zombie.alive:
                    continue
                zhb = zombie.hitbox()
                for bullet in bullets:
                    if bullet.alive and zhb.collidepoint(bullet.position.x, bullet.position.y):
                        zombie.take_damage(bullet.damage)
                        bullet.alive = False
            bullets[:] = [
                b
                for b in bullets
                if b.alive
                and -200 <= b.position.x <= scene.width + 200
                and -200 <= b.position.y <= scene.height + 200
            ]

            # Boss AI (also runs while dead so lingering hazards finish).
            if boss is not None:
                boss.update(dt, player, scene)

            # The boss drops a key when it dies.
            if boss is not None and not boss.alive and not boss_defeated:
                boss_defeated = True
                floor_y = scene.walkable_bounds.y + scene.walkable_bounds.height
                key_world_pos = WorldPosition(boss.position.x, floor_y - 30)

            # Pick up the dropped key by walking over it.
            if (
                scenes.current_id == ARMOURY_ROOM_4
                and boss_defeated
                and not has_key
                and key_world_pos is not None
                and player.world_position.distance_to(key_world_pos) < 170
            ):
                has_key = True
                for i in range(9):
                    if hotbar.slots[i] is None:
                        hotbar.set_item(i, Item(id="key", name="Key", icon=key_icon))
                        break
                key_world_pos = None

            # Player death -> respawn outside, full health.
            if not player.is_alive:
                player.heal_full()
                player.armor = 0
                bullets.clear()
                boss = None
                horde.clear()
                house_zombies = []
                current_house_id = None
                scenes.go_to(OUTDOOR, OUTDOOR_SPAWN)
                scene = scenes.current

            # Decay pickup toasts.
            for toast in toasts:
                toast[1] -= dt
            toasts = [t for t in toasts if t[1] > 0]

            # Edge transitions.
            exit_target = None
            if scene.left_exit is not None and player.world_position.x <= edge_threshold:
                exit_target = scene.left_exit
            elif (
                scene.right_exit is not None
                and player.world_position.x >= scene.width - edge_threshold
            ):
                exit_target = scene.right_exit

            if exit_target is not None:
                if exit_target[0] == OUTDOOR:
                    pending_transition = exit_target
                    fade_state = "out"
                else:
                    scenes.go_to(exit_target[0], exit_target[1])
                    scene = scenes.current
        elif fade_state == "out":
            fade_alpha += fade_speed * dt
            if fade_alpha >= 255:
                fade_alpha = 255
                if pending_transition is not None:
                    scenes.go_to(pending_transition[0], pending_transition[1])
                    pending_transition = None
                scene = scenes.current
                fade_state = "in"
        elif fade_state == "in":
            fade_alpha -= fade_speed * dt
            if fade_alpha <= 0:
                fade_alpha = 0
                fade_state = None

        camera.world_width = scene.width
        camera.world_height = scene.height
        camera.zoom = scene.zoom
        camera.follow(player.world_position)

        screen.fill(COLOR_BLACK)
        scene.draw(screen, camera, player.world_position)

        if scenes.current_id == OUTDOOR:
            horde.draw(screen, camera)

        if house_layout is not None:
            house_layout.draw(screen, camera)
            for zombie in house_zombies:
                zombie.draw(screen, camera)

        if boss is not None:
            boss.draw(screen, camera)

        # Dropped key (bobbing) waiting to be collected.
        if (
            scenes.current_id == ARMOURY_ROOM_4
            and boss_defeated
            and not has_key
            and key_world_pos is not None
        ):
            bob = math.sin(pygame.time.get_ticks() / 250.0) * 12
            camera.draw_sprite(screen, key_world_sprite, key_world_pos.offset(0, bob))

        for bullet in bullets:
            bullet.draw(screen, camera)

        player.draw(screen, camera)

        if ak_equipped:
            draw_weapon(screen, camera, player, ak47_img, mouse_pos)

        if player.show_charge_bar:
            draw_charge_bar(screen, camera, player)

        # Houses are dark - limited vision makes looting tense.
        if house_layout is not None:
            player_screen = camera.world_to_screen(player.world_position)
            draw_darkness(
                screen,
                house_dark_base,
                house_light_brush,
                (int(player_screen.x), int(player_screen.y)),
            )

        draw_hud(screen, font, player.world_position)
        draw_player_health(screen, font, player)

        state = "ON" if zombies_hostile else "OFF"
        color = (235, 120, 120) if zombies_hostile else (140, 200, 140)
        toggle_text = font.render(f"Zombies: {state}  [H]", True, color)
        screen.blit(toggle_text, (14, 108))

        medkit_count = sum(1 for s in hotbar.slots if s is not None and s.id == "medkit")
        if medkit_count > 0:
            med_text = font.render(f"Medkit x{medkit_count}  [F] to heal", True, (235, 235, 235))
            screen.blit(med_text, (14, 130))

        if boss is not None and boss.alive:
            draw_boss_health(screen, font, boss)

        if ak_equipped:
            draw_ammo(screen, font, ak_ammo, ak_reserve, reloading)

        draw_toasts(screen, font, toasts)

        if fade_state is None:
            nearby = scene.get_nearby_interactable(player.world_position)
            chest_near = (
                house_layout.chest_near(player.world_position)
                if house_layout is not None
                else None
            )
            loot_near = (
                house_layout.nearest_loot(player.world_position)
                if house_layout is not None
                else None
            )
            if chest_near is not None:
                draw_interact_prompt(screen, font, "Press E to open the chest")
            elif loot_near is not None:
                draw_interact_prompt(screen, font, f"Press E to pick up {loot_near.name}")
            elif nearby is not None:
                if nearby.id == ARMOURY_DOOR_ID:
                    prompt = (
                        "Press E to unlock the door"
                        if has_key
                        else "Locked - the boss has the key"
                    )
                else:
                    prompt = nearby.prompt
                draw_interact_prompt(screen, font, prompt)

        hotbar.draw(screen, font, mouse_pos)

        if fade_alpha > 0:
            fade_overlay.set_alpha(int(fade_alpha))
            screen.blit(fade_overlay, (0, 0))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


def _spawn_bullet(bullets: list[Bullet], camera, player, mouse_pos) -> None:
    mouse_world = camera.screen_to_world(pygame.Vector2(mouse_pos))
    direction = pygame.Vector2(
        mouse_world.x - player.world_position.x,
        mouse_world.y - player.world_position.y,
    )
    if direction.length_squared() == 0:
        direction = pygame.Vector2(player.facing, 0)
    unit = direction.normalize()
    player.facing = 1 if unit.x >= 0 else -1
    muzzle = player.world_position.offset(
        unit.x * (player.half_width + 18),
        unit.y * (player.half_width + 18) - player.half_height * 0.15,
    )
    bullets.append(Bullet(muzzle, direction, AK47_DAMAGE))


if __name__ == "__main__":
    main()
