"""Scene definitions: the outdoor map and the armoury interior rooms.

Coordinates here are in WORLD pixels and match the numbers shown in the HUD,
so you can stand somewhere in-game, read the coordinate, and use it here.

Armoury layout (a horizontal sequence of side-view corridors):
    outside  <->  room 1  <->  room 2  <->  room 3  ( <-> room 4 later )
Going RIGHT goes deeper into the armoury; going LEFT backtracks toward the exit.
"""

from __future__ import annotations

from game.assets import (
    ARMOURY_DIR,
    ASSETS_DIR,
    create_interactable_sprite,
    load_image,
)
from game.coordinates import WorldPosition, WorldRect
from game.house import generate_house
from game.world import Interactable, Scene, SceneManager

# --- Scene ids -------------------------------------------------------------
OUTDOOR = "outdoor"
ARMOURY_ROOM_1 = "armoury_room_1"
ARMOURY_ROOM_2 = "armoury_room_2"
ARMOURY_ROOM_3 = "armoury_room_3"
ARMOURY_ROOM_4 = "armoury_room_4"
HOUSE_1 = "house_1"

# --- Houses (enterable buildings on the outdoor map) ------------------------
# House 1 footprint on the outdoor map (no-walk area) and its door.
HOUSE_1_POLYGON: list[tuple[float, float]] = [
    (467, 645),
    (598, 645),
    (605, 825),
    (452, 825),
]
HOUSE_1_ENTRANCE = WorldPosition(532, 825)  # door on the outdoor map
HOUSE_1_RETURN = WorldPosition(532, 865)  # where you land outside on exit
HOUSE_1_ZOOM = 3.0
HOUSE_1_PLAYER_SIZE = 74

# --- Armoury building footprint on the outdoor map (no-walk area) -----------
# The 4 corners of the building, in world coordinates.
ARMOURY_BUILDING_POLYGON: list[tuple[float, float]] = [
    (481, 278),
    (199, 430),
    (101, 372),
    (406, 67),
]

# Extra no-walk area on the outdoor map (corners ordered to form a clean polygon).
OUTDOOR_BLOCK_1: list[tuple[float, float]] = [
    (1291, 629),
    (1349, 816),
    (606, 821),
    (601, 660),
    (605, 186),
]

# Where the player stands outside to enter, and where they return on exit.
ARMOURY_ENTRANCE = WorldPosition(441, 315)
OUTDOOR_RETURN = WorldPosition(441, 410)
OUTDOOR_SPAWN = WorldPosition(1000, 1000)

# --- Shared armoury room settings ------------------------------------------
# Side-view corridors (each image is 2000x2000). Rooms 1-3 share the same
# floor/ceiling and physics.
#   floor (max player center y):   977
#   ceiling (min player center y): 766
ARMOURY_ZOOM = 0.5
ARMOURY_PLAYER_SIZE = 260
# Higher than the default speed because the armoury is zoomed out (0.5x),
# which otherwise makes walking look very slow on screen.
ARMOURY_WALK_SPEED = 650
ARMOURY_SPRINT_SPEED = 1100  # while holding Shift
ARMOURY_BOUNDS = WorldRect(0, 766, 2000, 211)

# Floor y used for spawns (matches the bottom of ARMOURY_BOUNDS).
_FLOOR_Y = 977
# Spawn just inside an edge after a transition (away from the edge trigger).
SPAWN_LEFT = WorldPosition(120, _FLOOR_Y)
SPAWN_RIGHT = WorldPosition(1880, _FLOOR_Y)
# Entering from outside drops you near the left (exit) side of room 1.
ARMOURY_ENTER_SPAWN = WorldPosition(200, _FLOOR_Y)

# The locked door in room 1 (opened with the key the boss drops).
ARMOURY_DOOR_ID = "armoury_room1_door"
ARMOURY_ROOM_1_DOOR = WorldPosition(938, 900)

# Where the boss stands when you enter the boss room (center of its body).
ARMOURY_BOSS_SPAWN = WorldPosition(1450, 800)


def _armoury_room(
    scene_id: str,
    image_name: str,
    left_exit: tuple[str, WorldPosition] | None,
    right_exit: tuple[str, WorldPosition] | None,
    spawn: WorldPosition,
) -> Scene:
    """Build one armoury corridor room with the shared settings."""
    return Scene(
        id=scene_id,
        map_surface=load_image(ARMOURY_DIR / image_name),
        spawn=spawn,
        walkable_bounds=ARMOURY_BOUNDS,
        bounds_margin=0,
        zoom=ARMOURY_ZOOM,
        player_world_size=ARMOURY_PLAYER_SIZE,
        movement_mode="platformer",
        walk_speed=ARMOURY_WALK_SPEED,
        sprint_speed=ARMOURY_SPRINT_SPEED,
        left_exit=left_exit,
        right_exit=right_exit,
    )


