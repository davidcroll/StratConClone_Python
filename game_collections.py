"""Collection classes for units and cities."""

from constants import NEUTRAL


class UnitList:
    """Manages all units in the game."""

    def __init__(self):
        self.units = {}  # unit_id -> Unit

    def add(self, unit):
        self.units[unit.id] = unit

    def remove(self, unit_id):
        if unit_id in self.units:
            del self.units[unit_id]

    def get(self, unit_id):
        return self.units.get(unit_id)

    def get_all(self):
        return list(self.units.values())

    def get_alive(self):
        return [u for u in self.units.values() if u.is_alive()]

    def get_player_units(self, player_id):
        return [u for u in self.units.values() if u.player_id == player_id and u.is_alive()]

    def get_units_at(self, x, y):
        """Get all alive units at a position (including cargo)."""
        return [u for u in self.units.values()
                if u.is_alive() and u.x == x and u.y == y]

    def get_visible_units_at(self, x, y):
        """Get units at position that are not hidden as cargo."""
        return [u for u in self.units.values()
                if u.is_alive() and u.x == x and u.y == y and not u.is_cargo()]

    def get_enemy_units_at(self, player_id, x, y):
        """Get enemy units at a position."""
        return [u for u in self.units.values()
                if u.is_alive() and u.player_id != player_id and u.x == x and u.y == y
                and not u.is_cargo()]

    def get_player_units_at(self, player_id, x, y):
        """Get player's units at a position."""
        return [u for u in self.units.values()
                if u.is_alive() and u.player_id == player_id and u.x == x and u.y == y]

    def get_units_with_moves(self, player_id):
        """Get player units that still have moves left and are awake."""
        return [u for u in self.units.values()
                if u.is_alive() and u.player_id == player_id
                and u.moves_left > 0 and not u.is_asleep() and not u.is_cargo()]

    def count_player_units(self, player_id):
        return len(self.get_player_units(player_id))

    def count_player_units_by_type(self, player_id, unit_type_id):
        return len([u for u in self.units.values()
                    if u.is_alive() and u.player_id == player_id and u.type_id == unit_type_id])

    def get_first_enemy_unit_at(self, player_id, x, y):
        """Get the first enemy unit at a position."""
        for u in self.units.values():
            if u.is_alive() and u.player_id != player_id and u.x == x and u.y == y and not u.is_cargo():
                return u
        return None

    def get_first_enemy_transport_at(self, player_id, x, y):
        """Get the first enemy transport at a position (priority target)."""
        for u in self.units.values():
            if u.is_alive() and u.player_id != player_id and u.x == x and u.y == y \
               and u.is_transport() and not u.is_cargo():
                return u
        return None

    def get_first_player_transport_at(self, player_id, x, y):
        """Get the first friendly transport at a position."""
        for u in self.units.values():
            if u.is_alive() and u.player_id == player_id and u.x == x and u.y == y \
               and u.is_transport():
                return u
        return None

    def get_first_player_carrier_at(self, player_id, x, y):
        """Get the first friendly carrier at a position."""
        for u in self.units.values():
            if u.is_alive() and u.player_id == player_id and u.x == x and u.y == y \
               and u.is_carrier():
                return u
        return None

    def is_enemy_unit_at(self, player_id, x, y):
        return len(self.get_enemy_units_at(player_id, x, y)) > 0

    def is_player_sea_vessel_at(self, player_id, x, y):
        for u in self.units.values():
            if u.is_alive() and u.player_id == player_id and u.x == x and u.y == y \
               and u.is_sea_vessel():
                return True
        return False

    def is_player_transport_at(self, player_id, x, y):
        return self.get_first_player_transport_at(player_id, x, y) is not None

    def is_player_transport_full_at(self, player_id, x, y):
        t = self.get_first_player_transport_at(player_id, x, y)
        return t is not None and t.cargo_full()

    def is_player_carrier_at(self, player_id, x, y):
        return self.get_first_player_carrier_at(player_id, x, y) is not None

    def get_transport_waiting_for_cargo(self, player_id, island_id):
        """Find a transport waiting for cargo on a specific island."""
        for u in self.units.values():
            if u.is_alive() and u.player_id == player_id and u.is_transport() \
               and u.task_status == 1 and u.island_id == island_id:
                return u
        return None

    def kill_units_at(self, x, y, game):
        """Kill all units at a position (used by bombers)."""
        for u in self.get_units_at(x, y):
            if u.is_alive():
                game.kill_unit(u)


class CityList:
    """Manages all cities in the game."""

    def __init__(self):
        self.cities = {}  # city_id -> City

    def add(self, city):
        self.cities[city.id] = city

    def get(self, city_id):
        return self.cities.get(city_id)

    def get_all(self):
        return list(self.cities.values())

    def get_city_at(self, x, y):
        for c in self.cities.values():
            if c.x == x and c.y == y:
                return c
        return None

    def is_city_at(self, x, y):
        return self.get_city_at(x, y) is not None

    def get_player_cities(self, player_id):
        return [c for c in self.cities.values() if c.player_id == player_id]

    def get_neutral_cities(self):
        return [c for c in self.cities.values() if c.player_id == NEUTRAL]

    def get_enemy_cities(self, player_id):
        return [c for c in self.cities.values()
                if c.player_id != player_id and c.player_id != NEUTRAL]

    def get_cities_on_island(self, island_id):
        return [c for c in self.cities.values() if c.island_id == island_id]

    def count_player_cities(self, player_id):
        return len(self.get_player_cities(player_id))

    def count_neutral_cities_on_island(self, island_id):
        return len([c for c in self.cities.values()
                    if c.island_id == island_id and c.player_id == NEUTRAL])

    def island_has_port_city(self, island_id, game_map):
        """Check if an island has a port city (city adjacent to sea)."""
        for c in self.get_cities_on_island(island_id):
            if self._is_port_city(c, game_map):
                return True
        return False

    def _is_port_city(self, city, game_map):
        """Check if a city is adjacent to sea."""
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                if game_map.is_sea(city.x + dx, city.y + dy):
                    return True
        return False

    def is_port_city(self, city, game_map):
        return self._is_port_city(city, game_map)

    def get_count_city_nearby(self, x, y, distance=2):
        """Count cities within distance of a position."""
        count = 0
        for c in self.cities.values():
            if c.is_nearby(x, y, distance):
                count += 1
        return count

    def manage_production(self, game):
        """Process production for all cities. Returns list of (city, unit_type_id) completed."""
        completed = []
        for city in self.cities.values():
            unit_type_id = city.manage_production()
            if unit_type_id is not None:
                completed.append((city, unit_type_id))
        return completed
