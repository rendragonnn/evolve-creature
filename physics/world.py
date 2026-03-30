import pymunk

class PhysicsWorld:
    def __init__(self):
        self.space = pymunk.Space()
        self.space.gravity = (0, -900)
        
        # Create ground
        self.ground_y = 100
        static_body = self.space.static_body
        
        self.ground = pymunk.Segment(static_body, (-10000, self.ground_y), (100000, self.ground_y), 5.0)
        self.ground.friction = 2.0
        self.ground.elasticity = 0.1
        self.space.add(self.ground)
        
    def step(self, dt):
        self.space.step(dt)
        
    def add_creature(self, creature):
        self.space.add(*creature.get_physics_objects())
        
    def remove_creature(self, creature):
        self.space.remove(*creature.get_physics_objects())