def build_scene_manager(player, world_seed: int = 0) -> SceneManager:
    """Load images and assemble all scenes, returning a ready SceneManager.

    ``world_seed`` drives procedural house interiors so a saved world is
    consistent across reloads but differs between worlds.
    """
    outdoor_map = load_image(ASSETS_DIR / "map.png")
    door_marker = create_interactable_sprite((180, 140, 70), "E")

    house_1_layout = generate_house(world_seed, HOUSE_1)

    outdoor = Scene(
        id=OUTDOOR,
        map_surface=outdoor_map,
        spawn=OUTDOOR_SPAWN,
        blocked_polygons=[ARMOURY_BUILDING_POLYGON, HOUSE_1_POLYGON, OUTDOOR_BLOCK_1],
        interactables=[
            Interactable(
                id="armoury_entrance",
                name="Armoury",
                position=ARMOURY_ENTRANCE,
                sprite=door_marker,
                interact_radius=70,
                target_scene=ARMOURY_ROOM_1,
                target_spawn=ARMOURY_ENTER_SPAWN,
                prompt="Press E to enter the Armoury",
            ),
            Interactable(
                id="house_1_entrance",
                name="House",
                position=HOUSE_1_ENTRANCE,
                sprite=door_marker,
                interact_radius=70,
                target_scene=HOUSE_1,
                target_spawn=house_1_layout.spawn,
                prompt="Press E to enter the House",
            ),
        ],
    )

    house_1 = Scene(
        id=HOUSE_1,
        map_surface=house_1_layout.surface,
        spawn=house_1_layout.spawn,
        walkable_rects=house_1_layout.walkable_rects,
        bounds_margin=0,
        zoom=HOUSE_1_ZOOM,
        player_world_size=HOUSE_1_PLAYER_SIZE,
        interactables=[
            Interactable(
                id="house_1_exit",
                name="Exit",
                position=house_1_layout.exit_pos,
                sprite=door_marker,
                interact_radius=120,
                target_scene=OUTDOOR,
                target_spawn=HOUSE_1_RETURN,
                prompt="Press E to leave the House",
            ),
        ],
    )
    house_1.house_layout = house_1_layout

    # right = deeper, left = back toward the exit.
    room_1 = _armoury_room(
        ARMOURY_ROOM_1,
        "armoury_room_1_door_closed.png",
        left_exit=(OUTDOOR, OUTDOOR_RETURN),
        right_exit=(ARMOURY_ROOM_2, SPAWN_LEFT),
        spawn=ARMOURY_ENTER_SPAWN,
    )
    room_1.interactables.append(
        Interactable(
            id=ARMOURY_DOOR_ID,
            name="Door",
            position=ARMOURY_ROOM_1_DOOR,
            sprite=None,
            interact_radius=220,
            prompt="Press E",
        )
    )
    room_2 = _armoury_room(
        ARMOURY_ROOM_2,
        "armoury_room_2.png",
        left_exit=(ARMOURY_ROOM_1, SPAWN_RIGHT),
        right_exit=(ARMOURY_ROOM_3, SPAWN_LEFT),
        spawn=SPAWN_LEFT,
    )
    room_3 = _armoury_room(
        ARMOURY_ROOM_3,
        "armoury_room_3.png",
        left_exit=(ARMOURY_ROOM_2, SPAWN_RIGHT),
        right_exit=(ARMOURY_ROOM_4, SPAWN_LEFT),
        spawn=SPAWN_LEFT,
    )

    # Room 4 (boss room): platformer movement; taller than the corridors.
    # Player center is clamped between y=432 (ceiling) and y=977 (floor).
    room_4 = Scene(
        id=ARMOURY_ROOM_4,
        map_surface=load_image(ARMOURY_DIR / "armoury_room_4_boss_room.png"),
        spawn=SPAWN_LEFT,
        walkable_bounds=WorldRect(0, 432, 2000, 977 - 432),
        bounds_margin=0,
        zoom=ARMOURY_ZOOM,
        player_world_size=ARMOURY_PLAYER_SIZE,
        movement_mode="platformer",
        walk_speed=ARMOURY_WALK_SPEED,
        sprint_speed=ARMOURY_SPRINT_SPEED,
        left_exit=(ARMOURY_ROOM_3, SPAWN_RIGHT),
    )

    scenes = {s.id: s for s in (outdoor, room_1, room_2, room_3, room_4, house_1)}
    return SceneManager(scenes, current_id=OUTDOOR, player=player)
