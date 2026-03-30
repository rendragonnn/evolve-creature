"""Creature body: bones, joints, muscles data structures."""
import pymunk
import math


class Bone:
    """A rigid body segment with a pymunk Body and Segment shape."""

    def __init__(self, body, shape, name="bone"):
        self.body = body
        self.shape = shape
        self.name = name
        self.is_ground_contact = False


class Joint:
    """A pivot joint connecting two bones with rotation limits."""

    def __init__(self, pivot, motor, limit, bone_a, bone_b, is_limb=False):
        self.pivot = pivot
        self.motor = motor
        self.limit = limit
        self.bone_a = bone_a
        self.bone_b = bone_b
        self.is_limb = is_limb


class Creature:
    """A complete creature with bones, joints, muscles, and physics objects."""

    MORPHOLOGY_TYPES = ["BIPED", "QUADRUPED", "WORM", "SPIDER"]

    def __init__(self, genome_key, species_id=0):
        self.genome_key = genome_key
        self.species_id = species_id
        self.bones = []
        self.joints = []
        self.muscles = []
        self.torso = None
        self.morphology = "BIPED"
        self.is_dead = False
        self.fitness = 0.0
        self.start_x = 200.0
        self.distance = 0.0
        self.max_distance = 0.0
        self.time_elapsed = 0.0
        self.frames_alive = 0
        self.falling_time = 0.0
        self.net = None
        self._physics_objects = []
        self._collision_handler_set = False

    def get_torso_position(self):
        """Get the torso body position."""
        if self.torso and self.torso.body:
            return self.torso.body.position
        return pymunk.Vec2d(self.start_x, 200)

    def get_torso_angle(self):
        """Get the torso body angle in radians."""
        if self.torso and self.torso.body:
            return self.torso.body.angle
        return 0.0

    def get_torso_velocity(self):
        """Get the torso body velocity."""
        if self.torso and self.torso.body:
            return self.torso.body.velocity
        return pymunk.Vec2d(0, 0)

    def get_physics_objects(self):
        """Return all pymunk objects for adding/removing from space."""
        return list(self._physics_objects)

    def update(self, dt):
        """Update creature state each frame."""
        if self.is_dead:
            return

        self.time_elapsed += dt
        self.frames_alive += 1
        pos = self.get_torso_position()
        self.distance = pos.x - self.start_x
        if self.distance > self.max_distance:
            self.max_distance = self.distance

        # Track falling
        angle_deg = abs(math.degrees(self.get_torso_angle()))
        if angle_deg > 60:
            self.falling_time += dt
        else:
            self.falling_time = max(0, self.falling_time - dt * 0.5)

    def calculate_fitness(self):
        """Calculate fitness based on displacement and alive frames."""
        try:
            start_x = self.start_x
            current_x = self.get_torso_position().x
            displacement = current_x - start_x
            
            # Base: raw distance traveled
            fitness = max(0, displacement * 2.0)
            
            # Bonus tiers — reward milestones
            if displacement > 100:  fitness += 100
            if displacement > 300:  fitness += 300
            if displacement > 600:  fitness += 800
            if displacement > 1000: fitness += 2000
            
            # Speed bonus: reward creatures that move fast
            avg_speed = displacement / max(1, self.frames_alive)
            fitness += avg_speed * 500
            
            # Survival bonus: reward staying alive
            fitness += self.frames_alive * 0.05
            
            # Penalties
            torso_angle = abs(self.get_torso_angle() % (2*math.pi))
            if torso_angle > math.radians(70):
                fitness -= 50  # penalize tipping over
            if displacement < -50:
                fitness -= 200  # penalize moving backward hard
                
            self.fitness = max(0.0, float(fitness))
        except Exception:
            self.fitness = 0.0
        return self.fitness

    def get_ground_contact_count(self):
        """Count how many bones are touching the ground."""
        count = 0
        for bone in self.bones:
            if bone.is_ground_contact:
                count += 1
        return count

    def get_num_joints(self):
        """Get the number of joints (muscles)."""
        return len(self.joints)

    def kill(self):
        """Mark creature as dead and freeze physics bodies."""
        self.is_dead = True
        self.calculate_fitness()
        for bone in self.bones:
            bone.body.body_type = pymunk.Body.STATIC