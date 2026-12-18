"""A* pathfinding for Strategic Conquest 3.01.

Used for land and sea units to navigate around terrain.
Aircraft use simple direct movement.
"""

import heapq
from constants import SEA, LAND


class Pathfinding:
    """A* pathfinding on the game grid."""

    def __init__(self, game_map, unit_list, player_id):
        self.map = game_map
        self.unit_list = unit_list
        self.player_id = player_id
        self.width = game_map.width
        self.height = game_map.height

    def get_next_step(self, start_x, start_y, dest_x, dest_y, moves_on_land, moves_on_water):
        """Get the next step toward the destination.

        Returns (next_x, next_y) or (start_x, start_y) if no path found.
        """
        if start_x == dest_x and start_y == dest_y:
            return (start_x, start_y)

        path = self._astar(start_x, start_y, dest_x, dest_y, moves_on_land, moves_on_water)
        if path and len(path) > 1:
            return path[1]
        return (start_x, start_y)

    def _astar(self, start_x, start_y, dest_x, dest_y, moves_on_land, moves_on_water):
        """A* search algorithm."""
        open_set = []
        heapq.heappush(open_set, (0, start_x, start_y))

        came_from = {}
        g_score = {(start_x, start_y): 0}
        f_score = {(start_x, start_y): self._heuristic(start_x, start_y, dest_x, dest_y)}

        open_set_hash = {(start_x, start_y)}

        while open_set:
            current_f, current_x, current_y = heapq.heappop(open_set)
            current = (current_x, current_y)

            if current in open_set_hash:
                open_set_hash.remove(current)

            if current_x == dest_x and current_y == dest_y:
                return self._reconstruct_path(came_from, current)

            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    if dx == 0 and dy == 0:
                        continue

                    nx, ny = current_x + dx, current_y + dy
                    neighbor = (nx, ny)

                    if not self._is_valid_move(nx, ny, moves_on_land, moves_on_water):
                        continue

                    # Prevent moving through enemy units (except destination)
                    if (nx, ny) != (dest_x, dest_y):
                        if self._has_enemy_unit(nx, ny):
                            continue

                    tentative_g = g_score.get(current, float('inf')) + 1

                    if tentative_g < g_score.get(neighbor, float('inf')):
                        came_from[neighbor] = current
                        g_score[neighbor] = tentative_g
                        f_score[neighbor] = tentative_g + self._heuristic(nx, ny, dest_x, dest_y)
                        if neighbor not in open_set_hash:
                            heapq.heappush(open_set, (f_score[neighbor], nx, ny))
                            open_set_hash.add(neighbor)

        return None  # No path found

    def _reconstruct_path(self, came_from, current):
        """Reconstruct path from came_from map."""
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return path

    def _heuristic(self, x1, y1, x2, y2):
        """Chebyshev distance heuristic (matches 8-directional movement)."""
        return max(abs(x1 - x2), abs(y1 - y2))

    def _is_valid_move(self, x, y, moves_on_land, moves_on_water):
        """Check if a unit can move to this cell based on terrain."""
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return False

        is_land = self.map.is_land(x, y)
        is_sea = self.map.is_sea(x, y)

        if moves_on_land and not moves_on_water:
            # Land-only unit (Tank)
            if is_sea:
                # Exception: can move onto friendly transport
                if self._has_friendly_transport(x, y):
                    return True
                return False
            return True

        elif moves_on_water and not moves_on_land:
            # Sea-only unit (ships)
            if is_land:
                return False
            # Exception: cannot move onto cell with friendly sea vessel
            if self._has_friendly_sea_vessel(x, y):
                return False
            return True

        else:
            # Can move on both (aircraft)
            return True

    def _has_enemy_unit(self, x, y):
        """Check if there's an enemy unit at this position."""
        enemy_id = 2 if self.player_id == 1 else 1
        for unit in self.unit_list.get_units_at(x, y):
            if unit.player_id == enemy_id and unit.is_alive() and not unit.is_cargo():
                return True
        return False

    def _has_friendly_transport(self, x, y):
        """Check if there's a friendly transport at this position."""
        for unit in self.unit_list.get_units_at(x, y):
            if unit.player_id == self.player_id and unit.is_transport() and unit.is_alive():
                return True
        return False

    def _has_friendly_sea_vessel(self, x, y):
        """Check if there's a friendly sea vessel at this position."""
        for unit in self.unit_list.get_units_at(x, y):
            if unit.player_id == self.player_id and unit.is_sea_vessel() and unit.is_alive():
                return True
        return False
