"""steering.py: from head tilt to a steering number between -1 and +1.

1. tilt_from_eyes: the angle of the line between the two eyes (atan2).
2. calibrate: every person holds their head straight for a moment. Their own
   straight angle is saved, so a crooked camera or a naturally tilted head is fine.
3. smoothing: a moving average so one bad frame does not throw the car.
"""
import math

from common import TILT_DEADZONE, TILT_FULL, clamp


def tilt_from_eyes(face):
    """Head tilt in degrees. 0 = level eyes, positive = tilted to the right of the picture."""
    x1, y1, x2, y2 = face[4], face[5], face[6], face[7]
    if x1 > x2:                      # always go from the left eye-point to the right one
        x1, y1, x2, y2 = x2, y2, x1, y1
    return math.degrees(math.atan2(y2 - y1, x2 - x1))


class Steering:
    def __init__(self, alpha=0.35, deadzone=TILT_DEADZONE, full=TILT_FULL):
        self.alpha = alpha           # 1 = no smoothing, small = very smooth but slow
        self.deadzone = deadzone
        self.full = full
        self.straight = 0.0          # this player's own "straight" angle
        self.smooth = None
        self.calibrated = False

    def calibrate(self, samples):
        """samples: tilt angles measured while the player holds still. The median
        ignores a few wild values."""
        ordered = sorted(samples)
        self.straight = ordered[len(ordered) // 2] if ordered else 0.0
        self.smooth = self.straight
        self.calibrated = True

    def feed(self, angle):
        """Give one new measurement."""
        if self.smooth is None:
            self.smooth = angle
        else:
            self.smooth = self.alpha * angle + (1 - self.alpha) * self.smooth

    def relax(self, dt):
        """No face this frame: slowly go back to straight, so the car does not run away."""
        if self.smooth is not None:
            self.smooth += (self.straight - self.smooth) * min(1.0, dt * 4)

    @property
    def tilt(self):
        """smoothed tilt relative to this player's straight position (degrees)"""
        return 0.0 if self.smooth is None else self.smooth - self.straight

    @property
    def value(self):
        """steering from -1 (full left) to +1 (full right)"""
        d = self.tilt
        if abs(d) <= self.deadzone:
            return 0.0
        sign = 1.0 if d > 0 else -1.0
        return sign * clamp((abs(d) - self.deadzone) / (self.full - self.deadzone), 0.0, 1.0)
