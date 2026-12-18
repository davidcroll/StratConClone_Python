"""Computer AI for Strategic Conquest 3.01.

Features 15 difficulty levels (like the original game):
- Higher difficulty: better decision making, more aggressive expansion
- Lower difficulty: more random movement, slower reactions

AI behaviors:
- Tanks: capture nearby neutral/enemy cities, explore, load onto transports
- Fighters: explore fog of war, attack enemy units, return to refuel
- Bombers: attack enemy cities and unit concentrations
- Transports: load tanks, ferry them to enemy/neutral islands
- Destroyers: hunt submarines and transports, explore
- Submarines: attack enemy ships (especially carriers/battleships)
- Carriers: support fighter operations, explore
- Battleships: attack enemy ships and shore targets
"""

import random
from constants import (
    NEUTRAL, PLAYER_1, PLAYER_2, TASK_SLEEP, TASK_ACTIVE,
    UNIT_TANK, UNIT_FIGHTER, UNIT_BOMBER, UNIT_TRANSPORT,
    UNIT_DESTROYER, UNIT_SUBMARINE, UNIT_CARRIER, UNIT_BATTLESHIP,
    get_unit_type
)


class AI:
    """Computer player AI with adjustable difficulty."""

    def __init__(self, player_id, difficulty, game, rng=None):
        self.player_id = player_id
        self.difficulty = max(1, min(15, difficulty))
        self.game = game
        self.rng = rng or random.Random()

        # Difficulty affects behavior
        # Higher difficulty = larger search radius, more aggressive, better target priority
        self.search_radius = 3 + (self.difficulty // 3)  # 3-8
        self.aggression = 0.3 + (self.difficulty * 0.04)  # 0.34 - 0.9
        self.exploration_weight = 1.0 - (self.difficulty * 0.03)  # Higher diff = less random exploration

    def get_enemy_id(self):
        return PLAYER_2 if self.player_id == PLAYER_1 else PLAYER_1

    def process_turn(self):
        """Process all unit movements for this AI player."""
        units = self.game.unit_list.get_units_with_moves(self.player_id)
        for unit in units:
            if unit.is_alive() and unit.moves_left > 0 and not unit.is_asleep():
                self._process_unit(unit)

    def _process_unit(self, unit):
        """Process a single unit's movement."""
        max_iterations = 30  # Safety limit (max moves any unit has is 20)
        iteration = 0
        while unit.moves_left > 0 and unit.is_alive() and not unit.is_asleep() and iteration < max_iterations:
            iteration += 1
            moves_before = unit.moves_left
            moved = False

            if unit.is_tank():
                moved = self._process_tank(unit)
            elif unit.is_fighter():
                moved = self._process_fighter(unit)
            elif unit.is_bomber():
                moved = self._process_bomber(unit)
            elif unit.is_transport():
                moved = self._process_transport(unit)
            elif unit.is_destroyer():
                moved = self._process_destroyer(unit)
            elif unit.is_submarine():
                moved = self._process_submarine(unit)
            elif unit.is_carrier():
                moved = self._process_carrier(unit)
            elif unit.is_battleship():
                moved = self._process_battleship(unit)

            # Safety: if no move was consumed, force stop
            if unit.moves_left >= moves_before:
                unit.moves_left = 0
                break

            if not moved:
                break

    def _find_nearest_target(self, unit, target_fn, max_range=None):
        """Find the nearest target matching a condition."""
        if max_range is None:
            max_range = self.search_radius

        # Cap search radius for performance
        max_range = min(max_range, 15)

        best_target = None
        best_dist = float('inf')

        for x in range(max(0, unit.x - max_range), min(self.game.map.width, unit.x + max_range + 1)):
            for y in range(max(0, unit.y - max_range), min(self.game.map.height, unit.y + max_range + 1)):
                if target_fn(x, y):
                    dist = max(abs(x - unit.x), abs(y - unit.y))
                    if dist < best_dist:
                        best_dist = dist
                        best_target = (x, y)
                        # Early exit if adjacent
                        if best_dist <= 1:
                            return best_target

        return best_target

    def _move_toward(self, unit, target_x, target_y):
        """Move unit one step toward target. Returns True if moved."""
        if unit.moves_left <= 0:
            return False

        result = self.game.move_unit(unit, target_x, target_y)
        return result

    def _try_attack_at(self, unit, x, y):
        """Try to attack at a position. Returns True if attack happened."""
        enemy_id = self.get_enemy_id()

        # Check for enemy units
        enemy_units = self.game.unit_list.get_enemy_units_at(unit.player_id, x, y)
        if enemy_units:
            # Prioritize transports
            transport = self.game.unit_list.get_first_enemy_transport_at(unit.player_id, x, y)
            target = transport if transport else enemy_units[0]
            self.game.combat.attack_unit(unit, target, self.game)
            return True

        # Check for enemy/neutral cities (tanks only)
        city = self.game.city_list.get_city_at(x, y)
        if city and city.player_id != unit.player_id and unit.can_capture_city():
            self.game.combat.attack_city(unit, city, self.game)
            return True

        return False

    # --- Tank AI ---

    def _process_tank(self, unit):
        """Tank AI: capture cities, explore, board transports."""
        # If cargo, stay put
        if unit.is_cargo():
            unit.moves_left = 0
            return False

        # 1. Check if on a transport and should unload near enemy/neutral city
        # 2. Look for adjacent enemy/neutral city to capture
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                x, y = unit.x + dx, unit.y + dy
                city = self.game.city_list.get_city_at(x, y)
                if city and city.player_id != unit.player_id:
                    # Attack/capture the city
                    self.game.combat.attack_city(unit, city, self.game)
                    return unit.is_alive() and unit.moves_left > 0

        # 3. Look for nearby neutral/enemy city to move toward
        def is_target_city(x, y):
            city = self.game.city_list.get_city_at(x, y)
            if city and city.player_id != unit.player_id:
                return True
            return False

        target = self._find_nearest_target(unit, is_target_city, self.search_radius)
        if target:
            return self._move_toward(unit, target[0], target[1])

        # 4. Look for transport to board (if on coast and transports available)
        if self.game.map.is_sea_next_to_land(unit.x, unit.y):
            transport = self.game.unit_list.get_transport_waiting_for_cargo(
                unit.player_id, unit.island_id)
            if transport and not transport.cargo_full():
                return self._move_toward(unit, transport.x, transport.y)

        # 5. Explore: move toward fog of war
        def is_fogged_land(x, y):
            if not self.game.map.is_land(x, y):
                return False
            player = self.game.players[unit.player_id]
            return player.is_fogged(x, y)

        target = self._find_nearest_target(unit, is_fogged_land, self.search_radius)
        if target and self.rng.random() < (1.0 - self.exploration_weight * 0.5):
            return self._move_toward(unit, target[0], target[1])

        # 6. Random land move
        if self.rng.random() < self.exploration_weight:
            return self._random_move(unit, land_only=True)

        unit.moves_left = 0
        return False

    # --- Fighter AI ---

    def _process_fighter(self, unit):
        """Fighter AI: explore, attack aircraft, return to refuel."""
        # Low fuel - return to nearest friendly city or carrier
        if unit.fuel < 8:
            target = self._find_nearest_refuel(unit)
            if target:
                if unit.x == target[0] and unit.y == target[1]:
                    unit.refuel()
                    unit.moves_left = 0
                    return False
                return self._move_toward(unit, target[0], target[1])
            else:
                # Nowhere to refuel - land anywhere friendly
                unit.moves_left = 0
                return False

        # 1. Attack nearby enemy aircraft (priority)
        enemy_id = self.get_enemy_id()
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                if dx == 0 and dy == 0:
                    continue
                x, y = unit.x + dx, unit.y + dy
                for enemy in self.game.unit_list.get_enemy_units_at(unit.player_id, x, y):
                    if enemy.is_aircraft():
                        self.game.combat.attack_unit(unit, enemy, self.game)
                        return unit.is_alive() and unit.moves_left > 0

        # 2. Attack any nearby enemy unit
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                x, y = unit.x + dx, unit.y + dy
                if self._try_attack_at(unit, x, y):
                    return unit.is_alive() and unit.moves_left > 0

        # 3. Explore fog of war
        def is_fogged(x, y):
            player = self.game.players[unit.player_id]
            return player.is_fogged(x, y)

        target = self._find_nearest_target(unit, is_fogged, self.search_radius + 5)
        if target:
            return self._move_toward(unit, target[0], target[1])

        # 4. Random move
        return self._random_move(unit, land_only=False)

    def _find_nearest_refuel(self, unit):
        """Find nearest friendly city or carrier for refueling."""
        best = None
        best_dist = float('inf')

        for city in self.game.city_list.get_player_cities(unit.player_id):
            dist = max(abs(city.x - unit.x), abs(city.y - unit.y))
            if dist < best_dist and dist <= unit.fuel:
                best_dist = dist
                best = (city.x, city.y)

        for u in self.game.unit_list.get_player_units(unit.player_id):
            if u.is_carrier() and not u.cargo_full():
                dist = max(abs(u.x - unit.x), abs(u.y - unit.y))
                if dist < best_dist and dist <= unit.fuel:
                    best_dist = dist
                    best = (u.x, u.y)

        return best

    # --- Bomber AI ---

    def _process_bomber(self, unit):
        """Bomber AI: attack enemy cities and unit concentrations."""
        # Low fuel - return to base
        if unit.fuel < 10:
            target = self._find_nearest_refuel(unit)
            if target:
                if unit.x == target[0] and unit.y == target[1]:
                    unit.refuel()
                    unit.moves_left = 0
                    return False
                return self._move_toward(unit, target[0], target[1])
            unit.moves_left = 0
            return False

        enemy_id = self.get_enemy_id()

        # 1. Look for enemy city to bomb
        def is_enemy_city(x, y):
            city = self.game.city_list.get_city_at(x, y)
            return city and city.player_id == enemy_id

        target = self._find_nearest_target(unit, is_enemy_city, self.search_radius + 3)
        if target and self.rng.random() < self.aggression:
            self.game.combat.drop_bomb(unit, target[0], target[1], self.game)
            return False  # Bomber is destroyed after bombing

        # 2. Look for enemy unit concentration
        def is_enemy_unit(x, y):
            return len(self.game.unit_list.get_enemy_units_at(unit.player_id, x, y)) > 0

        target = self._find_nearest_target(unit, is_enemy_unit, self.search_radius)
        if target and self.rng.random() < self.aggression:
            self.game.combat.drop_bomb(unit, target[0], target[1], self.game)
            return False

        # 3. Move toward enemy territory
        target = self._find_nearest_target(unit, is_enemy_city, self.search_radius + 10)
        if target:
            return self._move_toward(unit, target[0], target[1])

        # 4. Explore
        def is_fogged(x, y):
            player = self.game.players[unit.player_id]
            return player.is_fogged(x, y)

        target = self._find_nearest_target(unit, is_fogged, self.search_radius + 5)
        if target:
            return self._move_toward(unit, target[0], target[1])

        return self._random_move(unit, land_only=False)

    # --- Transport AI ---

    def _process_transport(self, unit):
        """Transport AI: load tanks, ferry to target islands, unload."""
        if unit.task_status == 0:
            # Seeking load position - move away from city to sea
            if self.game.city_list.is_city_at(unit.x, unit.y):
                # Move to adjacent sea cell
                for dx in [-1, 0, 1]:
                    for dy in [-1, 0, 1]:
                        if dx == 0 and dy == 0:
                            continue
                        x, y = unit.x + dx, unit.y + dy
                        if self.game.map.is_sea(x, y) and \
                           not self.game.unit_list.is_player_sea_vessel_at(unit.player_id, x, y):
                            return self._move_toward(unit, x, y)
                unit.moves_left = 0
                return False
            else:
                # At sea - wait for cargo
                unit.cargo_load_x = unit.x
                unit.cargo_load_y = unit.y
                unit.task_status = 1

        elif unit.task_status == 1:
            # Accepting cargo - wake nearby tanks to board
            self._call_tanks_to_transport(unit)
            target_cargo = 2 + (self.difficulty // 5)  # 2-5 tanks depending on difficulty
            if unit.cargo_count() >= target_cargo:
                unit.task_status = 2
            else:
                unit.moves_left = 0
                return False

        elif unit.task_status == 2:
            # Cargo loaded - move to enemy/neutral island
            if self.game.map.is_sea_next_to_land(unit.x, unit.y):
                adjacent_island = self.game.map.get_island_id_next_to(unit.x, unit.y)
                if adjacent_island != unit.cargo_load_island_id and adjacent_island >= 0:
                    # Check if this island has targets
                    cities = self.game.city_list.get_cities_on_island(adjacent_island)
                    has_target = any(c.player_id != unit.player_id for c in cities)
                    if has_target or len(cities) == 0:
                        # Unload here
                        unit.task_status = 3
                        self._unload_cargo(unit)
                        return True

            # Find target island
            target = self._find_target_island_for_transport(unit)
            if target:
                return self._move_toward(unit, target[0], target[1])
            else:
                # Explore
                return self._random_move(unit, land_only=False)

        elif unit.task_status == 3:
            # Unloading
            self._unload_cargo(unit)
            if unit.cargo_count() == 0:
                unit.task_status = 4

        elif unit.task_status == 4:
            # Return to load position
            if unit.x == unit.cargo_load_x and unit.y == unit.cargo_load_y:
                unit.task_status = 1
            else:
                return self._move_toward(unit, unit.cargo_load_x, unit.cargo_load_y)

        unit.moves_left = 0
        return False

    def _call_tanks_to_transport(self, transport):
        """Signal nearby tanks to move to the transport."""
        for u in self.game.unit_list.get_player_units(transport.player_id):
            if u.is_tank() and u.island_id == transport.island_id and not u.is_cargo():
                dist = max(abs(u.x - transport.x), abs(u.y - transport.y))
                if dist <= 5:
                    u.move_to_x = transport.x
                    u.move_to_y = transport.y
                    if u.is_asleep():
                        u.wake()

    def _unload_cargo(self, transport):
        """Unload cargo units from transport."""
        cargo_ids = list(transport.cargo)
        for cargo_id in cargo_ids:
            cargo_unit = self.game.unit_list.get(cargo_id)
            if cargo_unit and cargo_unit.is_alive():
                cargo_unit.is_cargo_of = -1
                cargo_unit.wake()
                # Find adjacent land cell to unload to
                for dx in [-1, 0, 1]:
                    for dy in [-1, 0, 1]:
                        if dx == 0 and dy == 0:
                            continue
                        x, y = transport.x + dx, transport.y + dy
                        if self.game.map.is_land(x, y):
                            cargo_unit.set_position(x, y)
                            break
                    if not cargo_unit.is_cargo():
                        break
            transport.remove_cargo(cargo_id)

    def _find_target_island_for_transport(self, unit):
        """Find an enemy or neutral island to invade."""
        enemy_id = self.get_enemy_id()
        best = None
        best_dist = float('inf')

        for island_id, cells in enumerate(self.game.map.islands):
            if island_id == unit.cargo_load_island_id:
                continue
            cities = self.game.city_list.get_cities_on_island(island_id)
            has_enemy = any(c.player_id == enemy_id for c in cities)
            has_neutral = any(c.player_id == NEUTRAL for c in cities)

            if has_enemy or has_neutral or len(cities) == 0:
                # Find closest sea cell adjacent to this island
                for (cx, cy) in cells:
                    for dx in [-1, 0, 1]:
                        for dy in [-1, 0, 1]:
                            sx, sy = cx + dx, cy + dy
                            if self.game.map.is_sea(sx, sy):
                                dist = max(abs(sx - unit.x), abs(sy - unit.y))
                                if dist < best_dist:
                                    best_dist = dist
                                    best = (sx, sy)

        return best

    # --- Destroyer AI ---

    def _process_destroyer(self, unit):
        """Destroyer AI: hunt submarines and transports, explore."""
        enemy_id = self.get_enemy_id()

        # 1. Attack adjacent enemy units (prioritize subs and transports)
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                x, y = unit.x + dx, unit.y + dy
                enemies = self.game.unit_list.get_enemy_units_at(unit.player_id, x, y)
                if enemies:
                    # Prioritize: submarine > transport > other
                    target = None
                    for e in enemies:
                        if e.is_submarine():
                            target = e
                            break
                    if not target:
                        for e in enemies:
                            if e.is_transport():
                                target = e
                                break
                    if not target:
                        target = enemies[0]
                    self.game.combat.attack_unit(unit, target, self.game)
                    return unit.is_alive() and unit.moves_left > 0

        # 2. Move toward known enemy ships
        def is_enemy_ship(x, y):
            enemies = self.game.unit_list.get_enemy_units_at(unit.player_id, x, y)
            return any(e.is_sea_vessel() for e in enemies)

        target = self._find_nearest_target(unit, is_enemy_ship, self.search_radius + 10)
        if target:
            return self._move_toward(unit, target[0], target[1])

        # 3. Explore coastlines
        def is_fogged_coast(x, y):
            if not self.game.map.is_sea_next_to_land(x, y):
                return False
            player = self.game.players[unit.player_id]
            return player.is_fogged(x, y)

        target = self._find_nearest_target(unit, is_fogged_coast, self.search_radius + 5)
        if target:
            return self._move_toward(unit, target[0], target[1])

        # 4. Random sea move
        return self._random_move(unit, land_only=False, sea_only=True)

    # --- Submarine AI ---

    def _process_submarine(self, unit):
        """Submarine AI: attack enemy ships (especially carriers/battleships)."""
        enemy_id = self.get_enemy_id()

        # 1. Attack adjacent enemy ships (prioritize high-value targets)
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                x, y = unit.x + dx, unit.y + dy
                enemies = self.game.unit_list.get_enemy_units_at(unit.player_id, x, y)
                ships = [e for e in enemies if e.is_sea_vessel()]
                if ships:
                    # Prioritize: battleship > carrier > transport > other
                    target = None
                    for e in ships:
                        if e.is_battleship():
                            target = e
                            break
                    if not target:
                        for e in ships:
                            if e.is_carrier():
                                target = e
                                break
                    if not target:
                        for e in ships:
                            if e.is_transport():
                                target = e
                                break
                    if not target:
                        target = ships[0]
                    self.game.combat.attack_unit(unit, target, self.game)
                    return unit.is_alive() and unit.moves_left > 0

        # 2. Hunt enemy ships
        def is_enemy_ship(x, y):
            enemies = self.game.unit_list.get_enemy_units_at(unit.player_id, x, y)
            return any(e.is_sea_vessel() for e in enemies)

        target = self._find_nearest_target(unit, is_enemy_ship, self.search_radius + 8)
        if target:
            return self._move_toward(unit, target[0], target[1])

        # 3. Patrol near enemy islands
        def is_near_enemy_island(x, y):
            if not self.game.map.is_sea(x, y):
                return False
            island_id = self.game.map.get_island_id_next_to(x, y)
            if island_id < 0:
                return False
            cities = self.game.city_list.get_cities_on_island(island_id)
            return any(c.player_id == enemy_id for c in cities)

        target = self._find_nearest_target(unit, is_near_enemy_island, self.search_radius + 10)
        if target:
            return self._move_toward(unit, target[0], target[1])

        # 4. Random sea move
        return self._random_move(unit, land_only=False, sea_only=True)

    # --- Carrier AI ---

    def _process_carrier(self, unit):
        """Carrier AI: support air operations, stay back from enemy."""
        enemy_id = self.get_enemy_id()

        # 1. If enemy ships nearby, retreat
        def is_enemy_ship(x, y):
            enemies = self.game.unit_list.get_enemy_units_at(unit.player_id, x, y)
            return any(e.is_sea_vessel() for e in enemies)

        threat = self._find_nearest_target(unit, is_enemy_ship, 3)
        if threat:
            # Move away from threat
            dx = unit.x - threat[0]
            dy = unit.y - threat[1]
            new_x = unit.x + (1 if dx > 0 else -1 if dx < 0 else 0)
            new_y = unit.y + (1 if dy > 0 else -1 if dy < 0 else 0)
            if self.game.map.is_sea(new_x, new_y):
                return self._move_toward(unit, new_x, new_y)

        # 2. Move toward friendly aircraft that need refueling
        for u in self.game.unit_list.get_player_units(unit.player_id):
            if u.is_aircraft() and u.fuel < 10 and not u.is_cargo():
                dist = max(abs(u.x - unit.x), abs(u.y - unit.y))
                if dist <= unit.moves_left + 5:
                    return self._move_toward(unit, u.x, u.y)

        # 3. Follow the fleet / explore
        def is_fogged_sea(x, y):
            if not self.game.map.is_sea(x, y):
                return False
            player = self.game.players[unit.player_id]
            return player.is_fogged(x, y)

        target = self._find_nearest_target(unit, is_fogged_sea, self.search_radius)
        if target:
            return self._move_toward(unit, target[0], target[1])

        return self._random_move(unit, land_only=False, sea_only=True)

    # --- Battleship AI ---

    def _process_battleship(self, unit):
        """Battleship AI: attack enemy ships and shore targets."""
        enemy_id = self.get_enemy_id()

        # 1. Attack adjacent enemy units
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                x, y = unit.x + dx, unit.y + dy
                enemies = self.game.unit_list.get_enemy_units_at(unit.player_id, x, y)
                if enemies:
                    target = enemies[0]
                    self.game.combat.attack_unit(unit, target, self.game)
                    return unit.is_alive() and unit.moves_left > 0

        # 2. Move toward enemy ships
        def is_enemy_ship(x, y):
            enemies = self.game.unit_list.get_enemy_units_at(unit.player_id, x, y)
            return any(e.is_sea_vessel() for e in enemies)

        target = self._find_nearest_target(unit, is_enemy_ship, self.search_radius + 10)
        if target:
            return self._move_toward(unit, target[0], target[1])

        # 3. Patrol near enemy islands (shore bombardment)
        def is_near_enemy_island(x, y):
            if not self.game.map.is_sea(x, y):
                return False
            island_id = self.game.map.get_island_id_next_to(x, y)
            if island_id < 0:
                return False
            cities = self.game.city_list.get_cities_on_island(island_id)
            return any(c.player_id == enemy_id for c in cities)

        target = self._find_nearest_target(unit, is_near_enemy_island, self.search_radius + 10)
        if target:
            return self._move_toward(unit, target[0], target[1])

        # 4. Explore
        return self._random_move(unit, land_only=False, sea_only=True)

    # --- Helper methods ---

    def _random_move(self, unit, land_only=False, sea_only=False):
        """Make a random valid move."""
        moves = []
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                x, y = unit.x + dx, unit.y + dy
                if x < 0 or x >= self.game.map.width or y < 0 or y >= self.game.map.height:
                    continue
                if land_only and not self.game.map.is_land(x, y):
                    continue
                if sea_only and not self.game.map.is_sea(x, y):
                    continue
                if unit.is_sea_vessel() and self.game.unit_list.is_player_sea_vessel_at(unit.player_id, x, y):
                    continue
                moves.append((x, y))

        if moves:
            tx, ty = self.rng.choice(moves)
            return self._move_toward(unit, tx, ty)

        unit.moves_left = 0
        return False

    def choose_production(self, city):
        """Choose what unit a city should produce based on AI strategy."""
        player = self.game.players[self.player_id]
        enemy_id = self.get_enemy_id()

        tank_count = player.get_unit_count(UNIT_TANK)
        transport_count = player.get_unit_count(UNIT_TRANSPORT)
        destroyer_count = player.get_unit_count(UNIT_DESTROYER)
        fighter_count = player.get_unit_count(UNIT_FIGHTER)
        is_port = self.game.city_list.is_port_city(city, self.game.map)

        # Early game: build tanks and fighters
        if self.game.day_number <= 15:
            if fighter_count < 2:
                return UNIT_FIGHTER
            return UNIT_TANK

        # Check if transports are waiting for cargo
        waiting_transport = self.game.unit_list.get_transport_waiting_for_cargo(
            self.player_id, city.island_id)
        if waiting_transport:
            return UNIT_TANK

        # Port cities can build ships
        if is_port:
            if transport_count < 2:
                return UNIT_TRANSPORT
            if destroyer_count < 2:
                return UNIT_DESTROYER
            # Higher difficulty builds more varied navy
            if self.difficulty >= 8:
                roll = self.rng.randint(1, 10)
                if roll <= 2:
                    return UNIT_SUBMARINE
                elif roll <= 4:
                    return UNIT_CARRIER
                elif roll <= 5 and self.game.day_number > 50:
                    return UNIT_BATTLESHIP
            return UNIT_TANK

        # Land cities build tanks and aircraft
        if fighter_count < 3:
            return UNIT_FIGHTER

        # Higher difficulty builds bombers in late game
        if self.difficulty >= 10 and self.game.day_number > 80:
            if self.rng.random() < 0.2:
                return UNIT_BOMBER

        return UNIT_TANK
