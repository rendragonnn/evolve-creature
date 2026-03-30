"""Neural network I/O mapping to creature sensors and muscles."""
import math
import numpy as np

MAX_JOINTS = 8
FIXED_SENSORS = 8
MAX_INPUTS = MAX_JOINTS * 2 + FIXED_SENSORS  # 24
MAX_OUTPUTS = MAX_JOINTS  # 8

INPUT_LABELS = []
for i in range(MAX_JOINTS):
    INPUT_LABELS.append(f"joint_{i}_angle")
    INPUT_LABELS.append(f"joint_{i}_vel")
INPUT_LABELS.extend([
    "torso_angle", "torso_height", "torso_vel_x", "torso_vel_y",
    "ground_contacts", "time_elapsed", "reserved_0", "reserved_1"
])

OUTPUT_LABELS = [f"muscle_{i}" for i in range(MAX_OUTPUTS)]


def get_sensor_inputs(creature):
    """Get the normalized sensor input array for the neural network.

    Returns a list of MAX_INPUTS (24) values.
    """
    torso = creature.torso.body if creature.torso else None
    
    inputs = []
    
    if torso:
        # Torso state (normalized)
        inputs.append(torso.position.y / 400.0)          # height from ground
        inputs.append(np.clip(torso.velocity.x / 200.0, -1, 1))   # forward speed
        inputs.append(np.clip(torso.velocity.y / 200.0, -1, 1))   # vertical speed
        inputs.append(np.sin(torso.angle))                # torso tilt sin
        inputs.append(np.cos(torso.angle))                # torso tilt cos
        inputs.append(np.clip(torso.angular_velocity / 5.0, -1, 1))  # spin
    else:
        inputs.extend([0.0]*6)
    
    # Ground contact
    inputs.append(float(creature.get_ground_contact_count()) / 4.0)  # normalized
    
    # Time pressure (encourages urgency)
    inputs.append(creature.frames_alive / 600.0)
    
    # Per joint: angle + angular velocity (up to 8 joints)
    for i in range(8):
        if i < len(creature.joints):
            # The prompt uses `creature.joints[i].angle` but pymunk joints don't have angle, muscles do!
            # I should use the muscle angle which is muscle.get_angle() and muscle.get_angular_velocity()
            muscle = creature.muscles[i]
            inputs.append(np.sin(muscle.get_angle()))
            inputs.append(np.clip(muscle.get_angular_velocity() / 10.0, -1, 1))
        else:
            inputs.append(0.0)
            inputs.append(0.0)
    
    # Pad to 24 inputs total
    while len(inputs) < 24:
        inputs.append(0.0)
    
    return inputs[:24]


def apply_network_output(creature, output):
    """Apply neural network output to creature muscles.

    Output values are sigmoid (0 to 1), applied directly as muscle activation.
    """
    for i, muscle in enumerate(creature.muscles):
        if i < len(output):
            activation = _sigmoid(output[i])
            muscle.apply(activation)
        else:
            muscle.apply(0.5)


def _sigmoid(x):
    """Sigmoid activation function."""
    x = max(-10, min(10, x))
    return 1.0 / (1.0 + math.exp(-x))


def activate_network(net, inputs):
    """Run the NEAT network and return output values."""
    return net.activate(inputs)
