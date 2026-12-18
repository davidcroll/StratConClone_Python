"""Unit class for Strategic Conquest 3.01."""

from constants import (
    UNIT_TYPES, get_unit_type, TASK_ACTIVE, TASK_SLEEP, TASK_DEAD,
    MAX_CARGO, NEUTRAL, calculate_bomber_blast_radius
)


class Unit:
    """A single military unit in the game."""

    _next_id = 0

    def __init__(self, unit_type_id, player_id, x, y, island_id, day_built):
        self.id = Unit._next_id
        Unit._next_id += 1

        self.type_id = unit_type_id
        self.type = get_unit_type(unit_type_id)
        self.player_id = player_id
        self.x = x
        self.y = y
        self.island_id = island_id
        self.day_built = day_built

        # Combat stats
        self.strength = self.type.strength
        self.moves_left = self.type.moves_per_turn
        self.attacks_left = 2
        self.fuel = self.type.max_fuel  # -1 for non-aircraft

        # Movement
        self.move_to_x = -1
        self.move_to_y = -1

        # Task status
        if self.is_transport() or self.is_tank():
            self.task_status = TASK_ACTIVE
        else:
            self.task_status = TASK_ACTIVE

        # Cargo (for transports and carriers)
        self.cargo = []  # List of unit IDs
        self.is_cargo_of = -1  # Unit ID of transport/carrier, -1 if not cargo

        # Transport-specific
        self.cargo_load_x = -1
        self.cargo_load_y = -1
        self.cargo_dest_x = -1
        self.cargo_dest_y = -1
        self.cargo_load_island_id = island_id

        # Bomber-specific
        if self.is_bomber():
            self.bomb_blast_radius = calculate_bomber_blast_radius(day_built)
        else:
            self.bomb_blast_radius = -1

        # Tank-specific
        self.days_since_fog_cleared = 0

    # --- Type checks ---

    def is_tank(self):
        return self.type_id == 0

    def is_fighter(self):
        return self.type_id == 1

    def is_bomber(self):
        return self.type_id == 2

    def is_transport(self):
        return self.type_id == 3

    def is_destroyer(self):
        return self.type_id == 4

    def is_submarine(self):
        return self.type_id == 5

    def is_carrier(self):
        return self.type_id == 6

    def is_battleship(self):
        return self.type_id == 7

    def is_helicopter(self):
        return self.type_id == 8

    def is_artillery(self):
        return self.type_id == 9

    def is_sea_vessel(self):
        return self.type.is_sea_vessel

    def is_aircraft(self):
        return self.type.is_aircraft

    def can_fly(self):
        return self.type.can_fly()

    def can_capture_city(self):
        return self.type.captures_city

    def is_bombable(self):
        """Whether this unit can be destroyed by a bomber."""
        return self.type.can_be_bombed

    # --- State checks ---

    def is_alive(self):
        return self.task_status != TASK_DEAD

    def is_asleep(self):
        return self.task_status == TASK_SLEEP

    def is_cargo(self):
        return self.is_cargo_of != -1

    def has_cargo(self):
        return len(self.cargo) > 0

    def cargo_count(self):
        return len(self.cargo)

    def cargo_full(self):
        return len(self.cargo) >= MAX_CARGO

    # --- Position ---

    def is_at(self, x, y):
        return self.x == x and self.y == y

    def is_nearby(self, x, y, distance):
        return abs(x - self.x) <= distance and abs(y - self.y) <= distance

    def set_position(self, x, y):
        """Set unit position, also updating cargo positions."""
        self.x = x
        self.y = y

    def distance_to(self, x, y):
        """Chebyshev distance (max of dx, dy) - matches original game."""
        return max(abs(x - self.x), abs(y - self.y))

    # --- Movement ---

    def reset_moves(self):
        self.moves_left = self.type.moves_per_turn
        self.attacks_left = 2

    def use_move(self):
        if self.moves_left > 0:
            self.moves_left -= 1

    def use_attack(self):
        if self.attacks_left > 0:
            self.attacks_left -= 1

    def use_fuel(self):
        """Use fuel for aircraft. Returns True if unit crashed."""
        if not self.can_fly():
            return False
        self.fuel -= 1
        if self.fuel < 0:
            return True  # Crashed (only if fuel goes negative)
        return False

    def refuel(self):
        """Refuel at a friendly city or carrier."""
        if self.can_fly():
            self.fuel = self.type.max_fuel

    # --- Combat ---

    def reduce_strength(self):
        """Reduce strength by 1. Returns True if unit is destroyed."""
        if self.strength > 0:
            self.strength -= 1
        return self.strength <= 0

    def kill(self):
        self.task_status = TASK_DEAD
        self.moves_left = 0
        self.is_cargo_of = -1

    # --- Cargo ---

    def add_cargo(self, unit_id):
        """Add a unit to cargo. Returns True if successful."""
        if unit_id in self.cargo:
            return False
        if len(self.cargo) >= MAX_CARGO:
            return False
        self.cargo.append(unit_id)
        return True

    def remove_cargo(self, unit_id):
        """Remove a unit from cargo."""
        if unit_id in self.cargo:
            self.cargo.remove(unit_id)

    def clear_cargo(self):
        self.cargo = []

    # --- Sleep/Wake ---

    def sleep(self):
        self.task_status = TASK_SLEEP
        self.moves_left = 0

    def wake(self):
        self.task_status = TASK_ACTIVE
        self.move_to_x = -1
        self.move_to_y = -1
        self.moves_left = self.type.moves_per_turn
        self.days_since_fog_cleared = 0

    # --- Display ---

    def get_sprite_name(self):
        """Get the sprite image name for this unit."""
        base = self.type.sprite_name
        player_suffix = "1" if self.player_id == 1 else "2"
        return f"{base}{player_suffix}.png"

    def get_display_info(self):
        """Get a string describing this unit for the UI."""
        s = f"{self.type.name} (P{self.player_id}) "
        s += f"str={self.strength} "
        if self.can_fly():
            s += f"fuel={self.fuel} "
        s += f"moves={self.moves_left} "
        s += f"at ({self.x},{self.y})"
        if self.is_asleep():
            s += " [z]"
        if self.has_cargo():
            s += f" cargo={self.cargo_count()}"
        return s

    def __repr__(self):
        return f"Unit({self.type.name}, P{self.player_id}, ({self.x},{self.y}), str={self.strength})"
