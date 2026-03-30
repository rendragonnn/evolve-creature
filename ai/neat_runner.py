"""NEAT loop, fitness evaluation, and generation management."""
import os
import neat
import pymunk
from creature.builder import build_creature, GROUND_COLLISION_TYPE
from ai.brain import get_sensor_inputs, apply_network_output, activate_network, MAX_INPUTS


class NeatRunner:
    """Manages the NEAT evolutionary loop."""

    def __init__(self, config_path):
        self.config_path = config_path
        self.config = neat.Config(
            neat.DefaultGenome,
            neat.DefaultReproduction,
            neat.DefaultSpeciesSet,
            neat.DefaultStagnation,
            config_path
        )
        self.population = neat.Population(self.config)
        self.population.add_reporter(neat.StdOutReporter(True))
        self.stats = neat.StatisticsReporter()
        self.population.add_reporter(self.stats)

        self.generation = 0
        self.creatures = []
        self.genomes = []
        self.nets = []
        self.best_genome = None
        self.best_fitness = 0
        self.all_time_best = 0
        self.best_genome_ever = None
        self.gen_best_fitnesses = []
        self.gen_avg_fitnesses = []
        self.species_count = 0
        self._current_genomes = None
        self._current_config = None
        self._generation_ready = False
        self._space = None

    def get_num_species(self):
        """Get the current number of species."""
        return self.species_count

    def start_generation(self, space):
        """Called by the NEAT evaluator to set up the next generation.
        
        Returns list of creatures for this generation.
        """
        self._space = space
        return self.creatures

    def setup_generation(self, genomes, config, space):
        """Set up creatures for a new generation."""
        self.genomes = genomes
        self._current_config = config
        self.creatures = []
        self.nets = []
        self.generation += 1

        # Tag the ground
        for shape in space.shapes:
            if shape.body == space.static_body:
                shape.collision_type = GROUND_COLLISION_TYPE

        for i, (genome_id, genome) in enumerate(genomes):
            net = neat.nn.FeedForwardNetwork.create(genome, config)
            spawn_x = 200 + (i % 5) * 10
            creature = build_creature(genome_id, space, species_id=i % 8, spawn_x=spawn_x)
            creature.net = net
            self.creatures.append(creature)
            self.nets.append(net)

        self.species_count = len(self.population.species.species) if hasattr(self.population, 'species') else 1
        self._generation_ready = True

    def step_creatures(self, dt):
        """Step all creatures: sense -> think -> act."""
        import math
        alive_count = 0
        best_creature = None
        best_dist = -999999

        for creature in self.creatures:
            if creature.is_dead:
                continue

            alive_count += 1
            inputs = get_sensor_inputs(creature)
            output = activate_network(creature.net, inputs)
            apply_network_output(creature, output)
            creature.update(dt)

            if creature.frames_alive >= 900:  # 15s at 60fps
                creature.is_dead = True
                
            if not hasattr(creature, '_last_x_records'):
                creature._last_x_records = []
            creature._last_x_records.append(creature.get_torso_position().x)
            if len(creature._last_x_records) > 180:
                old_x = creature._last_x_records.pop(0)
                if abs(creature.get_torso_position().x - old_x) < 20:
                    creature.is_dead = True
                    
            angle_deg = abs(math.degrees(creature.get_torso_angle())) % 360
            if not hasattr(creature, '_tipped_frames'):
                creature._tipped_frames = 0
            if angle_deg > 80 and angle_deg < 280:
                creature._tipped_frames += 1
            else:
                creature._tipped_frames = 0
                
            if creature._tipped_frames > 60:
                creature.is_dead = True

            if creature.distance > best_dist:
                best_dist = creature.distance
                best_creature = creature

        return alive_count, best_creature

    def is_generation_done(self):
        """Check if all creatures are dead."""
        return all(c.is_dead for c in self.creatures)

    def end_generation(self):
        """Finalize fitness for all creatures and update stats."""
        import time
        gen_best = 0
        gen_total = 0

        for i, (genome_id, genome) in enumerate(self.genomes):
            if i < len(self.creatures):
                fitness = float(self.creatures[i].calculate_fitness())
                genome.fitness = fitness
                gen_total += fitness
                if fitness > gen_best:
                    gen_best = fitness
                if fitness > self.all_time_best:
                    self.all_time_best = fitness
                    self.best_genome_ever = genome
                    self.best_fitness = fitness

        gen_avg = gen_total / max(1, len(self.genomes))
        self.gen_best_fitnesses.append(gen_best)
        self.gen_avg_fitnesses.append(gen_avg)
        self._generation_ready = False
        
        elapsed = time.time() - getattr(self, '_gen_start_time', time.time() - 15.0)
        n = self.generation
        n_species = self.species_count
        print(f"Gen {n} | Best: {gen_best:.0f}px | Avg: {gen_avg:.0f}px | Species: {n_species} | Time: {elapsed:.1f}s")

        # Clean up creatures from space
        for creature in self.creatures:
            try:
                objs = creature.get_physics_objects()
                for obj in objs:
                    if obj in self._space.bodies or obj in self._space.shapes or obj in self._space.constraints:
                        self._space.remove(obj)
            except Exception:
                pass

    def get_best_creature(self):
        """Get the creature with the highest current distance."""
        best = None
        best_dist = -999999
        for c in self.creatures:
            if not c.is_dead and c.distance > best_dist:
                best_dist = c.distance
                best = c
        if best is None:
            for c in self.creatures:
                if c.distance > best_dist:
                    best_dist = c.distance
                    best = c
        return best

    def get_alive_count(self):
        """Count alive creatures."""
        return sum(1 for c in self.creatures if not c.is_dead)
