"""
Evolve Creature — Main entry point.
Watch procedurally generated 2D creatures learn to walk using NEAT neuroevolution.
Author: rendragonnn
Version: 1.0.0
"""
import os
import sys
import pygame
import pymunk
import neat
import math

from physics.world import PhysicsWorld
from physics.renderer import PhysicsRenderer
from creature.builder import build_creature, GROUND_COLLISION_TYPE
from ai.neat_runner import NeatRunner
from ai.brain import get_sensor_inputs, activate_network, apply_network_output, MAX_INPUTS
from ai.genome_store import save_genome, load_genome
from ui.camera import Camera
from ui.hud import HUD
from ui.visualizer import NeuralNetVisualizer
from ui.stats_panel import StatsPanel
from utils.colors import BG, PANEL_BG, PANEL_BORDER, HUD_ACCENT, HUD_TEXT
from utils.fonts import get_font

# ── Constants ─────────────────────────────────────────────
SCREEN_W, SCREEN_H = 1280, 720
MAIN_PANEL_W = 860
SIDE_PANEL_W = SCREEN_W - MAIN_PANEL_W  # 420
NN_PANEL_H = 360
SPOTLIGHT_H = 160
GRAPH_H = SCREEN_H - NN_PANEL_H - SPOTLIGHT_H  # 200
FPS = 60
SIM_DT = 1.0 / 60.0
POP_SIZE = 50
SPEED_OPTIONS = [1, 2, 5, 10, 20]
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config-feedforward.txt")


