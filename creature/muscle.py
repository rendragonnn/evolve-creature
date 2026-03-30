"""Muscle contraction logic driven by neural network output."""
import math

MAX_TORQUE = 800.0


class Muscle:
    """A muscle attached to a joint, controlled by neural network activation."""

    def __init__(self, joint):
        self.joint = joint
        self.activation = 0.5
        self.torque = 0.0

    def apply(self, activation_value):
        """Apply neural network output to the muscle.

        activation > 0.6: positive torque (contract)
        activation < 0.4: negative torque (relax)
        0.4 - 0.6: neutral (no torque)
        """
        self.activation = max(0.0, min(1.0, activation_value))

        if self.activation > 0.6:
            strength = (self.activation - 0.6) / 0.4
            self.torque = MAX_TORQUE * strength
        elif self.activation < 0.4:
            strength = (0.4 - self.activation) / 0.4
            self.torque = -MAX_TORQUE * strength
        else:
            self.torque = 0.0

        self.joint.motor.rate = self.torque / MAX_TORQUE * 10.0
        self.joint.motor.max_force = 3500 if self.torque != 0 else 0

    def get_angle(self):
        """Get the current angle of the joint between the two bones."""
        a = self.joint.bone_a.body.angle
        b = self.joint.bone_b.body.angle
        return b - a

    def get_angular_velocity(self):
        """Get the angular velocity difference of the joint."""
        a = self.joint.bone_a.body.angular_velocity
        b = self.joint.bone_b.body.angular_velocity
        return b - a
