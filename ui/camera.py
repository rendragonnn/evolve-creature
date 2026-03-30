"""Camera that follows best creature horizontally."""


class Camera:
    """Smooth-follow camera that tracks the leading creature."""

    def __init__(self, x=200, y=0, lerp_factor=0.05):
        self.x = x
        self.y = y
        self.target_x = x
        self.target_y = y
        self.zoom = 1.4
        self.target_zoom = 1.4
        self.lerp_factor = lerp_factor
        self.follow_enabled = True
        self.shake_frames = 0
        self.shake_magnitude = 2

    def set_target(self, world_x, world_y=None):
        """Set the position to follow."""
        self.target_x = world_x
        if world_y is not None:
            self.target_y = world_y

    def update(self):
        """Smoothly interpolate toward target and zoom."""
        if self.follow_enabled:
            self.x += (self.target_x - self.x) * self.lerp_factor
            self.y += (self.target_y - self.y) * self.lerp_factor
        self.zoom += (self.target_zoom - self.zoom) * (self.lerp_factor * 1.5)

    def trigger_shake(self):
        self.shake_frames = 10
        
    def get_shake_offset(self):
        import random
        if self.shake_frames > 0:
            self.shake_frames -= 1
            return (random.uniform(-self.shake_magnitude, self.shake_magnitude),
                    random.uniform(-self.shake_magnitude, self.shake_magnitude))
        # Important: ensure it always returns a tuple even when 0
        return (0.0, 0.0)

    def toggle_follow(self):
        """Toggle camera follow on/off."""
        self.follow_enabled = not self.follow_enabled

    def reset(self):
        """Reset camera position."""
        self.x = 200
        self.y = 0
        self.target_x = 200
        self.target_y = 0
        self.zoom = 1.4
        self.target_zoom = 1.4
