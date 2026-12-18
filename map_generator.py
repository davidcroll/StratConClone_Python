"""Map generation for Strategic Conquest 3.01.

Generates a world map with islands (as random polygons) and cities.
Based on the original game's map generation and the web clone's approach.
"""

import math
import random
from constants import MAP_WIDTH, MAP_HEIGHT, SEA, LAND, NEUTRAL


class MapGenerator:
    """Generates the game map with islands and cities."""

    def __init__(self, width=MAP_WIDTH, height=MAP_HEIGHT, seed=None):
        self.width = width
        self.height = height
        self.rng = random.Random(seed)
        # Grid uses 1-based indexing like the original (1..width, 1..height)
        # We'll use 0-based internally but keep the same feel
        self.terrain = [[SEA for _ in range(height)] for _ in range(width)]
        self.island_id = [[-1 for _ in range(height)] for _ in range(width)]
        self.islands = []  # List of lists of (x, y) tuples

    def generate(self):
        """Generate the complete map."""
        self._add_islands()
        self._identify_islands()
        return self.terrain, self.island_id, self.islands

    def _add_islands(self):
        """Add islands to the map using random polygons."""
        # Two large starting islands (one for each player)
        # Player 1 island: upper-left area
        cx1 = self.rng.randint(int(self.width * 0.25), int(self.width * 0.40))
        cy1 = self.rng.randint(int(self.height * 0.30), int(self.height * 0.45))
        w1 = self.rng.randint(6, 10)
        h1 = self.rng.randint(5, 8)
        self._define_island_polygon(cx1, cy1, w1, h1)

        # Player 2 island: lower-right area
        cx2 = self.rng.randint(int(self.width * 0.60), int(self.width * 0.75))
        cy2 = self.rng.randint(int(self.height * 0.55), int(self.height * 0.70))
        w2 = self.rng.randint(5, 8)
        h2 = self.rng.randint(4, 7)
        self._define_island_polygon(cx2, cy2, w2, h2)

        # Additional random islands scattered across the map
        for i in range(8, self.width - 4, 12):
            for j in range(6, self.height - 4, 10):
                roll = self.rng.randint(1, 4)
                if roll == 1 and self.rng.randint(1, 1000) % 2 == 0:
                    cx = self.rng.randint(max(2, i - 5), min(self.width - 2, i + 5))
                    cy = self.rng.randint(max(2, j - 4), min(self.height - 2, j + 4))
                    w = self.rng.randint(2, 5)
                    h = self.rng.randint(2, 5)
                    self._define_island_polygon(cx, cy, w, h)
                elif roll == 2 and self.rng.randint(1, 1000) % 3 == 0:
                    cx = self.rng.randint(max(2, i - 5), min(self.width - 2, i + 5))
                    cy = self.rng.randint(max(2, j - 4), min(self.height - 2, j + 4))
                    w = self.rng.randint(3, 6)
                    h = self.rng.randint(3, 6)
                    self._define_island_polygon(cx, cy, w, h)
                elif roll == 3 and self.rng.randint(1, 1000) % 2 == 0:
                    cx = self.rng.randint(max(2, i - 5), min(self.width - 2, i + 5))
                    cy = self.rng.randint(max(2, j - 4), min(self.height - 2, j + 4))
                    w = self.rng.randint(3, 7)
                    h = self.rng.randint(4, 8)
                    self._define_island_polygon(cx, cy, w, h)
                elif roll == 4 and self.rng.randint(1, 1000) % 2 == 0:
                    cx = self.rng.randint(max(2, i - 5), min(self.width - 2, i + 5))
                    cy = self.rng.randint(max(2, j - 4), min(self.height - 2, j + 4))
                    w = self.rng.randint(4, 8)
                    h = self.rng.randint(5, 9)
                    self._define_island_polygon(cx, cy, w, h)

    def _define_island_polygon(self, center_x, center_y, width, height):
        """Define an island as a random polygon and mark cells as land."""
        # Generate polygon points
        points = []
        deg = 0.0
        while deg <= 6.4 and len(points) < 50:
            x = round(width * math.cos(deg))
            y = round(height * math.sin(deg))
            points.append((center_x + x, center_y + y))
            deg += self.rng.uniform(0.5, 0.8)

        if len(points) < 3:
            return

        # Fill polygon using point-in-polygon algorithm (Ray casting)
        min_x = max(0, center_x - width - 1)
        max_x = min(self.width - 1, center_x + width + 1)
        min_y = max(0, center_y - height - 1)
        max_y = min(self.height - 1, center_y + height + 1)

        for x in range(min_x, max_x + 1):
            for y in range(min_y, max_y + 1):
                if self._point_in_polygon(x, y, points):
                    self.terrain[x][y] = LAND

    def _point_in_polygon(self, x, y, points):
        """Ray casting algorithm to test if point is inside polygon."""
        n = len(points)
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = points[i]
            xj, yj = points[j]
            if ((yi <= y < yj) or (yj <= y < yi)) and \
               (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
                inside = not inside
            j = i
        return inside

    def _identify_islands(self):
        """Identify connected landmasses and assign island IDs."""
        visited = [[False for _ in range(self.height)] for _ in range(self.width)]
        current_island_id = 0

        for x in range(self.width):
            for y in range(self.height):
                if self.terrain[x][y] == LAND and not visited[x][y]:
                    # Flood fill to find all connected land cells
                    island_cells = []
                    stack = [(x, y)]
                    while stack:
                        cx, cy = stack.pop()
                        if cx < 0 or cx >= self.width or cy < 0 or cy >= self.height:
                            continue
                        if visited[cx][cy] or self.terrain[cx][cy] != LAND:
                            continue
                        visited[cx][cy] = True
                        self.island_id[cx][cy] = current_island_id
                        island_cells.append((cx, cy))
                        # Check all 8 neighbors
                        for dx in [-1, 0, 1]:
                            for dy in [-1, 0, 1]:
                                if dx == 0 and dy == 0:
                                    continue
                                stack.append((cx + dx, cy + dy))
                    if island_cells:
                        self.islands.append(island_cells)
                        current_island_id += 1

    def get_island_id_at(self, x, y):
        """Get the island ID at a given position."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.island_id[x][y]
        return -1

    def is_land(self, x, y):
        """Check if a cell is land."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.terrain[x][y] == LAND
        return False

    def is_sea(self, x, y):
        """Check if a cell is sea."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.terrain[x][y] == SEA
        return False

    def is_sea_next_to_land(self, x, y):
        """Check if a sea cell is adjacent to land."""
        if not self.is_sea(x, y):
            return False
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                if self.is_land(x + dx, y + dy):
                    return True
        return False

    def get_island_id_next_to(self, x, y):
        """Get the island ID of any land adjacent to this cell."""
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if self.is_land(nx, ny):
                    return self.island_id[nx][ny]
        return -1
