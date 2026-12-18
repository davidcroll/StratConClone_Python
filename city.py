"""City class for Strategic Conquest 3.01."""

from constants import NEUTRAL, get_unit_type, UNIT_TANK


class City:
    """A city that can produce units."""

    _next_id = 0

    def __init__(self, player_id, x, y, island_id):
        self.id = City._next_id
        City._next_id += 1

        self.player_id = player_id  # -1 = neutral/unoccupied
        self.x = x
        self.y = y
        self.island_id = island_id

        # Production
        if player_id != NEUTRAL:
            # Default production is Tank
            self.production_type_id = UNIT_TANK
            unit_type = get_unit_type(UNIT_TANK)
            self.production_days_left = unit_type.days_to_produce
        else:
            self.production_type_id = -1
            self.production_days_left = -1

    def is_occupied(self):
        return self.player_id != NEUTRAL

    def is_neutral(self):
        return self.player_id == NEUTRAL

    def is_at(self, x, y):
        return self.x == x and self.y == y

    def is_nearby(self, x, y, distance=2):
        return abs(x - self.x) <= distance and abs(y - self.y) <= distance

    def is_within(self, x, y, distance):
        return (abs(x - self.x) <= distance and abs(y - self.y) <= distance)

    def set_player(self, player_id):
        """Set the owning player. Returns the old player ID."""
        old_player = self.player_id
        self.player_id = player_id
        if player_id != NEUTRAL and self.production_type_id == -1:
            # Newly occupied city defaults to tank production
            self.production_type_id = UNIT_TANK
            unit_type = get_unit_type(UNIT_TANK)
            self.production_days_left = unit_type.days_to_produce
        elif player_id == NEUTRAL:
            self.production_type_id = -1
            self.production_days_left = -1
        return old_player

    def set_production(self, unit_type_id):
        """Set what unit this city should produce."""
        if unit_type_id == -1:
            self.production_type_id = -1
            self.production_days_left = -1
        else:
            self.production_type_id = unit_type_id
            unit_type = get_unit_type(unit_type_id)
            self.production_days_left = unit_type.days_to_produce

    def get_production_name(self):
        if self.production_type_id == -1:
            return "N/A"
        return get_unit_type(self.production_type_id).name

    def manage_production(self):
        """Process one day of production.

        Returns the unit_type_id if a unit was completed, else None.
        """
        if self.player_id == NEUTRAL:
            return None
        if self.production_type_id == -1:
            return None

        if self.production_days_left > 1:
            self.production_days_left -= 1
            return None
        else:
            # Production complete
            completed_type = self.production_type_id
            # Restart production of the same unit type
            unit_type = get_unit_type(self.production_type_id)
            self.production_days_left = unit_type.days_to_produce
            return completed_type

    def get_sprite_name(self):
        """Get the sprite image name for this city."""
        if self.player_id == NEUTRAL:
            return "city0.png"
        elif self.player_id == 1:
            return "city1.png"
        else:
            return "city2.png"

    def get_status_string(self):
        if self.player_id == NEUTRAL:
            return "Neutral"
        elif self.player_id == 1:
            return "Player 1"
        else:
            return "Player 2"

    def __repr__(self):
        return f"City(P{self.player_id}, ({self.x},{self.y}), prod={self.get_production_name()}({self.production_days_left}d))"
