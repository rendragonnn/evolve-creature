"""HUD overlay: generation, alive, best distance, fps, speed, controls."""
import pygame
from utils.fonts import get_font
from utils.colors import HUD_TEXT, HUD_ACCENT


class HUD:
    """Heads-up display overlay on the main simulation panel."""

    def __init__(self):
        self.font = None
        self.small_font = None

    def _ensure_fonts(self):
        if self.font is None:
            self.font = get_font(13, monospace=True)
            self.small_font = get_font(11, monospace=True)

    def render(self, surface, generation, alive, total, best_dist,
               all_time_best, species_count, speed_mult, fps, paused=False):
        """Draw the HUD overlay on the given surface."""
        self._ensure_fonts()

        x, y = 15, 15
        line_height = 24

        lines = [
            ("GENERATION", f"{generation:03d}"),
            ("ALIVE", f"{alive} / {total}"),
            ("BEST DIST", f"{best_dist:.0f} px"),
            ("ALL-TIME", f"{all_time_best:.0f} px"),
            ("SPECIES", f"{species_count}"),
            ("FPS", f"{fps:.0f}"),
        ]

        card_w = 220
        card_h = line_height * (len(lines) + 1) + 20

        # Background #0A0F0A 85% opacity (alpha=216)
        bg_surf = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
        pygame.draw.rect(bg_surf, (10, 15, 10, 216), (0, 0, card_w, card_h), border_top_right_radius=8, border_bottom_right_radius=8)
        
        # Left border 2px #00E5A0
        pygame.draw.rect(bg_surf, (0, 229, 160, 255), (0, 0, 2, card_h))
        surface.blit(bg_surf, (x - 10, y - 10))

        label_color = (74, 106, 90) # #4A6A5A
        value_color = (0, 229, 160) # #00E5A0
        sep_color = (26, 42, 26)    # #1A2A1A

        dy = y
        for i, (label, value) in enumerate(lines):
            label_surf = self.font.render(label, True, label_color)
            value_surf = self.font.render(value, True, value_color)
            surface.blit(label_surf, (x, dy))
            surface.blit(value_surf, (x + card_w - value_surf.get_width() - 20, dy))
            dy += line_height
            
            # Thin separator #1A2A1A between rows
            pygame.draw.line(surface, sep_color, (x, dy - 2), (x + card_w - 20, dy - 2), 1)

        # Speed line with pills
        label_surf = self.font.render("SPEED", True, label_color)
        surface.blit(label_surf, (x, dy))
        
        pill_x = x + 55
        speed_opts = [1, 2, 5, 10, 20]
        for opt in speed_opts:
            is_active = (opt == speed_mult)
            text = f"●{opt}x" if is_active else f"{opt}x"
            color = value_color if is_active else label_color
            
            pill_surf = self.small_font.render(text, True, color)
            pygame.draw.rect(surface, sep_color, (pill_x - 3, dy - 1, pill_surf.get_width() + 6, pill_surf.get_height() + 2), border_radius=4)
            if is_active:
                pygame.draw.rect(surface, color, (pill_x - 3, dy - 1, pill_surf.get_width() + 6, pill_surf.get_height() + 2), 1, border_radius=4)
                
            surface.blit(pill_surf, (pill_x, dy))
            pill_x += pill_surf.get_width() + 10

        if paused:
            pause_surf = self.font.render("[ PAUSED ]", True, (255, 217, 61))
            surface.blit(pause_surf, (x, dy + line_height + 5))

    def render_controls(self, surface, cx, cy):
        """Draw control hints."""
        self._ensure_fonts()
        
        # Full-width bar, bg #060A06, border-top #1A2A1A
        w = surface.get_width()
        bar_h = 36
        pygame.draw.rect(surface, (6, 10, 6), (0, cy - 10, w, bar_h))
        pygame.draw.line(surface, (26, 42, 26), (0, cy - 10), (w, cy - 10), 1)
        
        controls = [
            ("SPACE", "Pause"), ("UP/DOWN", "Speed"),
            ("R", "Restart"), ("S", "Save"), ("L", "Load"),
            ("C", "Camera"), ("D", "Debug"), ("ESC", "Quit")
        ]
        
        px = 20
        py = cy
        label_color = (74, 106, 90) # #4A6A5A
        pill_bg = (26, 42, 26)      # #1A2A1A
        pill_text = (0, 229, 160)   # #00E5A0
        
        for key, action in controls:
            k_surf = self.small_font.render(key, True, pill_text)
            a_surf = self.small_font.render(action, True, label_color)
            
            # Draw pill
            pygame.draw.rect(surface, pill_bg, (px, py - 3, k_surf.get_width() + 8, k_surf.get_height() + 6), border_radius=4)
            surface.blit(k_surf, (px + 4, py))
            px += k_surf.get_width() + 14
            
            # Draw action
            surface.blit(a_surf, (px, py))
            px += a_surf.get_width() + 16
