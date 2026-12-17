"""test_core.py: small checks of the rules. Run:  python tests/test_core.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from boost import Boost
from engine import Race
from leaderboard import Leaderboard
from steering import Steering, tilt_from_eyes


def test_tilt_angle():
    level = [0] * 4 + [100, 100, 200, 100] + [0] * 7
    assert abs(tilt_from_eyes(level)) < 1e-6
    right = [0] * 4 + [100, 100, 200, 120] + [0] * 7            # right eye-point lower = tilt to the right
    assert tilt_from_eyes(right) > 5
    swapped = [0] * 4 + [200, 120, 100, 100] + [0] * 7          # the order of the points must not matter
    assert abs(tilt_from_eyes(swapped) - tilt_from_eyes(right)) < 1e-6


def test_steering_straight_and_deadzone():
    s = Steering(alpha=1.0)
    s.calibrate([10.0, 10.2, 9.8, 10.1, 30.0])         # the wild 30 is ignored (median)
    s.feed(10.0)
    assert s.value == 0.0
    s.feed(13.0)                                       # inside the dead zone
    assert s.value == 0.0
    s.feed(40.0)
    assert s.value == 1.0
    s.feed(-30.0)
    assert s.value == -1.0


def test_boost_hysteresis_and_meter():
    b = Boost(alpha=1.0)
    b.feed(0.5)
    assert not b.smiling                               # 0.5 is not enough to switch on
    for _ in range(3):
        b.feed(0.7)
    assert b.smiling
    b.feed(0.5)
    assert b.smiling                                   # 0.5 is not low enough to switch off
    b.feed(0.2)
    assert not b.smiling
    seen_locked = False
    for _ in range(400):
        b.feed(0.9)
        b.update(0.01)
        seen_locked = seen_locked or b.locked
    assert seen_locked                                 # the meter ran out at some point
    b.feed(0.0)
    for _ in range(600):
        b.update(0.01)
    assert b.level > 0.9 and not b.locked              # and filled again


def test_leaderboard():
    path = os.path.join(tempfile.mkdtemp(), "board.json")
    board = Leaderboard(path)
    board.add("A", 50.0)
    assert board.add("B", 40.0) == 1
    assert [e["name"] for e in Leaderboard(path).top()] == ["B", "A"]   # it was saved


def test_race_finishes_and_is_fair():
    r1, r2 = Race([("A", (1, 1, 1))], seed=5), Race([("A", (1, 1, 1))], seed=5)
    assert [o.z for o in r1.obstacles] == [o.z for o in r2.obstacles]    # same seed, same road
    steps = 0
    while r1.state == "racing" and steps < 60 * 200:
        r1.step(1 / 60.0, {0: (0.0, 1.0)})
        steps += 1
    car = r1.humans[0]
    assert car.finish_time is not None and 25 < car.finish_time < 80


def test_dt_independent():
    def run(dt):
        r = Race([("A", (1, 1, 1))], rival=False, seed=5)
        for _ in range(int(10 / dt)):
            r.step(dt, {0: (0.0, 0.0)})
        return r.humans[0].z
    assert abs(run(1 / 30.0) - run(1 / 120.0)) < 15      # same distance at any frame rate


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok  ", name)
