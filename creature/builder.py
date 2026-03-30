"""Procedural body generator from genome seed."""
import pymunk
import math
import random
from creature.body import Creature, Bone, Joint
from creature.muscle import Muscle

# Collision type for ground contact detection
GROUND_COLLISION_TYPE = 1
BONE_COLLISION_TYPE = 2


def build_creature(genome_key, space, species_id=0, spawn_x=200):
    """Build a creature from a genome key seed. Returns a Creature instance."""
    rng = random.Random(genome_key)
    creature = Creature(genome_key, species_id)
    creature.start_x = spawn_x

    # Pick morphology
    creature.morphology = rng.choice(Creature.MORPHOLOGY_TYPES)

    ground_y = 100

    _build_smart_morphology(creature, rng, space, spawn_x, ground_y)
    _setup_ground_contact(creature, space)

    return creature


def _make_bone(space, pos, length, angle, thickness, mass_factor=1.0, name="bone"):
    half_len = length / 2.0
    mass = (length * thickness * 0.01) * mass_factor
    moment = pymunk.moment_for_segment(mass, (-half_len, 0), (half_len, 0), thickness / 2)

    body = pymunk.Body(mass, moment)
    body.position = pos
    body.angle = angle

    shape = pymunk.Segment(body, (-half_len, 0), (half_len, 0), thickness / 2)
    shape.friction = 1.2  # Increased for better traction
    shape.elasticity = 0.1
    shape.collision_type = BONE_COLLISION_TYPE
    shape.filter = pymunk.ShapeFilter(group=1)

    bone = Bone(body, shape, name)
    return bone


def _make_joint(space, bone_a, bone_b, anchor_a, anchor_b, is_limb=False):
    pivot = pymunk.PivotJoint(bone_a.body, bone_b.body,
                               bone_a.body.local_to_world(anchor_a))

    motor = pymunk.SimpleMotor(bone_a.body, bone_b.body, 0)
    motor.max_force = 3500

    # Spine (-30, +30), limbs (-120, +120)
    limit_deg = 120 if is_limb else 30
    angle_limit = math.radians(limit_deg)
    limit = pymunk.RotaryLimitJoint(bone_a.body, bone_b.body,
                                     -angle_limit, angle_limit)

    joint = Joint(pivot, motor, limit, bone_a, bone_b, is_limb)
    return joint


def _add_bone_to_creature(creature, bone, space):
    creature.bones.append(bone)
    creature._physics_objects.extend([bone.body, bone.shape])
    space.add(bone.body, bone.shape)


def _add_joint_to_creature(creature, joint, space):
    creature.joints.append(joint)
    muscle = Muscle(joint)
    creature.muscles.append(muscle)
    creature._physics_objects.extend([joint.pivot, joint.motor, joint.limit])
    space.add(joint.pivot, joint.motor, joint.limit)


