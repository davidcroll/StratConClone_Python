"""Player class for Strategic Conquest 3.01."""

from constants import NUM_UNIT_TYPES, PLAYER_1, PLAYER_2


class Player:
    """A player in the game (human or AI)."""

    def __init__(self, player_id, is_ai, difficulty=5):
        self.player_id = player_id
        self.is_ai = is_ai
        self.difficulty = difficulty  # 1-15, only used for AI

        # Unit counts by type
        self.unit_counts = [0] * NUM_UNIT_TYPES

        # Viewport position (top-left cell shown on screen)
        self.viewport_x = 0
        self.viewport_y = 0

        # Fog of war: True = covered by fog, False = visible
        self.fog = None  # Will be initialized by game

    def get_enemy_id(self):
        return PLAYER_2 if self.player_id == PLAYER_1 else PLAYER_1

    def increase_unit_count(self, unit_type_id):
        self.unit_counts[unit_type_id] += 1

    def decrease_unit_count(self, unit_type_id):
        self.unit_counts[unit_type_id] -= 1

    def get_unit_count(self, unit_type_id):
        return self.unit_counts[unit_type_id]

    def total_units(self):
        return sum(self.unit_counts)

    def init_fog(self, width, height):
        """Initialize fog of war grid (all covered)."""
        self.fog = [[True for _ in range(height)] for _ in range(width)]

    def clear_fog(self, x, y):
        """Clear fog at a specific cell."""
        if self.fog and 0 <= x < len(self.fog) and 0 <= y < len(self.fog[0]):
            self.fog[x][y] = False

    def is_fogged(self, x, y):
        """Check if a cell is covered by fog."""
        if not self.fog:
            return True
        if 0 <= x < len(self.fog) and 0 <= y < len(self.fog[0]):
            return self.fog[x][y]
        return True

    def clear_fog_around(self, x, y, radius, width, height):
        """Clear fog in a square radius around a position."""
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < width and 0 <= ny < height:
                    self.clear_fog(nx, ny)

    def set_viewport(self, x, y, max_x, max_y, vp_width, vp_height):
        """Set viewport position with bounds checking."""
        self.viewport_x = max(0, min(x, max_x - vp_width))
        self.viewport_y = max(0, min(y, max_y - vp_height))

    def __repr__(self):
        ai_str = "AI" if self.is_ai else "Human"
        return f"Player({self.player_id}, {ai_str}, diff={self.difficulty})"
