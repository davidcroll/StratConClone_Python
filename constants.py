"""Game constants and unit definitions for Strategic Conquest 3.01."""

# Map dimensions (medium world from original 3.01)
MAP_WIDTH = 96
MAP_HEIGHT = 64

# Terrain types
SEA = 0
LAND = 1

# Player IDs
NEUTRAL = -1
PLAYER_1 = 1
PLAYER_2 = 2

# Unit type IDs
UNIT_TANK = 0
UNIT_FIGHTER = 1
UNIT_BOMBER = 2
UNIT_TRANSPORT = 3
UNIT_DESTROYER = 4
UNIT_SUBMARINE = 5
UNIT_CARRIER = 6
UNIT_BATTLESHIP = 7
UNIT_HELICOPTER = 8
UNIT_ARTILLERY = 9

NUM_UNIT_TYPES_CLASSIC = 8
NUM_UNIT_TYPES_4_0 = 10
NUM_UNIT_TYPES = NUM_UNIT_TYPES_CLASSIC  # Default to classic

# Task status codes
TASK_ACTIVE = 0
TASK_MOVING_TO_TRANSPORT = 1
TASK_CARGO_LOADED_MOVING = 2
TASK_UNLOADING = 3
TASK_RETURNING = 4
TASK_SLEEP = 99
TASK_DEAD = 999

# Transport task statuses
TRANSPORT_SEEK_LOAD = 0
TRANSPORT_ACCEPT_CARGO = 1
TRANSPORT_CARGO_LOADED = 2
TRANSPORT_UNLOAD = 3
TRANSPORT_RETURN = 4

# Game states
STATE_SETUP = 0
STATE_PLAYING = 1
STATE_GAME_OVER = 2

# Cell size in pixels
CELL_SIZE = 32

# Viewport size in cells
VIEWPORT_WIDTH = 30
VIEWPORT_HEIGHT = 20

# Fog of war radius (cells around a unit/city that are visible)
FOG_RADIUS = 1

# Combat
MAX_ATTACKS_PER_TURN = 2

# Transport/carrier cargo capacity
MAX_CARGO = 6

# Bomber blast radius progression (day thresholds)
BOMBER_RADIUS_DAY_THRESHOLDS = [70, 125, 180, 235, 290, 345, 400]

# Game over conditions
GAME_OVER_MIN_DAY = 10
GAME_OVER_MIN_UNITS = 10
GAME_OVER_MIN_CITIES = 0

# AI difficulty settings (1-15)
# Higher difficulty = fewer neutral cities on home island, faster AI production
AI_MIN_DIFFICULTY = 1
AI_MAX_DIFFICULTY = 15
AI_DEFAULT_DIFFICULTY = 5


class UnitType:
    """Definition of a unit type with all its stats."""

    def __init__(self, type_id, name, days_to_produce, strength, attack_range,
                 captures_city, moves_on_land, moves_on_water,
                 moves_per_turn, max_fuel, is_sea_vessel, is_aircraft,
                 can_be_bombed, sprite_name):
        self.type_id = type_id
        self.name = name
        self.days_to_produce = days_to_produce
        self.strength = strength
        self.attack_range = attack_range
        self.captures_city = captures_city
        self.moves_on_land = moves_on_land
        self.moves_on_water = moves_on_water
        self.moves_per_turn = moves_per_turn
        self.max_fuel = max_fuel  # -1 = N/A (not an aircraft)
        self.is_sea_vessel = is_sea_vessel
        self.is_aircraft = is_aircraft
        self.can_be_bombed = can_be_bombed
        self.sprite_name = sprite_name

    def can_fly(self):
        return self.max_fuel != -1


# Original Strategic Conquest 3.01 unit stats
# (no Artillery, no Helicopters - those were added in 4.0)
# Format: (id, name, days, strength, range, captures, land, water, moves, fuel, sea_vessel, aircraft, bombable, sprite)
UNIT_TYPES_CLASSIC = [
    UnitType(UNIT_TANK, "Tank", 4, 2, 1, True, True, False, 1, -1,
             False, False, True, "tank"),
    UnitType(UNIT_FIGHTER, "Fighter", 6, 1, 1, False, True, True, 20, 20,
             False, True, False, "fighter"),
    UnitType(UNIT_BOMBER, "Bomber", 25, 1, 1, False, True, True, 10, 30,
             False, True, False, "bomber"),
    UnitType(UNIT_TRANSPORT, "Transport", 8, 3, 1, False, False, True, 3, -1,
             True, False, True, "transport"),
    UnitType(UNIT_DESTROYER, "Destroyer", 8, 3, 1, False, False, True, 4, -1,
             True, False, True, "destroyer"),
    UnitType(UNIT_SUBMARINE, "Submarine", 8, 3, 1, False, False, True, 3, -1,
             True, False, True, "submarine"),
    UnitType(UNIT_CARRIER, "Carrier", 10, 12, 1, False, False, True, 3, -1,
             True, False, True, "carrier"),
    UnitType(UNIT_BATTLESHIP, "Battleship", 20, 18, 1, False, False, True, 3, -1,
             True, False, True, "battleship"),
]

# Strategic Conquest 4.0 adds Helicopter and Artillery
UNIT_TYPES_4_0 = UNIT_TYPES_CLASSIC + [
    UnitType(UNIT_HELICOPTER, "Helicopter", 8, 1, 1, False, True, True, 10, 10,
             False, True, False, "helicopter"),
    UnitType(UNIT_ARTILLERY, "Artillery", 4, 1, 3, False, True, False, 1, -1,
             False, False, True, "artillery"),
]

# Default to classic for backward compatibility
UNIT_TYPES = UNIT_TYPES_CLASSIC


def set_game_mode(mode):
    """Set the active unit type list based on game mode."""
    global UNIT_TYPES, NUM_UNIT_TYPES
    if mode == "4.0":
        UNIT_TYPES = UNIT_TYPES_4_0
        NUM_UNIT_TYPES = NUM_UNIT_TYPES_4_0
    else:
        UNIT_TYPES = UNIT_TYPES_CLASSIC
        NUM_UNIT_TYPES = NUM_UNIT_TYPES_CLASSIC


def get_unit_type(type_id):
    """Get unit type definition by ID."""
    return UNIT_TYPES[type_id]


def calculate_bomber_blast_radius(day_number):
    """Calculate bomber blast radius based on current day.

    In the original game, bomber blast radius increases over time:
    - Days 1-69: radius 0 (1 cell)
    - Days 70-124: radius 1 (3x3 = 9 cells)
    - Days 125-179: radius 2 (5x5 = 25 cells)
    - And so on...
    """
    radius = 0
    for threshold in BOMBER_RADIUS_DAY_THRESHOLDS:
        if day_number > threshold:
            radius += 1
        else:
            break
    return radius