class App:
    """Main application managing simulation, rendering, and evolution."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("Evolve Creature v1.0.0 — by rendragonnn")
        self.clock = pygame.time.Clock()

        # Surfaces
        self.main_surface = pygame.Surface((MAIN_PANEL_W, SCREEN_H))

        # UI components
        self.camera = Camera(x=200)
        self.hud = HUD()
        self.nn_vis = NeuralNetVisualizer(pygame.Rect(
            MAIN_PANEL_W, 0, SIDE_PANEL_W, NN_PANEL_H))
        self.stats_panel = StatsPanel(pygame.Rect(
            MAIN_PANEL_W, NN_PANEL_H + SPOTLIGHT_H, SIDE_PANEL_W, GRAPH_H))

        # Physics
        self.world = PhysicsWorld()
        self.renderer = PhysicsRenderer(self.main_surface, self.camera)

        # NEAT
        self.neat_runner = NeatRunner(CONFIG_PATH)

        # State
        self.running = True
        self.paused = False
        self.debug_mode = False
        self.speed_idx = 0
        self.speed_mult = SPEED_OPTIONS[0]
        self.showcase_mode = False
        self.showcase_creature = None
        self.generation_active = False
        self.fps = 60.0

    def run(self):
        """Main application loop — drives NEAT generations."""
        # We drive NEAT manually using its internal population
        pop = self.neat_runner.population

        # Iterate generations indefinitely
        while self.running:
            # Get next generation of genomes
            pop.reporters.start_generation(pop.generation)

            # Create and evaluate genomes
            genomes = list(pop.population.items())

            # Rebuild physics world for clean state
            self.world = PhysicsWorld()
            self.renderer = PhysicsRenderer(self.main_surface, self.camera)

            # Tag ground with collision type
            for shape in self.world.space.shapes:
                if shape.body == self.world.space.static_body:
                    shape.collision_type = GROUND_COLLISION_TYPE

            # Setup this generation
            self.neat_runner.setup_generation(genomes, self.neat_runner.config, self.world.space)
            self.generation_active = True
            self.camera.reset()

            # Run simulation until all creatures done or user quits
            self._run_generation()

            if not self.running:
                break

            # Transition: zoom out to see everything
            self.camera.target_zoom = 0.5
            for _ in range(int(0.5 * FPS)):
                self.camera.update()
                self._render()
                self.clock.tick(FPS)

            # End generation — finalize fitness
            self.neat_runner.end_generation()

            # 1.5s Pause with dim screen and overlay
            pause_surface = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            pause_surface.fill((0, 0, 0, 153))  # 40% brightness = 60% dim (alpha 153)
            self.screen.blit(pause_surface, (0, 0))

            font_title = get_font(36, monospace=True)
            font_stats = get_font(24, monospace=True)

            text_gen = font_title.render(f"GENERATION {pop.generation} COMPLETE", True, (255, 255, 255))
            text_stats = font_stats.render(f"Best: {self.neat_runner.gen_best_fitnesses[-1]:.0f}px  |  Avg: {self.neat_runner.gen_avg_fitnesses[-1]:.0f}px  |  Species: {self.neat_runner.species_count}", True, (200, 200, 200))
            text_next = font_stats.render("Next generation starting...", True, (150, 150, 150))

            self.screen.blit(text_gen, (SCREEN_W // 2 - text_gen.get_width() // 2, SCREEN_H // 2 - 60))
            self.screen.blit(text_stats, (SCREEN_W // 2 - text_stats.get_width() // 2, SCREEN_H // 2))
            self.screen.blit(text_next, (SCREEN_W // 2 - text_next.get_width() // 2, SCREEN_H // 2 + 50))

            pygame.display.flip()
            pygame.time.wait(1500)

            # Advance NEAT population
            pop.reporters.end_generation(pop.config, pop.population, pop.species)

            # Create next generation
            pop.population = pop.reproduction.reproduce(
                pop.config, pop.species,
                pop.config.pop_size, pop.generation)

            # Check for complete extinction
            if not pop.population:
                pop.reporters.complete_extinction()
                if pop.config.reset_on_extinction:
                    pop.population = pop.reproduction.create_new(
                        pop.config.genome_type, pop.config.genome_config,
                        pop.config.pop_size)
                else:
                    break

            # Divide into species
            pop.species.speciate(pop.config, pop.population, pop.generation)
            pop.generation += 1

        pygame.quit()

    def _run_generation(self):
        """Run the simulation loop for one generation."""
        # reset camera zoom
        self.camera.zoom = 1.4
        self.camera.target_zoom = 1.4
        self.camera._all_time_best_tracker = self.neat_runner.all_time_best
        
        while self.generation_active and self.running:
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    return
                elif event.type == pygame.KEYDOWN:
                    self._handle_key(event.key)

            if self.paused:
                self._render()
                self.clock.tick(FPS)
                continue

            # Step simulation (Limit physics substeps to min(speed_mult, 8))
            steps = min(self.speed_mult, 8)
            for _ in range(steps):
                if self.neat_runner.is_generation_done():
                    self.generation_active = False
                    break
                
                # 2 substeps for stability
                self.world.step(SIM_DT / 2.0)
                self.world.step(SIM_DT / 2.0)
                alive, best = self.neat_runner.step_creatures(SIM_DT)

                if best and best.distance > self.camera._all_time_best_tracker + 10:
                    self.camera._all_time_best_tracker = best.distance
                    self.camera.trigger_shake()

                # Update camera target
                if best and self.camera.follow_enabled:
                    self.camera.set_target(best.get_torso_position().x)
                    
                    # Compute bounds for dynamic zoom
                    min_y = min((b.body.position.y for b in best.bones), default=0)
                    max_y = max((b.body.position.y for b in best.bones), default=0)
                    h = max_y - min_y
                    if 10 < h < 80:
                        self.camera.target_zoom = 1.8
                    else:
                        self.camera.target_zoom = 1.4

            self.camera.update()
            self._render()
            self.fps = self.clock.get_fps()
            self.clock.tick(FPS)

    def _handle_key(self, key):
        """Handle keyboard input."""
        if key == pygame.K_ESCAPE:
            if self.showcase_mode:
                self.showcase_mode = False
                self.showcase_creature = None
            else:
                self.running = False

        elif key == pygame.K_SPACE:
            self.paused = not self.paused

        elif key == pygame.K_UP:
            self.speed_idx = min(self.speed_idx + 1, len(SPEED_OPTIONS) - 1)
            self.speed_mult = SPEED_OPTIONS[self.speed_idx]

        elif key == pygame.K_DOWN:
            self.speed_idx = max(self.speed_idx - 1, 0)
            self.speed_mult = SPEED_OPTIONS[self.speed_idx]

        elif key == pygame.K_r:
            # Restart
            self.neat_runner = NeatRunner(CONFIG_PATH)
            self.camera.reset()

        elif key == pygame.K_s:
            # Save best genome
            if self.neat_runner.best_genome_ever:
                save_genome(self.neat_runner.best_genome_ever,
                            self.neat_runner.config,
                            generation=self.neat_runner.generation,
                            fitness=self.neat_runner.all_time_best)

        elif key == pygame.K_l:
            # Load genome — showcase mode
            result = load_genome()
            if result:
                genome, config, gen, fitness = result
                self._enter_showcase(genome, config, gen)

        elif key == pygame.K_c:
            self.camera.toggle_follow()

        elif key == pygame.K_d:
            self.debug_mode = not self.debug_mode

    def _enter_showcase(self, genome, config, gen):
        """Enter showcase mode with a single loaded creature."""
        self.showcase_mode = True
        self.world = PhysicsWorld()
        self.renderer = PhysicsRenderer(self.main_surface, self.camera)

        for shape in self.world.space.shapes:
            if shape.body == self.world.space.static_body:
                shape.collision_type = GROUND_COLLISION_TYPE

        net = neat.nn.FeedForwardNetwork.create(genome, config)
        creature = build_creature(0, self.world.space, species_id=0, spawn_x=200)
        creature.net = net
        self.showcase_creature = creature
        self.camera.reset()
        self.speed_mult = 1
        self.speed_idx = 0

        # Showcase loop
        while self.showcase_mode and self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    return
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.showcase_mode = False
                        return
                    self._handle_key(event.key)

            if not self.paused and not creature.is_dead:
                self.world.step(SIM_DT)
                inputs = get_sensor_inputs(creature)
                output = activate_network(creature.net, inputs)
                apply_network_output(creature, output)
                creature.update(SIM_DT)

                if self.camera.follow_enabled:
                    self.camera.set_target(creature.get_torso_position().x)

            self.camera.update()

            # Render showcase
            self.main_surface.fill(BG)
            self.renderer.render([creature], self.world.ground_y,
                                 best_creature=creature, debug=self.debug_mode)

            self.screen.fill(PANEL_BG)
            self.screen.blit(self.main_surface, (0, 0))

            # Banner
            font = get_font(18, monospace=True)
            banner = font.render(f"SHOWCASE MODE — GEN {gen:03d} CHAMPION", True, HUD_ACCENT)
            self.screen.blit(banner, (SCREEN_W // 2 - banner.get_width() // 2, 10))

            # Distance counter
            big_font = get_font(28, monospace=True)
            dist_text = big_font.render(f"{creature.distance:.0f} px", True, HUD_ACCENT)
            self.screen.blit(dist_text, (SCREEN_W // 2 - dist_text.get_width() // 2, SCREEN_H - 50))

            pygame.display.flip()
            self.clock.tick(FPS)

    def _render(self):
        """Render the complete screen layout."""
        # Main simulation panel
        self.main_surface.fill(BG)

        creatures = self.neat_runner.creatures
        best_creature = self.neat_runner.get_best_creature()

        self.renderer.render(creatures, self.world.ground_y,
                             best_creature=best_creature, debug=self.debug_mode)

        # HUD overlay on main panel
        alive = self.neat_runner.get_alive_count()
        total = len(creatures)
        best_dist = best_creature.distance if best_creature else 0
        self.hud.render(self.main_surface,
                        self.neat_runner.generation,
                        alive, total,
                        best_dist,
                        self.neat_runner.all_time_best,
                        self.neat_runner.get_num_species(),
                        self.speed_mult,
                        self.fps,
                        paused=self.paused)

        # Control hints at bottom of main panel
        self.hud.render_controls(self.main_surface, 10, SCREEN_H - 50)

        # Compose final screen
        self.screen.fill(PANEL_BG)
        self.screen.blit(self.main_surface, (0, 0))

        # Neural network panel (top-right)
        genome = None
        config = self.neat_runner.config
        net_obj = None
        species_id = 0
        if best_creature and not best_creature.is_dead:
            # Find genome for best creature
            idx = None
            for i, c in enumerate(creatures):
                if c is best_creature:
                    idx = i
                    break
            if idx is not None and idx < len(self.neat_runner.genomes):
                genome_id, genome = self.neat_runner.genomes[idx]
                species_id = best_creature.species_id

            # Get node values by running the net
            node_values = {}
            if best_creature.net:
                try:
                    inputs = get_sensor_inputs(best_creature)
                    output = activate_network(best_creature.net, inputs)
                    # Attempt to extract node values from FeedForwardNetwork
                    if hasattr(best_creature.net, 'values'):
                        node_values = best_creature.net.values
                except Exception:
                    pass

            self.nn_vis.render(self.screen, genome, config, best_creature.net,
                               generation=self.neat_runner.generation,
                               species_id=species_id,
                               best_dist=best_dist,
                               node_values=node_values)
        else:
            self.nn_vis.render(self.screen, None, config, None,
                               generation=self.neat_runner.generation)

        # Spotlight panel (mid-right)
        self._render_spotlight(best_creature)

        # Stats panel (bottom-right)
        self.stats_panel.render(self.screen,
                                self.neat_runner.gen_best_fitnesses,
                                self.neat_runner.gen_avg_fitnesses,
                                self.neat_runner.all_time_best)

        pygame.display.flip()

    def _render_spotlight(self, best_creature):
        """Render the best creature spotlight panel."""
        rect = pygame.Rect(MAIN_PANEL_W, NN_PANEL_H, SIDE_PANEL_W, SPOTLIGHT_H)
        panel = pygame.Surface((rect.width, rect.height))
        panel.fill((240, 240, 240))
        pygame.draw.rect(panel, PANEL_BORDER, (0, 0, rect.width, rect.height), 1)

        font = get_font(11, monospace=True)
        big_font = get_font(14, monospace=True)

        # Title
        title = font.render("BEST THIS GEN", True, (40, 40, 40))
        panel.blit(title, (rect.width // 2 - title.get_width() // 2, 5))

        if best_creature:
            # Draw creature in isolation (scaled)
            spot_surface = pygame.Surface((rect.width - 20, rect.height - 60))
            spot_surface.fill((240, 240, 240))

            # Create a mini camera for spotlight
            center_x = best_creature.get_torso_position().x
            center_y = best_creature.get_torso_position().y
            mini_cam = Camera(x=center_x)
            mini_renderer = PhysicsRenderer(spot_surface, mini_cam)

            mini_renderer.render([best_creature], self.world.ground_y,
                                 best_creature=best_creature, debug=False,
                                 draw_background=False)

            panel.blit(spot_surface, (10, 22))

            # Stats below
            dist_text = big_font.render(f"Dist: {best_creature.distance:.0f}px", True, (30, 30, 30))
            vel = best_creature.get_torso_velocity()
            speed_text = font.render(f"Speed: {vel.x:.0f}px/s", True, (80, 80, 80))
            angle_deg = math.degrees(best_creature.get_torso_angle())
            angle_text = font.render(f"Tilt: {angle_deg:.1f}°", True, (80, 80, 80))

            y = rect.height - 22
            panel.blit(dist_text, (10, y))
            panel.blit(speed_text, (160, y))
            panel.blit(angle_text, (300, y))

        self.screen.blit(panel, rect.topleft)


def main():
    """Entry point."""
    app = App()
    app.run()


if __name__ == "__main__":
    main()
