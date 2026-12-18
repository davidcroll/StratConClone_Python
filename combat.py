"""Combat resolution for Strategic Conquest 3.01.

Combat rules from the original game:
- Unit vs Unit: probability based on strength difference
  factor = 2 + defender_strength - attacker_strength (min 1)
  success chance = 1/factor
  On success: defender loses 1 strength
  On failure: 50% chance attacker loses 1 strength

- Unit vs City (capture attempt by Tank):
  50% chance of success
  On success: city changes ownership, attacking tank is absorbed (destroyed)
  On failure: 50% chance attacker loses 1 strength

- Bomber: drops bomb, destroys everything in blast radius
  Bomber is a one-shot unit (destroyed after bombing)
"""

import random
from constants import NEUTRAL, MAX_CARGO


class CombatSystem:
    """Handles all combat resolution."""

    def __init__(self, rng=None):
        self.rng = rng or random.Random()

    def attack_unit(self, attacker, defender, game):
        """Resolve an attack by attacker on defender.

        Returns a dict with the result.
        """
        result = {
            'attacker_id': attacker.id,
            'defender_id': defender.id,
            'success': False,
            'attacker_destroyed': False,
            'defender_destroyed': False,
            'message': ''
        }

        attacker.use_attack()
        attacker.use_move()
        if attacker.can_fly():
            if attacker.use_fuel():
                result['attacker_destroyed'] = True
                result['message'] = f"{attacker.type.name} ran out of fuel and crashed!"
                game.kill_unit(attacker)
                return result

        # Artillery cannot fire from a transport
        if attacker.is_artillery() and attacker.is_cargo():
            result['message'] = "Artillery cannot fire from a transport!"
            return result

        # Calculate success probability
        # factor = 2 + defender_strength - attacker_strength (min 1)
        factor = 2 + defender.strength - attacker.strength
        if factor < 1:
            factor = 1

        # Special rules from original game:
        # - Transports never win when attacking
        if attacker.is_transport():
            factor = 1000  # Effectively never succeeds

        # - Submarines are vulnerable to aircraft
        # - Destroyers are effective against submarines
        # These are handled by the strength-based system

        if self.rng.randint(1, factor) == 1:
            # Attack successful
            result['success'] = True
            if defender.reduce_strength():
                result['defender_destroyed'] = True
                game.kill_unit(defender)
                result['message'] = f"{attacker.type.name} destroyed {defender.type.name}!"
            else:
                result['message'] = f"{attacker.type.name} hit {defender.type.name} (str={defender.strength})"
        else:
            # Attack failed
            result['message'] = f"{attacker.type.name} attack failed"
            # Artillery attacks from distance - no return damage
            if not attacker.is_artillery():
                if self.rng.randint(1, 2) == 1:
                    if attacker.reduce_strength():
                        result['attacker_destroyed'] = True
                        game.kill_unit(attacker)
                        result['message'] += f" - {attacker.type.name} destroyed!"

        return result

    def attack_city(self, attacker, city, game):
        """Resolve an attack on a city (capture attempt).

        Only tanks can capture cities.
        Returns a dict with the result.
        """
        result = {
            'attacker_id': attacker.id,
            'city_id': city.id,
            'success': False,
            'attacker_destroyed': False,
            'city_captured': False,
            'message': ''
        }

        attacker.use_attack()
        attacker.use_move()
        if attacker.can_fly():
            if attacker.use_fuel():
                result['attacker_destroyed'] = True
                result['message'] = f"{attacker.type.name} ran out of fuel and crashed!"
                game.kill_unit(attacker)
                return result

        # Check if there are defending units in the city
        defenders = game.unit_list.get_enemy_units_at(attacker.player_id, city.x, city.y)
        if defenders:
            # Must destroy defenders first - attack the first one
            return self.attack_unit(attacker, defenders[0], game)

        # 50% chance of capture success
        if self.rng.randint(1, 2) == 1:
            # Capture successful
            result['success'] = True
            result['city_captured'] = True
            old_owner = city.set_player(attacker.player_id)
            game.on_city_captured(city, attacker.player_id, old_owner)
            # Attacking tank is absorbed into the city
            result['attacker_destroyed'] = True
            game.kill_unit(attacker)
            result['message'] = f"City captured by Player {attacker.player_id}!"
        else:
            # Capture failed - 50% chance attacker loses strength
            result['message'] = "City attack failed"
            if self.rng.randint(1, 2) == 1:
                if attacker.reduce_strength():
                    result['attacker_destroyed'] = True
                    game.kill_unit(attacker)
                    result['message'] += f" - {attacker.type.name} destroyed!"

        return result

    def drop_bomb(self, bomber, target_x, target_y, game):
        """Bomber drops a bomb at target location.

        Destroys all units in blast radius.
        Enemy cities in blast radius become neutral.
        Bomber is destroyed after bombing (one-shot unit).
        """
        result = {
            'bomber_id': bomber.id,
            'target_x': target_x,
            'target_y': target_y,
            'units_destroyed': [],
            'cities_bombed': [],
            'message': ''
        }

        radius = bomber.bomb_blast_radius
        if radius < 0:
            radius = 0

        # Move bomber to target location
        bomber.set_position(target_x, target_y)
        bomber.use_move()
        if bomber.use_fuel():
            pass  # Will be killed below anyway

        # Destroy everything in blast radius
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                x, y = target_x + dx, target_y + dy
                if x < 0 or x >= game.map.width or y < 0 or y >= game.map.height:
                    continue

                # Kill all units at this location
                units_at = game.unit_list.get_units_at(x, y)
                for unit in units_at:
                    if unit.is_alive() and unit.id != bomber.id:
                        result['units_destroyed'].append(unit.id)
                        game.kill_unit(unit)

                # Bomb enemy cities (make them neutral)
                city = game.city_list.get_city_at(x, y)
                if city and city.player_id != bomber.player_id and city.player_id != NEUTRAL:
                    old_owner = city.set_player(NEUTRAL)
                    game.on_city_bombed(city, old_owner)
                    result['cities_bombed'].append(city.id)

        # Bomber is a one-shot unit - it's destroyed after bombing
        game.kill_unit(bomber)
        result['message'] = f"Bomber attacked ({target_x},{target_y}) - {len(result['units_destroyed'])} units destroyed"

        return result

    def can_attack_unit(self, attacker, defender):
        """Check if attacker can attack defender based on unit type matchups."""
        # Submarines can't attack aircraft (they have no AA weapons)
        if attacker.is_submarine() and defender.is_aircraft():
            return False

        # Transports can attack but never win (handled in attack_unit)

        # Aircraft can attack anything
        # Ships can attack ships and land units adjacent to shore
        # Tanks can attack land units and cities

        return True

    def get_attack_targets(self, unit, game):
        """Get list of valid attack targets for a unit within its range."""
        targets = []
        attack_range = unit.type.attack_range
        enemy_id = 2 if unit.player_id == 1 else 1

        for dx in range(-attack_range, attack_range + 1):
            for dy in range(-attack_range, attack_range + 1):
                if dx == 0 and dy == 0:
                    continue
                x, y = unit.x + dx, unit.y + dy
                if x < 0 or x >= game.map.width or y < 0 or y >= game.map.height:
                    continue

                # Check for enemy units
                for other in game.unit_list.get_units_at(x, y):
                    if other.player_id == enemy_id and other.is_alive() and not other.is_cargo():
                        if self.can_attack_unit(unit, other):
                            targets.append(('unit', other))

                # Check for enemy cities (tanks can capture)
                city = game.city_list.get_city_at(x, y)
                if city and city.player_id != unit.player_id:
                    if unit.can_capture_city():
                        targets.append(('city', city))

        return targets
