# Zombie Game

A top-down / platformer zombie survival game built with Python and Pygame. Explore
an outdoor map, fight off a zombie horde, raid the armoury and battle its boss, and
loot procedurally generated houses.

## Features

- **Outdoor world** with a zoomed-in, player-following camera and a coordinate system.
- **Zombie horde** that spawns and chases you across the map (toggle hostility with `H` while testing).
- **The Armoury** – a multi-room building with platformer movement, gravity, normal and
  chargeable super jumps, and a multi-phase boss fight.
- **AK-47 combat** with magazines, reloading, and a reserve ammo pool.
- **Boss reward** – defeat the boss to get a key that unlocks a door back in room 1.
- **Procedural houses** – seeded interiors that are different every playthrough, filled
  with loot (ammo, armour, medkits, weapons), chests, and the occasional ambush. Houses
  are dark, so you can only see a radius around you.
- **Hotbar** with selectable slots and drag-and-drop.

## Requirements

- Python 3.10+
- Pygame (see `requirements.txt`)

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## Controls

| Action | Key |
| --- | --- |
| Move | `WASD` / Arrow keys |
| Sprint | Hold `Shift` |
| Jump / charge super jump (in the armoury) | `W` / `Space` (hold to charge) |
| Interact / enter / pick up loot / open chests | `E` |
| Shoot | Left mouse button |
| Reload | `R` |
| Use medkit | `F` |
| Select hotbar slot | `1`–`9` |
| Toggle zombie hostility (dev) | `H` |
| Quit | `Esc` |

## Project structure

```
main.py            # Game loop, input, rendering, and system wiring
game/              # Core package
  assets.py        # Asset loading + placeholder/icon generation
  camera.py        # Zoomed, player-following camera
  constants.py     # Tunable game constants
  coordinates.py   # World coordinates + polygon collision helpers
  house.py         # Seeded procedural house generation + loot
  hotbar.py        # Hotbar + items
  player.py        # Player movement (top-down + platformer), health, armor
  projectile.py    # Bullets
  scenes.py        # Scene/level definitions and transitions
  world.py         # Scene + SceneManager
  zombies.py       # Zombies + horde
assets/            # Images (map, player, armoury rooms, sprites, etc.)
```
