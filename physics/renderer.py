import pygame
import pymunk
import math
import random
from utils.colors import get_species_color

class PhysicsRenderer:
    def __init__(self, surface, camera):
        self.surface = surface
        self.camera = camera
        self.height = surface.get_height()
        self.width = surface.get_width()
        self.ground_y = 100
        
        # Parallax starfield (Layer 1: 0.1x, Layer 2: 0.2x)
        self.stars_1 = [(random.randint(-2000, 5000), random.randint(0, self.height)) for _ in range(100)]
        self.stars_2 = [(random.randint(-2000, 5000), random.randint(0, self.height)) for _ in range(100)]
        
        # Caches
        self._font_cache = {}
        
    def _create_alpha_color(self, color, alpha_pct):
        return (color[0], color[1], color[2], int(255 * alpha_pct))
        
    def to_pygame(self, p):
        shake = self.camera.get_shake_offset()
        zoom = self.camera.zoom
        
        screen_x = int((p.x - self.camera.x) * zoom + self.width // 2) + int(shake[0])
        screen_y = int(self.height * 0.75 - (p.y - self.ground_y) * zoom) + int(shake[1])
        return (screen_x, screen_y)
        
    def get_font(self, size):
        if size not in self._font_cache:
            self._font_cache[size] = pygame.font.SysFont("courier new", size, bold=True)
        return self._font_cache[size]

    def render(self, creatures, ground_y, best_creature=None, debug=False, draw_background=True):
        self.ground_y = ground_y
        
        if draw_background:
            self._draw_deep_space()
            self._draw_grid()
            self._draw_markers()
            self._draw_ground()
            
        # Optimization: Filter creatures that are OFF SCREEN if they are dead
        # A creature's x is roughly creature.get_torso_position().x
        visible_creatures = []
        # Screen bounds in world x
        zoom = self.camera.zoom
        world_left = self.camera.x - (self.width / 2) / zoom - 200
        world_right = self.camera.x + (self.width / 2) / zoom + 200
        
        for c in creatures:
            if c.is_dead:
                cx = c.get_torso_position().x
                if cx < world_left or cx > world_right:
                    continue  # skip drawing off-screen dead creatures
            visible_creatures.append(c)
        
        sorted_creatures = sorted(visible_creatures, key=lambda c: (1 if not c.is_dead else 0, 1 if c == best_creature else 0))
        
        # Temporary surface for alpha drawing (Halo, dead creatures, joints)
        alpha_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        
        for creature in sorted_creatures:
            self._draw_creature(creature, alpha_surface, is_best=(creature == best_creature), debug=debug)
            
        self.surface.blit(alpha_surface, (0, 0))
        
    def _draw_deep_space(self):
        # Gradient background #050810 to #0D0D0D calculation is expensive statically, just draw solid blocks or a pre-rendered surface
        # A simple fake gradient by drawing a few rects
        c1 = (5, 8, 16)
        c2 = (13, 13, 13)
        self.surface.fill(c1)
        pygame.draw.rect(self.surface, c2, (0, self.height // 2, self.width, self.height // 2))
        
        # Draw parallax stars
        zoom = self.camera.zoom
        for sx, sy in self.stars_1:
            px = int((sx - self.camera.x * 0.1) * zoom) % self.width
            pygame.draw.rect(self.surface, (100, 100, 100), (px, sy, 1, 1))
        for sx, sy in self.stars_2:
            px = int((sx - self.camera.x * 0.2) * zoom) % self.width
            pygame.draw.rect(self.surface, (150, 150, 150), (px, sy, 2, 2))

    def _draw_grid(self):
        zoom = self.camera.zoom
        parallax_x = self.camera.x * zoom
        grid_size = int(100 * zoom)
        
        if grid_size < 10: return
        
        # Manually blended color over background to avoid expensive SRCALPHA surface allocation
        color = (11, 18, 19)
        
        start_x = -int(parallax_x) % grid_size
        for x in range(start_x, self.width, grid_size):
            pygame.draw.line(self.surface, color, (x, 0), (x, self.height), 1)
            
        # Horizontal grid
        ground_py = int(self.height * 0.75 + self.camera.get_shake_offset()[1])
        start_y = ground_py % grid_size
        for y in range(start_y, self.height, grid_size):
            pygame.draw.line(self.surface, color, (0, y), (self.width, y), 1)

    def _draw_ground(self):
        py_ground_y = int(self.height * 0.75 + self.camera.get_shake_offset()[1])
        rect_y = py_ground_y
        rect_h = self.height - rect_y
        if rect_h > 0:
            pygame.draw.rect(self.surface, (15, 26, 20), (0, rect_y, self.width, rect_h)) # fill #0F1A14
            pygame.draw.rect(self.surface, (30, 58, 47), (0, rect_y, self.width, 3))     # top stripe #1E3A2F

    def _draw_markers(self):
        # Every 200px: rounded rect bg #0A1A0A, border #2A4A2A, text "#00E5A0" monospace
        zoom = self.camera.zoom
        py_ground_y = int(self.height * 0.75 + self.camera.get_shake_offset()[1])
        marker_spacing = 200
        
        world_left = self.camera.x - (self.width / 2) / zoom
        world_right = self.camera.x + (self.width / 2) / zoom
        
        first_marker_idx = int(world_left // marker_spacing)
        last_marker_idx = int(world_right // marker_spacing) + 1
        
        font = self.get_font(int(12 * max(0.5, zoom)))
        
        for i in range(first_marker_idx, last_marker_idx):
            world_x = i * marker_spacing
            screen_x = int((world_x - self.camera.x) * zoom + self.width / 2)
            
            # Ground stick
            pygame.draw.line(self.surface, (42, 74, 42), (screen_x, py_ground_y), (screen_x, py_ground_y + 15), 2)
            
            # Draw pill
            text = font.render(f"{world_x}m", True, (0, 229, 160))
            tw, th = text.get_size()
            
            pill_rect = pygame.Rect(screen_x - tw//2 - 6, py_ground_y + 16, tw + 12, th + 8)
            pygame.draw.rect(self.surface, (10, 26, 10), pill_rect, border_radius=6)
            pygame.draw.rect(self.surface, (42, 74, 42), pill_rect, 1, border_radius=6)
            self.surface.blit(text, (screen_x - tw//2, py_ground_y + 20))

    def _draw_creature(self, creature, alpha_surface, is_best, debug):
        base_color = get_species_color(creature.species_id)
        zoom = self.camera.zoom
        
        if is_best and zoom > 0.05:
            # Drop halo
            p = self.to_pygame(creature.get_torso_position())
            halo_r = int(50 * zoom)
            pygame.draw.circle(alpha_surface, self._create_alpha_color(base_color, 0.08), p, halo_r)

        fill_color = self._create_alpha_color(base_color, 0.55)
        outline_color = base_color
        highlight_color = self._create_alpha_color(base_color, 0.9)
        
        if creature.is_dead:
            fill_color = (26, 26, 26, 89) # #1A1A1A 35% opacity
            outline_color = (42, 42, 42, 89)
            highlight_color = (60, 60, 60, 89)
            
        for bone in creature.bones:
            shape = bone.shape
            if isinstance(shape, pymunk.Segment):
                p1 = self.to_pygame(bone.body.local_to_world(shape.a))
                p2 = self.to_pygame(bone.body.local_to_world(shape.b))
                r = int(shape.radius * zoom)
                
                if debug:
                    pygame.draw.line(self.surface, outline_color, p1, p2, 1)
                    pygame.draw.circle(self.surface, (255, 0, 0), p1, 2)
                    pygame.draw.circle(self.surface, (255, 0, 0), p2, 2)
                else:
                    dir_vec = pymunk.Vec2d(p2[0] - p1[0], p2[1] - p1[1])
                    length = dir_vec.length
                    if length > 0.1:
                        dir_vec = dir_vec / length
                        norm_vec = pymunk.Vec2d(-dir_vec.y, dir_vec.x) * r
                        poly_points = [
                            (p1[0] + norm_vec.x, p1[1] + norm_vec.y),
                            (p2[0] + norm_vec.x, p2[1] + norm_vec.y),
                            (p2[0] - norm_vec.x, p2[1] - norm_vec.y),
                            (p1[0] - norm_vec.x, p1[1] - norm_vec.y)
                        ]
                        
                        pygame.draw.polygon(alpha_surface, fill_color, poly_points)
                        # Top-edge highlight (offset -1px Y visually)
                        if not creature.is_dead:
                            top_line = [(p1[0] + norm_vec.x, p1[1] + norm_vec.y - 1), 
                                        (p2[0] + norm_vec.x, p2[1] + norm_vec.y - 1)]
                            pygame.draw.line(alpha_surface, highlight_color, top_line[0], top_line[1], 1)
                            
                        pygame.draw.polygon(alpha_surface, outline_color, poly_points, 2)
                        
                        pygame.draw.circle(alpha_surface, fill_color, p1, r)
                        pygame.draw.circle(alpha_surface, outline_color, p1, r, 2)
                        pygame.draw.circle(alpha_surface, fill_color, p2, r)
                        pygame.draw.circle(alpha_surface, outline_color, p2, r, 2)
                        
        if not creature.is_dead:
            for m in creature.muscles:
                joint = m.joint
                if isinstance(joint, pymunk.PivotJoint):
                    anchor = self.to_pygame(joint.a.local_to_world(joint.anchor_a))
                    pygame.draw.circle(alpha_surface, (255, 255, 255, 153), anchor, max(2, int(3 * zoom)))
