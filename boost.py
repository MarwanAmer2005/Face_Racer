"""boost.py: the smile gives a speed boost.

A smile does not make the car fast forever. There is a boost meter:
  - while you smile the meter drains and the car goes fast
  - when you stop it fills again (and if it hits empty it must refill a bit first)
The smile value is smoothed, and it needs a clearly bigger value to switch ON
than to switch OFF (hysteresis), so the boost does not flicker.
"""
from common import SMILE_OFF, SMILE_ON, clamp


class Boost:
    def __init__(self, alpha=0.5, drain=2.8, refill=4.5):
        self.alpha = alpha
        self.drain = drain           # seconds of boost from a full meter
        self.refill = refill         # seconds to fill an empty meter
        self.smile = 0.0             # smoothed probability of a smile
        self.smiling = False         # after hysteresis
        self.level = 1.0             # the meter, 0..1
        self.locked = False          # empty: wait until it recharged a bit
        self.power = 0.0             # 0..1, how strong the boost is right now
        self.active = False

    def feed(self, probability):
        """Give one new smile probability from the model."""
        self.smile = self.alpha * probability + (1 - self.alpha) * self.smile
        if self.smiling and self.smile < SMILE_OFF:
            self.smiling = False
        elif not self.smiling and self.smile > SMILE_ON:
            self.smiling = True

    def refill_meter(self, amount=1.0):
        self.level = clamp(self.level + amount, 0.0, 1.0)
        self.locked = False

    def update(self, dt, present=True):
        if not present:
            self.smiling = False
        self.active = self.smiling and not self.locked and self.level > 0.0
        if self.active:
            self.level = max(0.0, self.level - dt / self.drain)
            if self.level == 0.0:
                self.locked = True
        else:
            self.level = min(1.0, self.level + dt / self.refill)
            if self.locked and self.level > 0.25:
                self.locked = False
        target = 1.0 if self.active else 0.0
        self.power += (target - self.power) * min(1.0, dt * 5)   # a soft push, not a jump
