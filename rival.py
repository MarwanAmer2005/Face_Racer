"""rival.py: the computer car that races the players.

It is fair and beatable:
  - it sees obstacles 45 m ahead and steers around most of them (not all: it makes mistakes)
  - rubber band: if it is far ahead it slows a little, if it is far behind it speeds up,
    so the race stays close and exciting
"""
import math

from common import BASE_SPEED, clamp


class Rival:
    def __init__(self, skill=1.0):
        self.skill = skill           # 1.0 normal, higher = harder
        self.time = 0.0

    def decide(self, dt, car, obstacles, leader_z):
        """returns (steer, speed_multiplier) for this frame"""
        self.time += dt
        # 1. look ahead for an obstacle in my lane
        steer_target = car.x                                       # keep my place
        busy = False
        for ob in obstacles:
            ahead = ob.z - car.z
            if ahead < 3.0:
                continue
            if ahead > 45.0:
                break                                              # the list is sorted by distance
            if (int(ob.z) % 7) == 0:                                # a "mistake": it does not see this one
                continue
            busy = True
            if abs(ob.x - car.x) < 0.5:
                side = 1.0 if car.x >= ob.x else -1.0              # stay on the side I am already on
                if abs(ob.x + side * 0.6) > 0.95:
                    side = -side                                   # no room there, use the other side
                steer_target = clamp(ob.x + side * 0.6, -0.9, 0.9)
                break
        if not busy:
            steer_target = 0.45 * math.sin(self.time * 0.6 + 1.3)  # relaxed weaving on a clear road
        steer = clamp((steer_target - car.x) * 3.0, -1.0, 1.0)
        # 2. rubber band
        gap = car.z - leader_z                                    # positive: rival is ahead
        mult = clamp(1.0 - gap / 700.0, 0.86, 1.10) * (0.97 + 0.03 * self.skill)
        return steer, mult
