"""Fitness history line graph panel."""
import pygame
from utils.fonts import get_font
from utils.colors import PANEL_BG, PANEL_BORDER, HUD_ACCENT, HUD_TEXT


class StatsPanel:
    """Draws a fitness history line graph."""

    def __init__(self, rect):
        self.rect = rect
        self.font = None
        self.small_font = None

    def _ensure_fonts(self):
        if self.font is None:
            self.font = get_font(11, monospace=True)
            self.small_font = get_font(9, monospace=True)

    def render(self, surface, gen_best_fitnesses, gen_avg_fitnesses, all_time_best):
        """Draw the fitness history graph."""
        self._ensure_fonts()

        panel = pygame.Surface((self.rect.width, self.rect.height))
        panel.fill(PANEL_BG)
        pygame.draw.rect(panel, PANEL_BORDER, (0, 0, self.rect.width, self.rect.height), 1)

        # Title
        title = self.font.render("FITNESS HISTORY", True, HUD_TEXT)
        panel.blit(title, (10, 5))

        margin_left = 45
        margin_right = 15
        margin_top = 25
        margin_bottom = 25
        graph_w = self.rect.width - margin_left - margin_right
        graph_h = self.rect.height - margin_top - margin_bottom

        if graph_w <= 0 or graph_h <= 0:
            surface.blit(panel, self.rect.topleft)
            return

        # Determine data window (last 60 generations)
        max_gens = 60
        best_data = gen_best_fitnesses[-max_gens:]
        avg_data = gen_avg_fitnesses[-max_gens:]

        if not best_data:
            no_data = self.small_font.render("No data yet", True, (80, 80, 80))
            panel.blit(no_data, (self.rect.width // 2 - 30, self.rect.height // 2))
            surface.blit(panel, self.rect.topleft)
            return

        # Y range
        max_y = max(max(best_data), all_time_best, 1)
        min_y = 0

        # Draw grid lines
        for i in range(5):
            frac = i / 4.0
            gy = margin_top + graph_h - int(frac * graph_h)
            pygame.draw.line(panel, (30, 30, 30),
                             (margin_left, gy),
                             (margin_left + graph_w, gy), 1)
            val_text = self.small_font.render(f"{int(frac * max_y)}", True, (60, 60, 60))
            panel.blit(val_text, (2, gy - 5))

        # All-time best horizontal line
        if all_time_best > 0 and max_y > 0:
            atb_frac = all_time_best / max_y
            atb_y = margin_top + graph_h - int(atb_frac * graph_h)
            for dx in range(0, graph_w, 8):
                pygame.draw.line(panel, (78, 205, 196),
                                 (margin_left + dx, atb_y),
                                 (margin_left + min(dx + 4, graph_w), atb_y), 1)

        # Helper to get screen position from data index and value
        def data_to_screen(idx, val):
            x = margin_left + int((idx / max(1, len(best_data) - 1)) * graph_w)
            y_frac = val / max_y if max_y > 0 else 0
            y = margin_top + graph_h - int(y_frac * graph_h)
            return (x, y)

        # Draw average fitness line (dashed gray)
        if len(avg_data) >= 2:
            for i in range(len(avg_data) - 1):
                p1 = data_to_screen(i, avg_data[i])
                p2 = data_to_screen(i + 1, avg_data[i + 1])
                if i % 2 == 0:
                    pygame.draw.line(panel, (80, 80, 80), p1, p2, 1)

        # Draw best fitness line (solid amber)
        if len(best_data) >= 2:
            points = [data_to_screen(i, best_data[i]) for i in range(len(best_data))]
            
            # Fill area
            fill_points = points.copy()
            fill_points.append((points[-1][0], margin_top + graph_h))
            fill_points.append((points[0][0], margin_top + graph_h))
            
            fill_surface = pygame.Surface((self.rect.width, self.rect.height), pygame.SRCALPHA)
            poly_color = (HUD_ACCENT[0], HUD_ACCENT[1], HUD_ACCENT[2], int(255 * 0.08))
            pygame.draw.polygon(fill_surface, poly_color, fill_points)
            panel.blit(fill_surface, (0, 0))
            
            # Line
            pygame.draw.lines(panel, HUD_ACCENT, False, points, 2)

        # Current gen dot
        if best_data:
            last_best = data_to_screen(len(best_data) - 1, best_data[-1])
            pygame.draw.circle(panel, HUD_ACCENT, last_best, 4)
        if avg_data:
            last_avg = data_to_screen(len(avg_data) - 1, avg_data[-1])
            pygame.draw.circle(panel, (120, 120, 120), last_avg, 3)

        # Labels at right edge
        if best_data:
            best_label = self.small_font.render(f"Best: {best_data[-1]:.0f}", True, HUD_ACCENT)
            panel.blit(best_label, (self.rect.width - best_label.get_width() - 5, 5))
        if avg_data:
            avg_label = self.small_font.render(f"Avg: {avg_data[-1]:.0f}", True, (120, 120, 120))
            panel.blit(avg_label, (self.rect.width - avg_label.get_width() - 5, 16))

        surface.blit(panel, self.rect.topleft)
