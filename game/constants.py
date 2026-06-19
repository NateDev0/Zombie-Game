"""Shared game configuration."""

SCREEN_WIDTH = 960
SCREEN_HEIGHT = 640
FPS = 60

# World size in pixels (full map image dimensions).
MAP_WIDTH = 2000
MAP_HEIGHT = 2000

# Camera zoom: higher = more zoomed in (see less of the map).
CAMERA_ZOOM = 3.0

PLAYER_SPEED = 220
# Player size in WORLD pixels (the sprite is scaled to this, then zoomed).
PLAYER_SIZE = (64, 64)

# Side-scroller physics (used by scenes with movement_mode="platformer").
GRAVITY = 2000.0  # world pixels / second^2
JUMP_SPEED = 820.0  # upward speed for a normal (uncharged) jump

# Charge jump: hold the jump key to charge a higher "super jump".
JUMP_CHARGE_TIME = 1.2  # seconds to fully charge
# The charge bar only appears once held longer than this (so taps don't show it).
JUMP_CHARGE_SHOW_TIME = 0.5
MAX_JUMP_MULTIPLIER = 2.0  # full charge jumps this many times the normal height
# >1 makes the payoff grow faster near the top of the charge bar.
JUMP_CHARGE_EXPONENT = 2.0

# How close the player must be to interact (world pixels).
INTERACT_RANGE = 64

# --- Combat ----------------------------------------------------------------
PLAYER_MAX_HEALTH = 100

# AK47
AK47_DAMAGE = 11
AK47_FIRE_RATE = 11.0  # bullets per second (automatic)
AK47_MAG_SIZE = 30  # bullets per magazine before reloading
AK47_RELOAD_TIME = 1.8  # seconds to reload
BULLET_SPEED = 2400.0  # world px / second
BULLET_LIFETIME = 1.1  # seconds before a bullet disappears
BULLET_RADIUS = 7

# Boss
BOSS_MAX_HEALTH = 1150
BOSS_MOVE_SPEED = 300.0  # world px / second (slower than the player)
BOSS_ATTACK_DAMAGE = 20
BOSS_ATTACK_RANGE = 360.0  # how close the player must be for the boss to swing
BOSS_ENGAGE_RANGE = 1300.0  # within this distance the boss starts an attack
BOSS_ATTACK_COOLDOWN = 1.1  # seconds between attacks
BOSS_ATTACK_WINDUP = 0.32  # seconds before the swing connects
BOSS_TOUCH_DAMAGE = 10  # damage if the boss walks into the player
BOSS_TOUCH_COOLDOWN = 0.7

# Boss special attacks
# Slam: the boss leaps and lands, sending shockwaves you must jump over.
BOSS_SLAM_JUMP_SPEED = 1150.0
BOSS_SLAM_WINDUP = 0.4
BOSS_SLAM_DAMAGE = 24
SHOCKWAVE_SPEED = 720.0  # world px / second along the floor
SHOCKWAVE_LIFETIME = 2.6
SHOCKWAVE_WIDTH = 45  # horizontal hit band
SHOCKWAVE_CLEAR_HEIGHT = 120  # must be at least this high above the floor to avoid it

# Acid spit: lands on the floor and lingers, hurting you while you stand in it.
BOSS_ACID_WINDUP = 0.45
BOSS_ACID_THROW_SPEED = 760.0  # initial upward speed of the lobbed acid
BOSS_ACID_DAMAGE = 7  # per tick while standing in a puddle
ACID_TICK_INTERVAL = 0.5
ACID_PUDDLE_DURATION = 10.0
ACID_PUDDLE_WIDTH = 280
ACID_FOOT_BAND = 130  # how far above the floor still counts as "standing in" acid

# Overworld zombies (roam the outdoor map and chase the player).
ZOMBIE_MAX = 7  # most zombies alive at once (kept low for pacing)
ZOMBIE_SPAWN_INTERVAL = 3.5  # seconds between spawns while under the cap
ZOMBIE_SPAWN_MIN_DIST = 280.0  # spawn just off-screen around the player
ZOMBIE_SPAWN_MAX_DIST = 420.0
ZOMBIE_HEALTH = 30
ZOMBIE_SPEED = 115.0  # world px / second (slower than the player)
ZOMBIE_DAMAGE = 8
ZOMBIE_ATTACK_COOLDOWN = 0.8
ZOMBIE_SIZE = 66  # world pixels (roughly player-sized)
ZOMBIE_CONTACT_RANGE = 58.0  # how close counts as touching the player

# Colors
COLOR_HP_BACK = (40, 40, 48)
COLOR_HP_PLAYER = (80, 200, 90)
COLOR_HP_BOSS = (200, 70, 70)

# Colors
COLOR_BLACK = (0, 0, 0)
COLOR_WHITE = (255, 255, 255)
COLOR_UI_BG = (20, 20, 30, 180)
COLOR_HIGHLIGHT = (255, 220, 80)
