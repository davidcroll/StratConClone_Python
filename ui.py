"""Pygame UI for Strategic Conquest 3.01."""

import os
import pygame
from constants import (
    MAP_WIDTH, MAP_HEIGHT, CELL_SIZE, VIEWPORT_WIDTH, VIEWPORT_HEIGHT,
    SEA, LAND, NEUTRAL, PLAYER_1, PLAYER_2,
    UNIT_TYPES, NUM_UNIT_TYPES, get_unit_type,
    STATE_PLAYING, STATE_GAME_OVER, STATE_SETUP,
    UNIT_TANK, UNIT_FIGHTER, UNIT_BOMBER, UNIT_TRANSPORT,
    UNIT_DESTROYER, UNIT_SUBMARINE, UNIT_CARRIER, UNIT_BATTLESHIP
)

# Colors
COLOR_SEA = (40, 80, 160)
COLOR_LAND = (60, 140, 60)
COLOR_FOG = (20, 20, 30)
COLOR_GRID = (30, 30, 40)
COLOR_UI_BG = (40, 40, 50)
COLOR_UI_FG = (220, 220, 220)
COLOR_HIGHLIGHT = (255, 255, 0)
COLOR_SELECTED = (0, 255, 255)
COLOR_MESSAGE_BG = (30, 30, 40)
COLOR_NEUTRAL = (128, 128, 128)
COLOR_P1 = (100, 149, 237)
COLOR_P2 = (220, 80, 80)

SPRITE_DIR = os.path.join(os.path.dirname(__file__), "sprites")


