# StratConClone_Python

A Strategic Conquest clone — a standalone Python/pygame rebuild of the classic 1984 Mac game **Strategic Conquest**, originally by Peter Merrill (PBI Software / Delta Tao Software).

Supports two game modes:
- **Classic 3.01**: Original 8 units, any adjacent unit detects submarines
- **Version 4.0**: Adds Helicopters and Artillery, destroyers-only submarine detection

## About the Game

Strategic Conquest is a turn-based strategy game based on the wargame *Empire*. The world is divided into islands containing cities that produce military units. The objective is to conquer all enemy cities.

### Classic 3.01 Units (8 types)

| Unit | Days | Strength | Range | Moves/Turn | Fuel | Notes |
|------|------|----------|-------|------------|------|-------|
| Tank | 4 | 2 | 1 | 1 | - | Captures cities, land only |
| Fighter | 6 | 1 | 1 | 20 | 20 | Fast reconnaissance aircraft |
| Bomber | 25 | 1 | 1 | 10 | 30 | One-shot bombing, blast radius grows over time |
| Transport | 8 | 3 | 1 | 3 | - | Carries 6 tanks across sea |
| Destroyer | 8 | 3 | 1 | 4 | - | Fast ship, can detect submarines |
| Submarine | 8 | 3 | 1 | 3 | - | Stealthy, hidden from non-destroyers |
| Carrier | 10 | 12 | 1 | 3 | - | Carries fighters, high strength |
| Battleship | 20 | 18 | 1 | 3 | - | Most powerful ship |

### Version 4.0 Additional Units

| Unit | Days | Strength | Range | Moves/Turn | Fuel | Notes |
|------|------|----------|-------|------------|------|-------|
| Helicopter | 8 | 1 | 1 | 10 | 10 | Attack aircraft, strong vs ground/subs, weak vs fighters. No fuel use when overnight on land/carrier/city. Carrier-based. |
| Artillery | 4 | 1 | 3 | 1 | - | Slow but bombards from 3 squares away. No return damage. Cannot fire from transports. |

## Installation

```bash
pip install -r requirements.txt
```

## Running

```bash
python main.py
```

Or use the launcher script:

```bash
./play.sh
```

### Options

```
--difficulty N   AI difficulty level 1-15 (default: 5)
--seed S         Random seed for map generation
--player 1|2     Which player is human (default: 1)
--size SIZE      Map size: small (48x32), medium (96x64), large (124x96)
--mode MODE      Game mode: classic (3.01) or 4.0 (default: classic)
```

### Examples

```bash
# Easy game on small map
python main.py --difficulty 1 --size small

# Hard game on large map with fixed seed
python main.py --difficulty 15 --size large --seed 12345

# Play as player 2
python main.py --player 2
```

## Controls

| Input | Action |
|-------|--------|
| Left-click | Select unit or city |
| Right-click | Move selected unit to position |
| Click-drag | Set move destination |
| TAB | Select next unit with moves |
| N | Skip unit (use remaining moves) |
| S | Put unit to sleep |
| W | Wake all sleeping units |
| E | End turn |
| C | Center viewport on selected unit |
| Arrow keys | Scroll map |
| H / F1 | Toggle help |
| F11 | Toggle fullscreen |
| ESC | Deselect / Quit |

The game starts in fullscreen mode. A compact controls reference is always visible at the bottom of the window.

## Game Rules

### Combat
- All units may attack up to 2 times per turn
- Attack success probability: `1 / (2 + defender_strength - attacker_strength)` (minimum factor of 1)
- On successful attack: defender loses 1 strength
- On failed attack: 50% chance attacker loses 1 strength
- Units with 0 strength are destroyed

### City Capture
- Only Tanks can capture cities
- 50% chance of success
- On success: city changes ownership, attacking tank is absorbed into the city
- On failure: 50% chance the tank loses 1 strength

### Bombing
- Bombers are one-shot units (destroyed after attacking)
- Blast radius starts at 0 (1 cell) and grows over time:
  - Day 70+: radius 1 (3x3 = 9 cells)
  - Day 125+: radius 2 (5x5 = 25 cells)
  - And so on...
- Bombers destroy ALL units in the blast radius (including friendly)
- Enemy cities in the blast radius become neutral

### Fuel
- Aircraft (Fighters, Bombers) consume 1 fuel per move
- Aircraft refuel at friendly cities and carriers
- Aircraft crash when fuel reaches 0

### Submarine Stealth
- Submarines are invisible to enemy units except Destroyers
- A submarine is only detected when adjacent to an enemy Destroyer

### Transport Logistics
- Transports can carry up to 6 tanks
- Move a tank onto a friendly transport to load it
- Transports must be adjacent to land to unload
- Carriers can carry fighters (which refuel while aboard)

### Ship Repairs
- Ships repair 1 strength per day when parked at a friendly city

### Fog of War
- The map starts covered in fog
- Units and cities clear fog in a 1-cell radius around them
- Enemy units are only visible when not covered by fog
- Submarines have additional stealth (see above)

### Winning
- Capture all enemy cities, OR
- Reduce the enemy to 10 or fewer units AND 0 cities (after day 10)

## AI Difficulty Levels

The AI difficulty (1-15) affects:
- Search radius for targets
- Aggression level (likelihood to attack)
- Exploration vs. focused movement
- Production choices (higher levels build more varied forces)
- Transport cargo targets

## Project Structure

```
├── main.py              # Entry point and argument parsing
├── constants.py         # Game constants and unit definitions
├── map_generator.py     # Island and terrain generation
├── unit.py              # Unit class
├── city.py              # City class
├── player.py            # Player class
├── game_collections.py  # UnitList and CityList
├── pathfinding.py       # A* pathfinding
├── combat.py            # Combat resolution
├── ai.py                # Computer AI with difficulty levels
├── game.py              # Main game state
├── ui.py                # Pygame user interface
├── sprites/             # Unit and terrain sprites (32x32 PNG)
├── play.sh              # Launcher script
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

## License

GPL-3.0 (see LICENSE file). The sprite images are from the GPL 3.0 licensed StratConClone project.

## Acknowledgments

- Peter Merrill for creating the original Strategic Conquest (1984)
- Delta Tao Software for continuing development
- The StratConClone project (GPL 3.0) for the sprite assets and reference implementation
