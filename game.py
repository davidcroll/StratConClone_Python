"""Main game state for Strategic Conquest 3.01."""

import random
from constants import (
    MAP_WIDTH, MAP_HEIGHT, SEA, LAND, NEUTRAL, PLAYER_1, PLAYER_2,
    UNIT_TYPES, get_unit_type, NUM_UNIT_TYPES,
    TASK_SLEEP, TASK_ACTIVE, TASK_DEAD, MAX_CARGO,
    GAME_OVER_MIN_DAY, GAME_OVER_MIN_UNITS, GAME_OVER_MIN_CITIES,
    FOG_RADIUS, STATE_PLAYING, STATE_GAME_OVER, STATE_SETUP,
    UNIT_TANK, UNIT_FIGHTER, UNIT_TRANSPORT, UNIT_CARRIER
)
from map_generator import MapGenerator
from unit import Unit
from city import City
from player import Player
from game_collections import UnitList, CityList
from pathfinding import Pathfinding
from combat import CombatSystem
from ai import AI


class Game:
    """Main game state and logic."""

    def __init__(self, seed=None, ai_difficulty=5, human_player=1, game_mode="classic"):
        self.seed = seed
        self.rng = random.Random(seed)
        self.day_number = 1
        self.state = STATE_SETUP
        self.winner = None
        self.game_mode = game_mode  # "classic" (3.01) or "4.0"
        self.message_log = []
        self.current_player_id = PLAYER_1
        self.human_player_id = human_player

        # Initialize map
        self.map_gen = MapGenerator(MAP_WIDTH, MAP_HEIGHT, seed)
        self.terrain, self.island_ids, self.islands = self.map_gen.generate()

        # Create a map wrapper for pathfinding
        self.map = self.map_gen

        # Game objects
        self.unit_list = UnitList()
        self.city_list = CityList()
        self.players = {
            PLAYER_1: Player(PLAYER_1, is_ai=(human_player != 1), difficulty=ai_difficulty),
            PLAYER_2: Player(PLAYER_2, is_ai=(human_player != 2), difficulty=ai_difficulty),
        }

        # Initialize fog of war
        for player in self.players.values():
            player.init_fog(MAP_WIDTH, MAP_HEIGHT)

        # Combat system
        self.combat = CombatSystem(self.rng)

        # AI controllers
        self.ai_controllers = {}
        for pid, player in self.players.items():
            if player.is_ai:
                self.ai_controllers[pid] = AI(pid, player.difficulty, self, self.rng)

        # Pathfinding cache
        self._pathfinding_cache = {}

        # Place cities on islands
        self._place_cities()

        # Select starting positions for players
        self._select_starting_positions()

        # Initial fog clearing
        self._initial_fog_clear()

        self.state = STATE_PLAYING
        self.log("Game started! Good luck, General.")

    def log(self, message):
        """Add a message to the game log."""
        self.message_log.append(f"Day {self.day_number}: {message}")
        if len(self.message_log) > 100:
            self.message_log.pop(0)

    def _place_cities(self):
        """Place cities on islands."""
        for island_id, cells in enumerate(self.islands):
            if len(cells) < 3:
                continue

            # Number of cities based on island size
            max_cities = min(6, max(1, len(cells) // 8))
            num_cities = self.rng.randint(1, max_cities)

            # Adjust for AI difficulty - higher difficulty = fewer neutral cities
            # This affects the home islands
            city_positions = []
            attempts = 0
            while len(city_positions) < num_cities and attempts < 100:
                attempts += 1
                pos = self.rng.choice(cells)
                x, y = pos
                # Cities shouldn't be adjacent to each other
                too_close = False
                for (cx, cy) in city_positions:
                    if abs(cx - x) <= 2 and abs(cy - y) <= 2:
                        too_close = True
                        break
                if not too_close:
                    city_positions.append(pos)

            for (x, y) in city_positions:
                city = City(NEUTRAL, x, y, island_id)
                self.city_list.add(city)

    def _select_starting_positions(self):
        """Select starting cities for each player."""
        # Find islands with port cities for starting positions
        suitable_islands = []
        for island_id, cells in enumerate(self.islands):
            if len(cells) < 5:
                continue
            cities = self.city_list.get_cities_on_island(island_id)
            if len(cities) >= 1:
                # Check if island has a port city
                has_port = self.city_list.island_has_port_city(island_id, self.map)
                suitable_islands.append((island_id, has_port, len(cells)))

        # Sort by size (larger islands preferred for starting positions)
        suitable_islands.sort(key=lambda x: x[2], reverse=True)

        # Player 1 gets one of the larger islands (top-left preference)
        # Player 2 gets another (bottom-right preference)
        assigned_islands = set()

        for player_id in [PLAYER_1, PLAYER_2]:
            best_island = None
            for island_id, has_port, size in suitable_islands:
                if island_id in assigned_islands:
                    continue
                # Prefer islands with port cities
                if has_port or best_island is None:
                    best_island = island_id
                    if has_port:
                        break

            if best_island is not None:
                assigned_islands.add(best_island)
                cities = self.city_list.get_cities_on_island(best_island)
                if cities:
                    # Pick a random city on this island as the starting city
                    start_city = self.rng.choice(cities)
                    start_city.set_player(player_id)
                    self.log(f"Player {player_id} starts at ({start_city.x},{start_city.y})")

    def _initial_fog_clear(self):
        """Clear initial fog around starting cities."""
        for player_id in [PLAYER_1, PLAYER_2]:
            player = self.players[player_id]
            for city in self.city_list.get_player_cities(player_id):
                player.clear_fog_around(city.x, city.y, FOG_RADIUS + 1, MAP_WIDTH, MAP_HEIGHT)

    def get_pathfinding(self, player_id):
        """Get or create pathfinding instance for a player."""
        if player_id not in self._pathfinding_cache:
            self._pathfinding_cache[player_id] = Pathfinding(
                self.map, self.unit_list, player_id)
        return self._pathfinding_cache[player_id]

    # --- Unit management ---

    def add_unit(self, unit_type_id, player_id, x, y, island_id):
        """Add a new unit to the game."""
        unit = Unit(unit_type_id, player_id, x, y, island_id, self.day_number)
        self.unit_list.add(unit)
        self.players[player_id].increase_unit_count(unit_type_id)
        # Clear fog around new unit
        self.players[player_id].clear_fog_around(x, y, FOG_RADIUS, MAP_WIDTH, MAP_HEIGHT)
        return unit

    def kill_unit(self, unit):
        """Kill a unit and handle cleanup."""
        if not unit.is_alive():
            return

        # If unit has cargo, kill the cargo too
        if unit.has_cargo():
            for cargo_id in list(unit.cargo):
                cargo_unit = self.unit_list.get(cargo_id)
                if cargo_unit:
                    self.kill_unit(cargo_unit)
            unit.clear_cargo()

        # If unit is cargo, remove from parent
        if unit.is_cargo():
            parent = self.unit_list.get(unit.is_cargo_of)
            if parent:
                parent.remove_cargo(unit.id)

        self.players[unit.player_id].decrease_unit_count(unit.type_id)
        unit.kill()

    def move_unit(self, unit, dest_x, dest_y):
        """Move a unit toward a destination. Returns True if moved."""
        if unit.moves_left <= 0 or not unit.is_alive():
            return False

        if unit.is_asleep():
            unit.moves_left = 0
            return False

        # Aircraft use simple direct movement
        if unit.is_aircraft():
            return self._move_aircraft(unit, dest_x, dest_y)

        # Land/sea units use pathfinding
        return self._move_ground_sea(unit, dest_x, dest_y)

    def _move_aircraft(self, unit, dest_x, dest_y):
        """Move aircraft one step toward destination."""
        # Calculate next step (simple direct movement)
        if dest_x < unit.x:
            next_x = unit.x - 1
        elif dest_x > unit.x:
            next_x = unit.x + 1
        else:
            next_x = unit.x

        if dest_y < unit.y:
            next_y = unit.y - 1
        elif dest_y > unit.y:
            next_y = unit.y + 1
        else:
            next_y = unit.y

        if next_x == unit.x and next_y == unit.y:
            unit.moves_left = 0
            return False

        return self._execute_move(unit, next_x, next_y)

    def _move_ground_sea(self, unit, dest_x, dest_y):
        """Move ground/sea unit using pathfinding."""
        pf = self.get_pathfinding(unit.player_id)
        next_x, next_y = pf.get_next_step(
            unit.x, unit.y, dest_x, dest_y,
            unit.type.moves_on_land, unit.type.moves_on_water
        )

        if next_x == unit.x and next_y == unit.y:
            # No path found - try simple direct move as fallback
            if dest_x < unit.x:
                next_x = unit.x - 1
            elif dest_x > unit.x:
                next_x = unit.x + 1
            else:
                next_x = unit.x

            if dest_y < unit.y:
                next_y = unit.y - 1
            elif dest_y > unit.y:
                next_y = unit.y + 1
            else:
                next_y = unit.y

            if next_x == unit.x and next_y == unit.y:
                unit.moves_left = 0
                return False

        return self._execute_move(unit, next_x, next_y)

    def _execute_move(self, unit, next_x, next_y):
        """Execute a move to an adjacent cell, handling combat/capture/cargo."""
        if next_x < 0 or next_x >= MAP_WIDTH or next_y < 0 or next_y >= MAP_HEIGHT:
            unit.moves_left = 0
            return False

        # Pre-move validation
        if not self._validate_move(unit, next_x, next_y):
            unit.move_to_x = -1
            unit.move_to_y = -1
            unit.use_move()
            return False

        # Check for bomber attack
        if unit.is_bomber():
            city = self.city_list.get_city_at(next_x, next_y)
            enemy_units = self.unit_list.get_enemy_units_at(unit.player_id, next_x, next_y)
            bombable_units = [u for u in enemy_units if u.is_bombable()]

            if (city and city.player_id != unit.player_id and city.player_id != NEUTRAL) or bombable_units:
                self.combat.drop_bomb(unit, next_x, next_y, self)
                return False  # Bomber is destroyed

        # Check for enemy units - attack
        enemy_units = self.unit_list.get_enemy_units_at(unit.player_id, next_x, next_y)
        if enemy_units:
            # Prioritize transports as targets
            transport = self.unit_list.get_first_enemy_transport_at(unit.player_id, next_x, next_y)
            target = transport if transport else enemy_units[0]
            self.combat.attack_unit(unit, target, self)
            return unit.is_alive() and unit.moves_left > 0

        # Check for enemy/neutral city - tank capture attempt
        city = self.city_list.get_city_at(next_x, next_y)
        if city and city.player_id != unit.player_id and unit.can_capture_city():
            self.combat.attack_city(unit, city, self)
            return unit.is_alive() and unit.moves_left > 0

        # Check for friendly transport - load cargo (tanks)
        if unit.is_tank():
            transport = self.unit_list.get_first_player_transport_at(unit.player_id, next_x, next_y)
            if transport and not transport.cargo_full():
                self._load_cargo(unit, transport)
                return False

        # Check for friendly carrier - load cargo (fighters)
        if unit.is_fighter():
            carrier = self.unit_list.get_first_player_carrier_at(unit.player_id, next_x, next_y)
            if carrier and not carrier.cargo_full():
                self._load_cargo(unit, carrier)
                return False

        # Normal move
        old_x, old_y = unit.x, unit.y

        # If unit was cargo, remove from parent
        if unit.is_cargo():
            parent = self.unit_list.get(unit.is_cargo_of)
            if parent:
                parent.remove_cargo(unit.id)
            unit.is_cargo_of = -1

        unit.set_position(next_x, next_y)

        # Update island ID
        if self.map.is_land(next_x, next_y):
            unit.island_id = self.map.get_island_id_at(next_x, next_y)
        else:
            unit.island_id = self.map.get_island_id_next_to(next_x, next_y)

        # Clear fog
        self.players[unit.player_id].clear_fog_around(next_x, next_y, FOG_RADIUS, MAP_WIDTH, MAP_HEIGHT)
        unit.days_since_fog_cleared = 0

        # Use move and fuel
        unit.use_move()
        if unit.can_fly():
            if unit.use_fuel():
                self.log(f"{unit.type.name} ran out of fuel and crashed!")
                self.kill_unit(unit)
                return False

            # Auto-refuel at friendly city
            city = self.city_list.get_city_at(next_x, next_y)
            if city and city.player_id == unit.player_id:
                unit.refuel()

        # Move cargo along
        if unit.has_cargo():
            for cargo_id in unit.cargo:
                cargo_unit = self.unit_list.get(cargo_id)
                if cargo_unit:
                    cargo_unit.set_position(next_x, next_y)
            # Wake cargo if transport is now adjacent to land
            self.wake_cargo_if_adjacent_to_land(unit)

        return unit.is_alive() and unit.moves_left > 0

    def _validate_move(self, unit, x, y):
        """Validate if a unit can move to a cell."""
        # Check moves left
        if unit.moves_left <= 0:
            return False

        # Check fuel for aircraft
        if unit.can_fly() and unit.fuel <= 0:
            return False

        # Check attacks left for combat moves
        city = self.city_list.get_city_at(x, y)
        enemy_units = self.unit_list.get_enemy_units_at(unit.player_id, x, y)

        if unit.attacks_left <= 0 and ((city and city.player_id != unit.player_id) or enemy_units):
            return False

        is_land = self.map.is_land(x, y)
        is_sea = self.map.is_sea(x, y)
        is_city = city is not None

        # Land-only units (tanks)
        if unit.type.moves_on_land and not unit.type.moves_on_water:
            if is_sea and not is_city:
                # Exception: can board friendly transport
                transport = self.unit_list.get_first_player_transport_at(unit.player_id, x, y)
                if not transport or transport.cargo_full():
                    return False

        # Sea-only units (ships)
        if unit.type.moves_on_water and not unit.type.moves_on_land:
            if is_land and not is_city:
                return False
            # Can't stack sea vessels
            if is_sea and self.unit_list.is_player_sea_vessel_at(unit.player_id, x, y):
                return False
            # Can't move into empty enemy city
            if is_city and city.player_id != unit.player_id and not enemy_units:
                return False

        return True

    def _load_cargo(self, unit, carrier):
        """Load a unit onto a transport or carrier."""
        if carrier.cargo_full():
            return False

        carrier.add_cargo(unit.id)
        unit.is_cargo_of = carrier.id
        unit.set_position(carrier.x, carrier.y)
        unit.move_to_x = -1
        unit.move_to_y = -1

        if unit.is_fighter():
            unit.refuel()
        else:
            unit.moves_left = 0
            unit.sleep()
            unit.island_id = -1

        self.log(f"{unit.type.name} loaded onto {carrier.type.name}")
        return True

    def disembark_cargo(self, carrier, target_x, target_y):
        """Disembark a land unit (tank) from a transport to an adjacent land cell.

        Fighters on carriers don't disembark — they just take off by moving.
        Returns the disembarked unit, or None if not possible.
        """
        if not carrier.has_cargo():
            return None

        # Check target is adjacent
        if max(abs(target_x - carrier.x), abs(target_y - carrier.y)) != 1:
            return None

        # Only land units (tanks) disembark; fighters just fly away
        for cargo_id in list(carrier.cargo):
            unit = self.unit_list.get(cargo_id)
            if not unit or not unit.is_alive():
                continue

            # Only land-only units (tanks) disembark
            if not unit.type.moves_on_land or unit.type.moves_on_water:
                continue

            # Tanks can only disembark onto land
            if not self.map.is_land(target_x, target_y):
                continue

            # Temporarily restore moves for validation (cargo units have 0)
            saved_moves = unit.moves_left
            unit.moves_left = 1
            valid = self._validate_move(unit, target_x, target_y)
            unit.moves_left = saved_moves
            if not valid:
                continue

            # Remove from cargo
            carrier.remove_cargo(unit.id)
            unit.is_cargo_of = -1
            unit.set_position(target_x, target_y)
            unit.wake()
            unit.moves_left = 0  # Disembarking uses all remaining moves
            unit.move_to_x = -1
            unit.move_to_y = -1
            unit.island_id = self.map.get_island_id_at(target_x, target_y)

            self.players[unit.player_id].clear_fog_around(target_x, target_y, FOG_RADIUS, MAP_WIDTH, MAP_HEIGHT)
            self.log(f"{unit.type.name} disembarked from {carrier.type.name} at ({target_x},{target_y})")
            return unit

        return None

    def wake_cargo_if_adjacent_to_land(self, transport):
        """Wake sleeping cargo units when a transport is adjacent to land."""
        if not transport.has_cargo():
            return

        # Check if any adjacent cell is land
        adjacent_to_land = False
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                nx, ny = transport.x + dx, transport.y + dy
                if 0 <= nx < self.map.width and 0 <= ny < self.map.height:
                    if self.map.is_land(nx, ny):
                        adjacent_to_land = True
                        break
            if adjacent_to_land:
                break

        if adjacent_to_land:
            for cargo_id in list(transport.cargo):
                unit = self.unit_list.get(cargo_id)
                if unit and unit.is_alive() and unit.is_asleep():
                    unit.wake()
                    self.log(f"{unit.type.name} woke up — transport adjacent to land")

    # --- City events ---

    def on_city_captured(self, city, new_owner, old_owner):
        """Handle city capture event."""
        self.log(f"Player {new_owner} captured city at ({city.x},{city.y})")
        self.players[new_owner].clear_fog_around(city.x, city.y, FOG_RADIUS + 1, MAP_WIDTH, MAP_HEIGHT)

    def on_city_bombed(self, city, old_owner):
        """Handle city bombing event."""
        self.log(f"City at ({city.x},{city.y}) was bombed back to neutral")

    # --- Turn processing ---

    def process_day(self):
        """Process one full day (both players)."""
        if self.state != STATE_PLAYING:
            return

        # Process human player turn (if not AI)
        # In the UI, human turns are handled interactively
        # Here we process AI turns

        for player_id in [PLAYER_1, PLAYER_2]:
            player = self.players[player_id]
            if player.is_ai and player_id in self.ai_controllers:
                self.current_player_id = player_id
                self.ai_controllers[player_id].process_turn()

        # Advance to next day
        self._next_day()

    def process_ai_turn(self, player_id):
        """Process a single AI player's turn."""
        if player_id in self.ai_controllers:
            self.current_player_id = player_id
            self.ai_controllers[player_id].process_turn()

    def _next_day(self):
        """Advance to the next day."""
        self.day_number += 1

        # Reset unit moves
        for unit in self.unit_list.get_alive():
            unit.reset_moves()
            unit.days_since_fog_cleared += 1

        # Process city production
        completed = self.city_list.manage_production(self)
        for city, unit_type_id in completed:
            if city.player_id != NEUTRAL:
                island_id = self.map.get_island_id_at(city.x, city.y)
                new_unit = self.add_unit(unit_type_id, city.player_id, city.x, city.y, island_id)
                self.log(f"Player {city.player_id} completed {new_unit.type.name} at ({city.x},{city.y})")

                # AI chooses next production
                if city.player_id in self.ai_controllers:
                    ai = self.ai_controllers[city.player_id]
                    next_type = ai.choose_production(city)
                    city.set_production(next_type)

        # Update island ownership status
        self._update_island_status()

        # Check game over
        self._check_game_over()

    def _update_island_status(self):
        """Update island ownership based on city control."""
        # This is used for AI decision making
        pass

    def _check_game_over(self):
        """Check if the game is over."""
        if self.day_number < GAME_OVER_MIN_DAY:
            return

        for player_id in [PLAYER_1, PLAYER_2]:
            units = self.unit_list.count_player_units(player_id)
            cities = self.city_list.count_player_cities(player_id)

            if units <= GAME_OVER_MIN_UNITS and cities <= GAME_OVER_MIN_CITIES:
                winner = PLAYER_2 if player_id == PLAYER_1 else PLAYER_1
                self.state = STATE_GAME_OVER
                self.winner = winner
                self.log(f"Player {winner} wins! Player {player_id} has been defeated.")
                return

    def end_player_turn(self, player_id):
        """End a human player's turn."""
        # Reset moves for next day is handled in _next_day
        pass

    def get_player_units_with_moves(self, player_id):
        """Get player units that still have moves."""
        return self.unit_list.get_units_with_moves(player_id)

    def _helicopter_on_safe_ground(self, unit):
        """Check if a helicopter is on land, a carrier, or in a city (no fuel use)."""
        if not unit.is_helicopter():
            return False
        # On land
        if self.map.is_land(unit.x, unit.y):
            return True
        # In a city
        city = self.city_list.get_city_at(unit.x, unit.y)
        if city:
            return True
        # On a friendly carrier
        if unit.is_cargo():
            parent = self.unit_list.get(unit.is_cargo_of)
            if parent and parent.is_carrier():
                return True
        # Adjacent to (on top of) a friendly carrier
        carrier = self.unit_list.get_first_player_carrier_at(unit.player_id, unit.x, unit.y)
        if carrier:
            return True
        return False

    def skip_unit(self, unit):
        """Skip a unit's remaining moves."""
        unit.moves_left = 0
        if unit.can_fly():
            # Helicopters on safe ground don't use fuel when staying overnight
            if self.game_mode == "4.0" and self._helicopter_on_safe_ground(unit):
                return
            if unit.use_fuel():
                self.kill_unit(unit)

    def sleep_unit(self, unit):
        """Put a unit to sleep."""
        unit.sleep()
        if unit.can_fly():
            # Helicopters on safe ground don't use fuel when staying overnight
            if self.game_mode == "4.0" and self._helicopter_on_safe_ground(unit):
                return
            if unit.use_fuel():
                self.kill_unit(unit)

    def wake_unit(self, unit):
        """Wake a sleeping unit."""
        unit.wake()

    def wake_units_at(self, player_id, x, y):
        """Wake all player units at a position."""
        for unit in self.unit_list.get_player_units_at(player_id, x, y):
            unit.wake()

    def set_city_production(self, city, unit_type_id):
        """Set city production."""
        city.set_production(unit_type_id)

    def get_visible_enemy_units(self, player_id):
        """Get enemy units visible to a player (not hidden by fog or submarine stealth)."""
        player = self.players[player_id]
        enemy_id = PLAYER_2 if player_id == PLAYER_1 else PLAYER_1
        visible = []

        for unit in self.unit_list.get_player_units(enemy_id):
            if unit.is_cargo():
                continue

            # Check if in fog
            if player.is_fogged(unit.x, unit.y):
                if unit.is_submarine():
                    detected = False
                    for friendly in self.unit_list.get_player_units(player_id):
                        dist = max(abs(friendly.x - unit.x), abs(friendly.y - unit.y))
                        if dist > 1:
                            continue
                        if self.game_mode == "classic":
                            # Classic 3.01: any adjacent unit detects submarines
                            detected = True
                            break
                        else:
                            # 4.0: only destroyers detect submarines
                            if friendly.is_destroyer():
                                detected = True
                                break
                    if not detected:
                        continue
                else:
                    continue

            visible.append(unit)

        return visible
