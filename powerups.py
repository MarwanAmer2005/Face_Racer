"""powerups.py: the items lying on the road and what they do."""
from common import clamp

KINDS = {
    "nitro": {"label": "NITRO!", "colour": (255, 210, 60)},
    "shield": {"label": "SHIELD!", "colour": (80, 230, 255)},
}


def apply(kind, car, boost):
    """Give the effect of an item to a car (boost = its Boost object, or None for the rival)."""
    if kind == "nitro":
        car.nitro_time = 2.5                 # extra speed for 2.5 seconds
        if boost is not None:
            boost.refill_meter(0.6)          # and some meter back
    elif kind == "shield":
        car.shield = True                    # the next crash does nothing
    car.toast = (KINDS[kind]["label"], 1.2, KINDS[kind]["colour"])


def speed_bonus(car):
    """extra target speed (m/s) from a nitro that is still running"""
    return 16.0 * clamp(car.nitro_time / 0.4, 0.0, 1.0) if car.nitro_time > 0 else 0.0