class GameUI:
    """Pygame-based user interface."""

    def __init__(self, game):
        pygame.init()
        self.game = game

        # Calculate window size
        self.map_width_px = VIEWPORT_WIDTH * CELL_SIZE
        self.map_height_px = VIEWPORT_HEIGHT * CELL_SIZE
        self.sidebar_width = 280
        self.message_height = 140

        self.window_width = self.map_width_px + self.sidebar_width
        self.window_height = self.map_height_px + self.message_height

        self.screen = pygame.display.set_mode(
            (self.window_width, self.window_height),
            pygame.FULLSCREEN | pygame.SCALED
        )
        pygame.display.set_caption("Strategic Conquest 3.01")
        pygame.mouse.set_visible(True)

        self.font_small = pygame.font.Font(None, 20)
        self.font_medium = pygame.font.Font(None, 24)
        self.font_large = pygame.font.Font(None, 32)

        # Load sprites
        self.sprites = {}
        self._load_sprites()

        # UI state
        self.selected_unit = None
        self.selected_city = None
        self.current_player_id = game.human_player_id
        self.game_message = "Welcome, General! Select a unit to move."
        self.show_help = False
        self.game_over = False

        # Viewport offset (which cell is top-left)
        self.viewport_x = 0
        self.viewport_y = 0

        # Center viewport on player's starting city
        self._center_on_player()

        self.clock = pygame.time.Clock()
        self.running = True
        self.fullscreen = True

        # Production button rectangles, populated during _draw_sidebar
        self.production_buttons = []

        # Mouse position on map (cell coordinates), None if outside map
        self.mouse_map_cell = None

        # Prevent consecutive auto-end turns (reset on player interaction)
        self.auto_ended = False

    def _load_sprites(self):
        """Load all sprite images."""
        sprite_names = ["sea", "land", "city0", "city1", "city2"]
        for ut in UNIT_TYPES:
            sprite_names.append(f"{ut.sprite_name}1")
            sprite_names.append(f"{ut.sprite_name}2")

        for name in sprite_names:
            path = os.path.join(SPRITE_DIR, f"{name}.png")
            if os.path.exists(path):
                img = pygame.image.load(path)
                self.sprites[name] = pygame.transform.scale(img, (CELL_SIZE, CELL_SIZE))
            else:
                # Fallback: create a colored square
                surf = pygame.Surface((CELL_SIZE, CELL_SIZE))
                surf.fill((100, 100, 100))
                self.sprites[name] = surf

    def _toggle_fullscreen(self):
        """Toggle between fullscreen and windowed mode."""
        self.fullscreen = not self.fullscreen
        flags = pygame.FULLSCREEN | pygame.SCALED if self.fullscreen else 0
        self.screen = pygame.display.set_mode(
            (self.window_width, self.window_height), flags
        )
        pygame.mouse.set_visible(True)

    def _center_on_player(self):
        """Center viewport on the human player's first city."""
        cities = self.game.city_list.get_player_cities(self.game.human_player_id)
        if cities:
            city = cities[0]
            self.viewport_x = max(0, min(city.x - VIEWPORT_WIDTH // 2, MAP_WIDTH - VIEWPORT_WIDTH))
            self.viewport_y = max(0, min(city.y - VIEWPORT_HEIGHT // 2, MAP_HEIGHT - VIEWPORT_HEIGHT))

    def run(self):
        """Main UI loop."""
        while self.running:
            self._handle_events()
            self._update()
            self._draw()
            self.clock.tick(30)

        pygame.quit()

    def _handle_events(self):
        """Handle pygame events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                self.auto_ended = False  # Reset on player interaction
                self._handle_key(event.key, event.mod)

            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.auto_ended = False  # Reset on player interaction
                if event.button == 1:  # Left click
                    self._handle_click(event.pos, False)
                elif event.button == 3:  # Right click
                    self._handle_click(event.pos, True)

            elif event.type == pygame.MOUSEMOTION:
                self._update_mouse_map_cell(event.pos)
                if event.buttons[0]:  # Left button dragged
                    self._handle_drag(event.pos)

    def _handle_key(self, key, mod):
        """Handle keyboard input."""
        if key == pygame.K_ESCAPE:
            if self.selected_unit:
                self.selected_unit = None
            else:
                self.running = False

        elif key == pygame.K_h or key == pygame.K_F1:
            self.show_help = not self.show_help

        elif key == pygame.K_F11:
            self._toggle_fullscreen()

        elif key == pygame.K_n:
            # Skip selected unit
            if self.selected_unit:
                self.game.skip_unit(self.selected_unit)
                self.selected_unit = None
                self._select_next_unit()

        elif key == pygame.K_s:
            # Sleep selected unit
            if self.selected_unit:
                self.game.sleep_unit(self.selected_unit)
                self.selected_unit = None
                self._select_next_unit()

        elif key == pygame.K_w:
            # Wake units at cursor - for now, wake all player units
            for u in self.game.unit_list.get_player_units(self.game.human_player_id):
                if u.is_asleep():
                    self.game.wake_unit(u)
            self.game_message = "All units woken."

        elif key == pygame.K_TAB:
            # Select next unit with moves
            self._select_next_unit()

        elif key == pygame.K_e:
            # End turn
            self._end_turn()

        elif key == pygame.K_c:
            # Center on selected unit
            if self.selected_unit:
                self.viewport_x = max(0, min(self.selected_unit.x - VIEWPORT_WIDTH // 2,
                                              MAP_WIDTH - VIEWPORT_WIDTH))
                self.viewport_y = max(0, min(self.selected_unit.y - VIEWPORT_HEIGHT // 2,
                                              MAP_HEIGHT - VIEWPORT_HEIGHT))

        elif key == pygame.K_UP:
            self.viewport_y = max(0, self.viewport_y - 1)
        elif key == pygame.K_DOWN:
            self.viewport_y = min(MAP_HEIGHT - VIEWPORT_HEIGHT, self.viewport_y + 1)
        elif key == pygame.K_LEFT:
            self.viewport_x = max(0, self.viewport_x - 1)
        elif key == pygame.K_RIGHT:
            self.viewport_x = min(MAP_WIDTH - VIEWPORT_WIDTH, self.viewport_x + 1)

    def _handle_click(self, pos, right_click):
        """Handle mouse click."""
        mx, my = pos

        # Check if click is in map area
        if mx < self.map_width_px and my < self.map_height_px:
            # Convert to cell coordinates
            cell_x = self.viewport_x + mx // CELL_SIZE
            cell_y = self.viewport_y + my // CELL_SIZE

            if cell_x >= MAP_WIDTH or cell_y >= MAP_HEIGHT:
                return

            if right_click:
                # Right click - move, disembark, or ranged attack
                if self.selected_unit:
                    # Check for ranged attack (artillery with range > 1)
                    attack_range = self.selected_unit.type.attack_range
                    dist = max(abs(cell_x - self.selected_unit.x),
                               abs(cell_y - self.selected_unit.y))
                    if attack_range > 1 and 0 < dist <= attack_range:
                        # Check for enemy unit at target
                        enemy_units = self.game.unit_list.get_enemy_units_at(
                            self.selected_unit.player_id, cell_x, cell_y
                        )
                        if enemy_units and self.selected_unit.attacks_left > 0:
                            target = enemy_units[0]
                            result = self.game.combat.attack_unit(
                                self.selected_unit, target, self.game
                            )
                            self.game_message = result['message']
                            return

                    # Check if selected unit is a transport with tank cargo
                    # and the target is an adjacent land cell - if so, disembark
                    if (self.selected_unit.has_cargo()
                            and max(abs(cell_x - self.selected_unit.x),
                                    abs(cell_y - self.selected_unit.y)) == 1):
                        disembarked = self.game.disembark_cargo(
                            self.selected_unit, cell_x, cell_y
                        )
                        if disembarked:
                            self.game_message = f"{disembarked.type.name} disembarked at ({cell_x},{cell_y})"
                            return
                    # Normal move order (fighters on carriers just fly away)
                    if self.selected_unit.moves_left > 0:
                        self.selected_unit.move_to_x = cell_x
                        self.selected_unit.move_to_y = cell_y
                        self.game_message = f"Moving {self.selected_unit.type.name} to ({cell_x},{cell_y})"
            else:
                # Left click - select unit or city
                self._select_at(cell_x, cell_y)

        # Check if click is in sidebar (city production)
        elif mx >= self.map_width_px and my < self.map_height_px:
            self._handle_sidebar_click(mx - self.map_width_px, my)

    def _update_mouse_map_cell(self, pos):
        """Update the tracked mouse cell position."""
        mx, my = pos
        if mx < self.map_width_px and my < self.map_height_px:
            cell_x = self.viewport_x + mx // CELL_SIZE
            cell_y = self.viewport_y + my // CELL_SIZE
            if cell_x < MAP_WIDTH and cell_y < MAP_HEIGHT:
                self.mouse_map_cell = (cell_x, cell_y)
                return
        self.mouse_map_cell = None

    def _handle_drag(self, pos):
        """Handle mouse drag for movement."""
        mx, my = pos
        if mx < self.map_width_px and my < self.map_height_px:
            cell_x = self.viewport_x + mx // CELL_SIZE
            cell_y = self.viewport_y + my // CELL_SIZE
            if self.selected_unit and self.selected_unit.moves_left > 0:
                self.selected_unit.move_to_x = cell_x
                self.selected_unit.move_to_y = cell_y

    def _handle_sidebar_click(self, sx, sy):
        """Handle clicks in the sidebar (city production selection)."""
        if not self.selected_city or self.selected_city.player_id != self.game.human_player_id:
            return

        # Convert to absolute screen coordinates
        abs_x = self.map_width_px + sx
        abs_y = sy

        for rect, idx, can_build in self.production_buttons:
            if rect.collidepoint(abs_x, abs_y):
                ut = UNIT_TYPES[idx]
                if not can_build:
                    self.game_message = f"{ut.name} can only be built at port cities!"
                    return
                self.game.set_city_production(self.selected_city, idx)
                self.game_message = f"{self.selected_city.get_production_name()} production set."
                return

    def _select_at(self, cell_x, cell_y):
        """Select a unit or city at the given position.

        When a unit is on a city, both the unit info and the city
        production menu are shown simultaneously.
        """
        player_id = self.game.human_player_id

        # Check for player units first
        units = self.game.unit_list.get_player_units_at(player_id, cell_x, cell_y)
        # Include cargo fighters (they can take off from carriers)
        # but exclude cargo tanks (they disembark via transport right-click)
        visible_units = [u for u in units if not u.is_cargo() or u.is_fighter()]

        # Check for city at this position
        city = self.game.city_list.get_city_at(cell_x, cell_y)

        if visible_units:
            # Cycle through units if multiple on same cell
            if self.selected_unit and self.selected_unit in visible_units:
                idx = visible_units.index(self.selected_unit)
                self.selected_unit = visible_units[(idx + 1) % len(visible_units)]
            else:
                self.selected_unit = visible_units[0]
            # Also select the city if the unit is on one
            self.selected_city = city
            self.game_message = self.selected_unit.get_display_info()
            return

        if city:
            self.selected_city = city
            self.selected_unit = None
            prod = city.get_production_name()
            days = city.production_days_left
            self.game_message = f"{city.get_status_string()} city at ({cell_x},{cell_y}) - Producing: {prod} ({days}d)"
            return

        # Check for visible enemy units
        enemy_units = self.game.get_visible_enemy_units(player_id)
        for u in enemy_units:
            if u.x == cell_x and u.y == cell_y:
                self.game_message = f"Enemy {u.get_display_info()}"
                return

        # Nothing selectable - deselect
        self.selected_unit = None
        self.selected_city = None
        terrain = "Land" if self.game.map.is_land(cell_x, cell_y) else "Sea"
        self.game_message = f"{terrain} at ({cell_x},{cell_y})"

    def _select_next_unit(self):
        """Select the next unit with moves left."""
        player_id = self.game.human_player_id
        units = self.game.get_player_units_with_moves(player_id)
        if units:
            if self.selected_unit and self.selected_unit in units:
                idx = units.index(self.selected_unit)
                self.selected_unit = units[(idx + 1) % len(units)]
            else:
                self.selected_unit = units[0]
            # Center on the unit
            self.viewport_x = max(0, min(self.selected_unit.x - VIEWPORT_WIDTH // 2,
                                          MAP_WIDTH - VIEWPORT_WIDTH))
            self.viewport_y = max(0, min(self.selected_unit.y - VIEWPORT_HEIGHT // 2,
                                          MAP_HEIGHT - VIEWPORT_HEIGHT))
            # Also select city if unit is on one
            self.selected_city = self.game.city_list.get_city_at(self.selected_unit.x, self.selected_unit.y)
            self.game_message = self.selected_unit.get_display_info()
        else:
            self.selected_unit = None
            self.selected_city = None
            self.game_message = "No units with moves left."

    def _end_turn(self):
        """End the human player's turn and process AI turns."""
        player_id = self.game.human_player_id

        # Skip all remaining units
        for unit in self.game.get_player_units_with_moves(player_id):
            self.game.skip_unit(unit)

        self.selected_unit = None

        # Process AI turn
        enemy_id = PLAYER_2 if player_id == PLAYER_1 else PLAYER_1
        if self.game.players[enemy_id].is_ai:
            self.game_message = "Enemy is moving..."
            self._draw()
            pygame.display.flip()
            self.game.process_ai_turn(enemy_id)

        # Advance day
        self.game._next_day()
        self.game_message = f"Day {self.game.day_number} begins."

        # Check game over
        if self.game.state == STATE_GAME_OVER:
            self.game_over = True
            winner = self.game.winner
            if winner == player_id:
                self.game_message = "VICTORY! You have conquered the enemy!"
            else:
                self.game_message = "DEFEAT! Your forces have been overwhelmed."

        # Select first unit with moves
        self._select_next_unit()

    def _update(self):
        """Update game state (process unit movements)."""
        if self.game.state != STATE_PLAYING:
            return

        player_id = self.game.human_player_id

        # Process movement for units with move orders
        for unit in self.game.unit_list.get_player_units(player_id):
            if not unit.is_alive() or unit.is_asleep():
                continue
            # Skip cargo units except fighters (which can take off from carriers)
            if unit.is_cargo() and not unit.is_fighter():
                continue

            if unit.move_to_x >= 0 and unit.move_to_y >= 0 and unit.moves_left > 0:
                moved = self.game.move_unit(unit, unit.move_to_x, unit.move_to_y)
                if not moved or (unit.x == unit.move_to_x and unit.y == unit.move_to_y):
                    unit.move_to_x = -1
                    unit.move_to_y = -1

                # Update message if this is the selected unit
                if unit is self.selected_unit:
                    if unit.is_alive():
                        self.game_message = unit.get_display_info()
                        # Update selected_city based on unit's new position
                        self.selected_city = self.game.city_list.get_city_at(unit.x, unit.y)
                    else:
                        self.selected_unit = None
                        self.selected_city = None
                        self.game_message = "Unit destroyed!"

        # Auto-advance: if selected unit has no moves left, select next unit
        if (self.selected_unit is not None
                and self.selected_unit.moves_left <= 0
                and self.selected_unit.is_alive()
                and self.game.state == STATE_PLAYING):
            remaining = self.game.get_player_units_with_moves(player_id)
            if remaining:
                self._select_next_unit()

        # Check game over
        if self.game.state == STATE_GAME_OVER and not self.game_over:
            self.game_over = True
            return

        # Auto-end turn when all units are sleeping or have no moves left.
        # Use auto_ended flag to prevent infinite loops when all units stay asleep.
        if (self.game.state == STATE_PLAYING and not self.game_over
                and not self.auto_ended):
            all_units = self.game.unit_list.get_player_units(player_id)
            active_units = [u for u in all_units
                            if u.is_alive() and not u.is_cargo()]
            if active_units:
                units_with_moves = self.game.get_player_units_with_moves(player_id)
                # Auto-end if no units have moves (all asleep or all moved)
                if not units_with_moves:
                    self.auto_ended = True
                    self.game_message = "All units done. Ending turn automatically..."
                    self._end_turn()

    def _draw(self):
        """Draw the game."""
        self.screen.fill(COLOR_UI_BG)

        self._draw_map()
        self._draw_sidebar()
        self._draw_message_area()

        if self.show_help:
            self._draw_help()

        if self.game_over:
            self._draw_game_over()

        pygame.display.flip()

    def _draw_map(self):
        """Draw the map viewport."""
        player = self.game.players[self.game.human_player_id]

        for screen_x in range(VIEWPORT_WIDTH):
            for screen_y in range(VIEWPORT_HEIGHT):
                map_x = self.viewport_x + screen_x
                map_y = self.viewport_y + screen_y

                if map_x >= MAP_WIDTH or map_y >= MAP_HEIGHT:
                    continue

                px = screen_x * CELL_SIZE
                py = screen_y * CELL_SIZE

                # Check fog of war
                if player.is_fogged(map_x, map_y):
                    self.screen.fill(COLOR_FOG, (px, py, CELL_SIZE, CELL_SIZE))
                    continue

                # Draw terrain
                if self.game.map.is_sea(map_x, map_y):
                    self.screen.blit(self.sprites["sea"], (px, py))
                else:
                    self.screen.blit(self.sprites["land"], (px, py))

                # Draw city
                city = self.game.city_list.get_city_at(map_x, map_y)
                if city:
                    sprite_name = city.get_sprite_name().replace(".png", "")
                    self.screen.blit(self.sprites[sprite_name], (px, py))
                    # Draw production days left
                    if city.player_id == self.game.human_player_id and city.production_days_left > 0:
                        text = self.font_small.render(str(city.production_days_left), True, (255, 255, 255))
                        self.screen.blit(text, (px + 2, py + 2))

                # Draw units
                units = self.game.unit_list.get_visible_units_at(map_x, map_y)
                enemy_visible = self.game.get_visible_enemy_units(self.game.human_player_id)
                enemy_at = [u for u in enemy_visible if u.x == map_x and u.y == map_y]

                all_units = units + enemy_at
                if all_units:
                    # Draw the first unit (or selected unit if here)
                    draw_unit = all_units[0]
                    if self.selected_unit and self.selected_unit in all_units:
                        draw_unit = self.selected_unit

                    sprite_name = draw_unit.get_sprite_name().replace(".png", "")
                    if sprite_name in self.sprites:
                        self.screen.blit(self.sprites[sprite_name], (px, py))

                    # Draw unit strength
                    text = self.font_small.render(str(draw_unit.strength), True, (255, 255, 255))
                    self.screen.blit(text, (px + 2, py + CELL_SIZE - 16))

                    # Draw stack count
                    if len(all_units) > 1:
                        text = self.font_small.render(str(len(all_units)), True, (255, 255, 0))
                        self.screen.blit(text, (px + CELL_SIZE - 14, py + 2))

                    # Draw sleep indicator
                    if draw_unit.is_asleep():
                        text = self.font_small.render("z", True, (150, 150, 255))
                        self.screen.blit(text, (px + CELL_SIZE - 12, py + CELL_SIZE - 16))

                    # Draw cargo count for transports/carriers
                    if draw_unit.has_cargo():
                        text = self.font_small.render(str(draw_unit.cargo_count()), True, (0, 255, 0))
                        self.screen.blit(text, (px + 2, py + 2))

                    # Draw city outline behind unit (so you can see if unit is on a city)
                    if city:
                        if city.player_id == PLAYER_1:
                            city_color = COLOR_P1
                        elif city.player_id == PLAYER_2:
                            city_color = COLOR_P2
                        else:
                            city_color = COLOR_NEUTRAL
                        # Draw a thick border in the city owner's color
                        pygame.draw.rect(self.screen, city_color, (px + 1, py + 1, CELL_SIZE - 2, CELL_SIZE - 2), 3)

                    # Draw red triangle for player units with moves left
                    if (draw_unit.player_id == self.game.human_player_id
                            and draw_unit.moves_left > 0
                            and not draw_unit.is_asleep()):
                        tri_x = px + CELL_SIZE - 10
                        tri_y = py + CELL_SIZE - 10
                        pygame.draw.polygon(self.screen, (255, 50, 50), [
                            (tri_x, tri_y),
                            (tri_x + 8, tri_y),
                            (tri_x, tri_y - 8)
                        ])

                # Highlight selected unit
                if self.selected_unit and self.selected_unit.x == map_x and self.selected_unit.y == map_y:
                    pygame.draw.rect(self.screen, COLOR_SELECTED, (px, py, CELL_SIZE, CELL_SIZE), 2)

                # Highlight selected city
                if self.selected_city and self.selected_city.x == map_x and self.selected_city.y == map_y:
                    pygame.draw.rect(self.screen, COLOR_HIGHLIGHT, (px, py, CELL_SIZE, CELL_SIZE), 2)

                # Draw move destination marker
                if self.selected_unit and self.selected_unit.move_to_x == map_x and self.selected_unit.move_to_y == map_y:
                    pygame.draw.rect(self.screen, COLOR_HIGHLIGHT, (px + 8, py + 8, CELL_SIZE - 16, CELL_SIZE - 16), 2)

        # Draw grid lines
        for x in range(VIEWPORT_WIDTH + 1):
            pygame.draw.line(self.screen, COLOR_GRID, (x * CELL_SIZE, 0), (x * CELL_SIZE, self.map_height_px))
        for y in range(VIEWPORT_HEIGHT + 1):
            pygame.draw.line(self.screen, COLOR_GRID, (0, y * CELL_SIZE), (self.map_width_px, y * CELL_SIZE))

        # Draw distance indicator from selected unit to mouse hover cell
        if self.selected_unit and self.mouse_map_cell:
            mx_cell, my_cell = self.mouse_map_cell
            dist = self.selected_unit.distance_to(mx_cell, my_cell)
            # Only show if hovering over a different cell
            if (mx_cell, my_cell) != (self.selected_unit.x, self.selected_unit.y):
                hover_px = (mx_cell - self.viewport_x) * CELL_SIZE
                hover_py = (my_cell - self.viewport_y) * CELL_SIZE
                if 0 <= hover_px < self.map_width_px and 0 <= hover_py < self.map_height_px:
                    # Draw distance text with background for readability
                    dist_text = self.font_small.render(str(dist), True, (255, 255, 0))
                    text_rect = dist_text.get_rect(center=(hover_px + CELL_SIZE // 2, hover_py + CELL_SIZE // 2))
                    bg_rect = text_rect.inflate(8, 4)
                    pygame.draw.rect(self.screen, (0, 0, 0), bg_rect)
                    pygame.draw.rect(self.screen, (255, 255, 0), bg_rect, 1)
                    self.screen.blit(dist_text, text_rect)

    def _draw_sidebar(self):
        """Draw the sidebar with game information."""
        sx = self.map_width_px
        self.production_buttons = []
        pygame.draw.rect(self.screen, COLOR_UI_BG, (sx, 0, self.sidebar_width, self.map_height_px))
        pygame.draw.line(self.screen, COLOR_GRID, (sx, 0), (sx, self.map_height_px), 2)

        y = 10

        # Day and player info
        text = self.font_large.render(f"Day {self.game.day_number}", True, COLOR_UI_FG)
        self.screen.blit(text, (sx + 10, y))
        y += 35

        player = self.game.players[self.game.human_player_id]
        text = self.font_medium.render(f"Player {self.game.human_player_id}", True, COLOR_P1 if self.game.human_player_id == 1 else COLOR_P2)
        self.screen.blit(text, (sx + 10, y))
        y += 30

        # Unit counts
        text = self.font_medium.render("Forces:", True, COLOR_UI_FG)
        self.screen.blit(text, (sx + 10, y))
        y += 25

        for ut in UNIT_TYPES:
            count = player.get_unit_count(ut.type_id)
            text = self.font_small.render(f"  {ut.name}: {count}", True, COLOR_UI_FG)
            self.screen.blit(text, (sx + 10, y))
            y += 20

        y += 10

        # City counts
        my_cities = self.game.city_list.count_player_cities(self.game.human_player_id)
        text = self.font_medium.render(f"Cities: {my_cities}", True, COLOR_UI_FG)
        self.screen.blit(text, (sx + 10, y))
        y += 30

        # Selected unit info
        if self.selected_unit:
            pygame.draw.rect(self.screen, (50, 50, 60), (sx + 5, y - 5, self.sidebar_width - 10, 100))
            text = self.font_medium.render("Selected Unit:", True, COLOR_SELECTED)
            self.screen.blit(text, (sx + 10, y))
            y += 25

            u = self.selected_unit
            lines = [
                f"{u.type.name} (P{u.player_id})",
                f"Strength: {u.strength}/{u.type.strength}",
                f"Moves: {u.moves_left}/{u.type.moves_per_turn}",
            ]
            if u.can_fly():
                lines.append(f"Fuel: {u.fuel}/{u.type.max_fuel}")
            lines.append(f"Attacks: {u.attacks_left}/2")
            lines.append(f"Pos: ({u.x},{u.y})")

            for line in lines:
                text = self.font_small.render(line, True, COLOR_UI_FG)
                self.screen.blit(text, (sx + 10, y))
                y += 18

            y += 10

        # Selected city info
        if self.selected_city:
            pygame.draw.rect(self.screen, (50, 50, 60), (sx + 5, y - 5, self.sidebar_width - 10, 200))
            text = self.font_medium.render("Selected City:", True, COLOR_HIGHLIGHT)
            self.screen.blit(text, (sx + 10, y))
            y += 25

            c = self.selected_city
            text = self.font_small.render(f"{c.get_status_string()} at ({c.x},{c.y})", True, COLOR_UI_FG)
            self.screen.blit(text, (sx + 10, y))
            y += 20

            if c.player_id == self.game.human_player_id:
                text = self.font_small.render(f"Producing: {c.get_production_name()}", True, COLOR_UI_FG)
                self.screen.blit(text, (sx + 10, y))
                y += 18
                text = self.font_small.render(f"Days left: {c.production_days_left}", True, COLOR_UI_FG)
                self.screen.blit(text, (sx + 10, y))
                y += 25

                text = self.font_small.render("Change production:", True, COLOR_UI_FG)
                self.screen.blit(text, (sx + 10, y))
                y += 20

                is_port = self.game.city_list.is_port_city(c, self.game.map)
                self.production_buttons = []
                for idx, ut in enumerate(UNIT_TYPES):
                    can_build = not ut.is_sea_vessel or is_port
                    color = COLOR_UI_FG if can_build else (80, 80, 80)
                    prefix = "> " if c.production_type_id == ut.type_id else "  "
                    text = self.font_small.render(f"{prefix}{ut.name} ({ut.days_to_produce}d)", True, color)
                    self.screen.blit(text, (sx + 10, y))
                    btn_rect = pygame.Rect(sx + 5, y - 2, self.sidebar_width - 10, 22)
                    self.production_buttons.append((btn_rect, idx, can_build))
                    y += 22



    def _draw_message_area(self):
        """Draw the message area at the bottom."""
        my = self.map_height_px
        pygame.draw.rect(self.screen, COLOR_MESSAGE_BG, (0, my, self.window_width, self.message_height))
        pygame.draw.line(self.screen, COLOR_GRID, (0, my), (self.window_width, my), 2)

        # Current message
        text = self.font_medium.render(self.game_message, True, COLOR_UI_FG)
        self.screen.blit(text, (10, my + 8))

        # Recent log messages
        y = my + 36
        for msg in self.game.message_log[-2:]:
            text = self.font_small.render(msg, True, (140, 140, 140))
            self.screen.blit(text, (10, y))
            y += 18

        # Controls reference at the very bottom
        controls_y = my + self.message_height - 40
        pygame.draw.line(self.screen, COLOR_GRID, (0, controls_y - 4), (self.window_width, controls_y - 4), 1)
        line1 = "L-click: Select  R-click: Move  TAB: Next unit  E: End turn  Arrows: Scroll  H: Help"
        line2 = "N: Skip  S: Sleep  W: Wake all  C: Center  ESC: Deselect/Quit"
        text = self.font_small.render(line1, True, (120, 120, 130))
        self.screen.blit(text, (10, controls_y))
        text = self.font_small.render(line2, True, (120, 120, 130))
        self.screen.blit(text, (10, controls_y + 18))

    def _draw_help(self):
        """Draw the help overlay."""
        overlay = pygame.Surface((self.window_width, self.window_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))

        lines = [
            "STRATEGIC CONQUEST 3.01 - Help",
            "",
            "Objective: Capture all enemy cities to win!",
            "",
            "Units:",
            "  Tank (4d) - Captures cities, moves on land, 1 move/turn",
            "  Fighter (6d) - Fast reconnaissance, 20 moves, fuel 20",
            "  Bomber (25d) - One-shot bombing attack, blast grows over time",
            "  Transport (8d) - Carries 6 tanks across sea",
            "  Destroyer (8d) - Fast ship, 4 moves, hunts submarines",
            "  Submarine (8d) - Stealthy, attacks ships, hidden from non-destroyers",
            "  Carrier (10d) - Carries fighters, high strength (12)",
            "  Battleship (20d) - Most powerful ship, strength 18",
            "",
            "Combat:",
            "  - Move onto enemy unit to attack (max 2 attacks/turn)",
            "  - Move tank onto enemy/neutral city to capture (50% success)",
            "  - Success chance based on strength difference",
            "  - Bombers destroy everything in blast radius",
            "",
            "Tips:",
            "  - Build fighters first to explore",
            "  - Use transports to invade other islands",
            "  - Cities refuel aircraft and repair ships",
            "  - Watch your fuel! Aircraft crash when fuel runs out",
            "",
            "Press H or F1 to close help",
        ]

        y = 30
        for line in lines:
            if line.startswith("STRATEGIC"):
                text = self.font_large.render(line, True, COLOR_HIGHLIGHT)
            elif line.startswith("Units:") or line.startswith("Combat:") or line.startswith("Tips:") or line.startswith("Objective:"):
                text = self.font_medium.render(line, True, COLOR_SELECTED)
            else:
                text = self.font_small.render(line, True, COLOR_UI_FG)
            self.screen.blit(text, (40, y))
            y += 22

    def _draw_game_over(self):
        """Draw the game over overlay."""
        overlay = pygame.Surface((self.window_width, self.window_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        winner = self.game.winner
        human = self.game.human_player_id

        if winner == human:
            text = self.font_large.render("VICTORY!", True, (0, 255, 0))
            subtext = "You have conquered the world!"
        else:
            text = self.font_large.render("DEFEAT", True, (255, 0, 0))
            subtext = "Your empire has fallen."

        text_rect = text.get_rect(center=(self.window_width // 2, self.window_height // 2 - 30))
        self.screen.blit(text, text_rect)

        subtext_surf = self.font_medium.render(subtext, True, COLOR_UI_FG)
        subtext_rect = subtext_surf.get_rect(center=(self.window_width // 2, self.window_height // 2 + 20))
        self.screen.blit(subtext_surf, subtext_rect)

        continue_surf = self.font_small.render("Press ESC to quit", True, (150, 150, 150))
        continue_rect = continue_surf.get_rect(center=(self.window_width // 2, self.window_height // 2 + 60))
        self.screen.blit(continue_surf, continue_rect)