def _build_smart_morphology(creature, rng, space, spawn_x, ground_y):
    """Builds a creature ensuring all constraints implicitly."""
    morph = creature.morphology
    
    if morph == "BIPED":
        num_spine = rng.randint(3, 5)
        num_legs = 2
    elif morph == "QUADRUPED":
        num_spine = rng.randint(6, 8)
        num_legs = 4
    elif morph == "SPIDER":
        num_spine = rng.randint(5, 7)
        num_legs = int(num_spine * 0.4) * 2  # ensures we keep 60% horiz
        if num_legs < 2: num_legs = 2
    else:  # WORM
        num_spine = rng.randint(4, 7)
        num_legs = 0
        
    torso_tilt = rng.uniform(-math.radians(20), math.radians(20))
    spine_bones = []
    
    # Base height slightly randomized, ensure legs reach ground
    base_y = ground_y + rng.uniform(40, 70)
    
    # 1. Build Spine (horizontal)
    # Stance width logic: ensure spine is long enough to space out legs >= 60px
    avg_seg_len = max(25, 70 / max(1, num_spine)) 
    
    current_x = spawn_x
    current_y = base_y
    
    for i in range(num_spine):
        seg_len = rng.uniform(avg_seg_len, avg_seg_len + 15)
        seg_thick = rng.uniform(10, 16) if i == num_spine//2 else rng.uniform(8, 12)
        tilt = torso_tilt + rng.uniform(-0.1, 0.1)
        
        bone = _make_bone(space, (current_x, current_y), seg_len, tilt, seg_thick,
                          mass_factor=2.0 if i == num_spine//2 else 1.0,
                          name=f"spine_{i}")
        _add_bone_to_creature(creature, bone, space)
        spine_bones.append(bone)
        
        if i == num_spine // 2:
            creature.torso = bone
            
        if i > 0:
            prev = spine_bones[i-1]
            joint = _make_joint(space, prev, bone,
                                (prev.shape.b.x, 0), (-bone.shape.b.x, 0), is_limb=False)
            _add_joint_to_creature(creature, joint, space)
            
        current_x += math.cos(tilt) * seg_len * 0.95
        current_y += math.sin(tilt) * seg_len * 0.95

    # If worm, we want 2 points to be able to touch ground, which long spine naturally handles.
    if num_legs == 0:
        return
        
    # 2. Attach Legs
    # We must have at least 2 legs to walk dynamically. Space them out for stance width >= 60px
    # Choose attachment points along the spine.
    leg_indices = []
    if num_legs == 2:
        leg_indices = [0, len(spine_bones)-1]
    elif num_legs == 4:
        leg_indices = [0, 1, max(2, len(spine_bones)-2), len(spine_bones)-1]
    else:
        # distribute evenly
        step = max(1, len(spine_bones) // (num_legs // 2))
        for i in range(0, len(spine_bones), step):
            leg_indices.extend([i, i])
            if len(leg_indices) >= num_legs: break
            
    # Attach bones pointing downwards. Downwards in pymunk is negative Y.
    # A leg pointing down with positive length means angle is near math.pi/2 or -math.pi/2?
    # Actually segment endpoints: (-len/2,0) to (len/2,0). 
    # If angle is math.pi/2 (90 deg), endpoints are (0, -len/2) to (0, len/2).
    # Since gravity is (0, -900), to point down from the spine attachment, 
    # anchor needs to be at the top of the line.
    for idx_leg, attach_idx in enumerate(leg_indices[:num_legs]):
        base_spine = spine_bones[attach_idx]
        leg_len = rng.uniform(20, 50)
        leg_thick = rng.uniform(6, 10)
        
        # 80-100 degrees relative to torso
        leg_local_angle = rng.uniform(math.radians(80), math.radians(100))
        # Add to base spine angle (which is horiz)
        leg_angle = base_spine.body.angle + leg_local_angle
        
        # We attach the upper end (x=0, y=len/2 local if angle=90) to the spine.
        # Wait, if segment is horizontal (0 deg), left is -len/2, right is +len/2.
        # If angle is 90 deg, top is +len/2, bottom is -len/2? No, cos(90)=0, sin(90)=1. 
        # So +len/2 is at top (positive Y). 
        # Therefore, we want to attach the +len/2 to the spine, so the leg extends downwards (-Y) to -len/2.
        anchor_world = base_spine.body.position
        
        leg_center_x = anchor_world.x - math.cos(leg_angle) * (leg_len / 2)
        leg_center_y = anchor_world.y - math.sin(leg_angle) * (leg_len / 2)
        
        leg = _make_bone(space, (leg_center_x, leg_center_y), leg_len, leg_angle, leg_thick, name=f"leg_{idx_leg}")
        _add_bone_to_creature(creature, leg, space)
        
        joint = _make_joint(space, base_spine, leg,
                            (0, 0), (leg_len / 2, 0), is_limb=True)
        _add_joint_to_creature(creature, joint, space)


def _setup_ground_contact(creature, space):
    """Setup collision handler to detect ground contact for creature bones."""
    if creature._collision_handler_set:
        return

    bones_by_shape = {}
    for bone in creature.bones:
        bones_by_shape[id(bone.shape)] = bone

    def begin(arbiter, space, data):
        for shape in arbiter.shapes:
            bone = bones_by_shape.get(id(shape))
            if bone:
                bone.is_ground_contact = True
        return True

    def separate(arbiter, space, data):
        for shape in arbiter.shapes:
            bone = bones_by_shape.get(id(shape))
            if bone:
                bone.is_ground_contact = False
        return True

    space.on_collision(BONE_COLLISION_TYPE, GROUND_COLLISION_TYPE, begin=begin, separate=separate)
    creature._collision_handler_set = True
