"""inputs.py: the keyboard fallback. It gives the same numbers as the camera,
so the rest of the game cannot tell the difference. Great for testing without a webcam.

  Player 1:  A / D to steer, W to boost
  Player 2:  LEFT / RIGHT to steer, UP to boost
"""
import pygame

from common import Reading

KEYS = [
    (pygame.K_a, pygame.K_d, pygame.K_w),
    (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP),
]
LEAN_DEGREES = 26.0       # the keyboard "head" leans this far
LEAN_SPEED = 140.0        # degrees per second, so it moves like a real head would


class KeyboardSource:
    def __init__(self, players=2):
        self.players = players
        self.angle = [0.0] * players
        self.boost = [False] * players
        self.stamp = 0

    def update(self, dt, keys=None):
        keys = keys if keys is not None else pygame.key.get_pressed()
        self.stamp += 1
        for i in range(self.players):
            left, right, boost = KEYS[i]
            target = LEAN_DEGREES * (int(keys[right]) - int(keys[left]))
            step = LEAN_SPEED * dt
            self.angle[i] += max(-step, min(step, target - self.angle[i]))
            self.boost[i] = bool(keys[boost])

    def read(self, slot):
        return Reading(True, self.angle[slot], 0.95 if self.boost[slot] else 0.05, self.stamp, None)

    def stop(self):
        pass
