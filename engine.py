"""engine.py: the game rules. No drawing here, only numbers.

Everything moves with dt (the seconds since the last frame), never "per frame",
so the game feels the same on a slow laptop and a fast one.
"""
import bisect
import random
from dataclasses import dataclass, field

from common import (BASE_SPEED, BOOST_SPEED, CAR_LIMIT, MAX_STEER_RATE, ROAD_LIMIT,
                    TRACK_LENGTH, clamp)
import powerups
from rival import Rival


@dataclass
class Thing:
    """an obstacle or an item on the road"""
    z: float
    x: float
    kind: str


@dataclass
class Car:
    name: str
    colour: tuple
    slot: int = -1                    # 0 or 1 for players, -1 for the rival
    human: bool = True
    z: float = 0.0                    # distance driven
    x: float = 0.0                    # sideways position: -1 left edge, +1 right edge of the road
    speed: float = 0.0
    steer: float = 0.0
    boost_power: float = 0.0
    nitro_time: float = 0.0
    shield: bool = False
    invulnerable: float = 0.0         # short safe time after a crash
    hit_flash: float = 0.0            # for the screen shake
    hits: int = 0
    finish_time: float = None
    taken: set = field(default_factory=set)
    toast: tuple = None               # (text, seconds left, colour)


def build_track(seed=7):
    """Obstacles and items from a seed: the same seed gives the same road, so it is fair."""
    rng = random.Random(seed)
    obstacles, items = [], []
    z = 160.0
    while z < TRACK_LENGTH - 120:
        obstacles.append(Thing(z, rng.uniform(-0.85, 0.85), rng.choice(["cone", "barrel", "block"])))
        z += rng.uniform(30, 52)
    z = 220.0
    while z < TRACK_LENGTH - 150:
        items.append(Thing(z, rng.uniform(-0.8, 0.8), rng.choice(["nitro", "nitro", "shield"])))
        z += rng.uniform(170, 260)
    return obstacles, items


class Race:
    def __init__(self, names, rival=True, seed=7):
        self.obstacles, self.items = build_track(seed)
        self.obstacle_z = [o.z for o in self.obstacles]
        self.item_z = [i.z for i in self.items]
        self.humans = [Car(n, c, slot=i) for i, (n, c) in enumerate(names)]
        self.cars = list(self.humans)
        self.rival_car = None
        self.rival_ai = None
        if rival:
            self.rival_car = Car("RIVAL", (255, 200, 40), slot=-1, human=False)
            self.rival_car.x = 0.0
            self.rival_ai = Rival()
            self.cars.append(self.rival_car)
        for i, car in enumerate(self.humans):         # start side by side
            car.x = 0.0 if len(self.humans) == 1 else (-0.3 if i == 0 else 0.3)
        self.time = 0.0
        self.state = "racing"                         # becomes "done"
        self.first_finish_time = None
        self.events = []                              # ("hit"/"item"/"finish", car, extra)

    # ------------------------------------------------------------------
    def step(self, dt, controls, boosts=None):
        """controls: {slot: (steer, boost_power)}. boosts: {slot: Boost} for the nitro item."""
        if self.state != "racing":
            return
        self.time += dt
        self.events = []
        for car in self.cars:
            if car.finish_time is not None:
                car.speed = max(0.0, car.speed - 30 * dt)       # roll to a stop after the line
                car.z += car.speed * dt
                continue
            if car.human:
                steer, power = controls.get(car.slot, (0.0, 0.0))
                target = BASE_SPEED + (BOOST_SPEED - BASE_SPEED) * power
            else:
                leader = max(c.z for c in self.humans)
                i = bisect.bisect_left(self.obstacle_z, car.z)
                steer, mult = self.rival_ai.decide(dt, car, self.obstacles[i:i + 12], leader)
                power = 0.0
                target = BASE_SPEED * mult
            target += powerups.speed_bonus(car)
            if abs(car.x) > ROAD_LIMIT:
                target *= 0.55                                   # grass is slow
            car.steer, car.boost_power = steer, power
            car.speed += (target - car.speed) * min(1.0, dt * 1.6)
            grip = 0.5 + 0.5 * min(1.0, car.speed / BASE_SPEED)
            car.x = clamp(car.x + steer * MAX_STEER_RATE * grip * dt, -CAR_LIMIT, CAR_LIMIT)
            car.z += car.speed * dt
            car.nitro_time = max(0.0, car.nitro_time - dt)
            car.invulnerable = max(0.0, car.invulnerable - dt)
            car.hit_flash = max(0.0, car.hit_flash - dt)
            if car.toast:
                text, left, colour = car.toast
                car.toast = (text, left - dt, colour) if left - dt > 0 else None
            self._collide(car)
            if car.z >= TRACK_LENGTH:
                over = (car.z - TRACK_LENGTH) / max(car.speed, 1.0)
                car.finish_time = self.time - over               # the exact moment of the line
                self.events.append(("finish", car, None))
                if self.first_finish_time is None:
                    self.first_finish_time = self.time
                    car.toast = ("WINNER!", 3.0, (255, 220, 80)) if car.human else None
        self._check_end()

    def _collide(self, car):
        lo = bisect.bisect_left(self.obstacle_z, car.z - 1.5)
        hi = bisect.bisect_right(self.obstacle_z, car.z + 1.5)
        for idx in range(lo, hi):
            ob = self.obstacles[idx]
            if idx in car.taken or abs(ob.x - car.x) > 0.30:
                continue
            car.taken.add(idx)
            if car.invulnerable > 0:
                continue
            if car.shield:
                car.shield = False
                car.toast = ("SHIELD BROKE", 1.0, (80, 230, 255))
                self.events.append(("item", car, "shield_break"))
            else:
                car.speed *= 0.4
                car.hits += 1
                car.invulnerable = 1.0
                car.hit_flash = 0.35
                car.toast = ("CRASH!", 0.9, (255, 90, 70))
                self.events.append(("hit", car, ob))
        lo = bisect.bisect_left(self.item_z, car.z - 1.5)
        hi = bisect.bisect_right(self.item_z, car.z + 1.5)
        for idx in range(lo, hi):
            item = self.items[idx]
            key = ("item", idx)
            if key in car.taken or abs(item.x - car.x) > 0.3:
                continue
            car.taken.add(key)
            self.events.append(("item", car, item.kind))

    def _check_end(self):
        humans_done = all(c.finish_time is not None for c in self.humans)
        late = self.first_finish_time is not None and self.time - self.first_finish_time > 10.0
        if humans_done or late:
            self.state = "done"

    # ------------------------------------------------------------------
    def ranking(self):
        """cars from first to last: finished cars by time, then the others by distance"""
        done = sorted([c for c in self.cars if c.finish_time is not None], key=lambda c: c.finish_time)
        rest = sorted([c for c in self.cars if c.finish_time is None], key=lambda c: -c.z)
        return done + rest

    def place(self, car):
        return self.ranking().index(car) + 1
