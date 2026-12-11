# """common.py: settings and small helpers shared by every part of Face Racer."""
# import math
# import os
# from dataclasses import dataclass, field

# HERE = os.path.dirname(os.path.abspath(__file__))
# MODELS_DIR = os.path.join(HERE, "models")
# YUNET_PATH = os.path.join(MODELS_DIR, "face_detection_yunet_2023mar.onnx")
# SFACE_PATH = os.path.join(MODELS_DIR, "face_recognition_sface_2021dec.onnx")
# FER_PATH = os.path.join(MODELS_DIR, "facial_expression_recognition_mobilefacenet_2022july.onnx")

# # window
# SCREEN_W, SCREEN_H = 1280, 720
# FPS = 60

# # race rules (distances in metres, speeds in metres per second)
# TRACK_LENGTH = 2400.0
# BASE_SPEED = 46.0         # the car drives by itself at this speed
# BOOST_SPEED = 74.0        # top speed while the boost is on
# MAX_STEER_RATE = 1.7      # road-half-widths per second at full tilt
# ROAD_LIMIT = 1.0          # |x| above this means the wheels are on the grass
# CAR_LIMIT = 1.25          # the car can never go further than this
# KMH = 2.8                 # only used to show a nice number on the screen

# # the three head-tilt numbers (degrees)
# TILT_DEADZONE = 4.0       # smaller tilts count as "straight"
# TILT_FULL = 22.0          # this tilt means full steering

# # the smile
# SMILE_ON = 0.60           # smile probability that turns the boost on
# SMILE_OFF = 0.40          # and the lower value that turns it off again
# HAPPY_INDEX = 3           # happy is class number 3 of the 7 expressions

# PLAYER_COLOURS = [(255, 70, 90), (60, 140, 255)]
# RIVAL_COLOUR = (255, 200, 40)


# def clamp(v, lo, hi):
#     return lo if v < lo else hi if v > hi else v


# def lerp(a, b, t):
#     return a + (b - a) * t


# def mix(c1, c2, t):
#     """blend two colours, t=0 gives c1 and t=1 gives c2"""
#     return (int(c1[0] + (c2[0] - c1[0]) * t),
#             int(c1[1] + (c2[1] - c1[1]) * t),
#             int(c1[2] + (c2[2] - c1[2]) * t))


# def road_curve(z):
#     """How far the road bends sideways (in road half-widths) at distance z.
#     Only the picture bends. The physics stay straight and simple."""
#     return 5.0 * math.sin(z / 310.0) + 2.2 * math.sin(z / 133.0 + 1.0)


# @dataclass
# class Reading:
#     """What the camera (or the keyboard) tells us about one player right now."""
#     present: bool = False     # is a face there?
#     angle: float = 0.0        # head tilt in degrees, positive = to the right
#     smile: float = 0.0        # probability of a happy face, 0 to 1
#     stamp: int = 0            # grows by one for every new camera frame
#     thumb: object = None      # small RGB picture of the face, for the HUD




"""common.py: settings and small helpers shared by every part of Face Racer."""
import math
import os
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(HERE, "models")
YUNET_PATH = os.path.join(MODELS_DIR, "face_detection_yunet_2023mar.onnx")
SFACE_PATH = os.path.join(MODELS_DIR, "face_recognition_sface_2021dec.onnx")
FER_PATH = os.path.join(MODELS_DIR, "facial_expression_recognition_mobilefacenet_2022july.onnx")

# window
SCREEN_W, SCREEN_H = 1280, 720
FPS = 60

# race rules (distances in metres, speeds in metres per second)
TRACK_LENGTH = 2400.0
BASE_SPEED = 46.0         # the car drives by itself at this speed
BOOST_SPEED = 74.0        # top speed while the boost is on
MAX_STEER_RATE = 1.7      # road-half-widths per second at full tilt
ROAD_LIMIT = 1.0          # |x| above this means the wheels are on the grass
CAR_LIMIT = 1.25          # the car can never go further than this
KMH = 2.8                 # only used to show a nice number on the screen

# the three head-tilt numbers (degrees)
TILT_DEADZONE = 4.0       # smaller tilts count as "straight"
TILT_FULL = 22.0          # this tilt means full steering

# the smile
SMILE_ON = 0.60           # smile probability that turns the boost on
SMILE_OFF = 0.40          # and the lower value that turns it off again
SMILE_CONFIRM = 3         # this many readings in a row must be above SMILE_ON before the boost fires
STALE_SECONDS = 0.4       # a reading older than this is thrown away (camera stalled or face lost)
HAPPY_INDEX = 3           # happy is class number 3 of the 7 expressions

PLAYER_COLOURS = [(255, 70, 90), (60, 140, 255)]
RIVAL_COLOUR = (255, 200, 40)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    """blend two colours, t=0 gives c1 and t=1 gives c2"""
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def road_curve(z):
    """How far the road bends sideways (in road half-widths) at distance z.
    Only the picture bends. The physics stay straight and simple."""
    return 5.0 * math.sin(z / 310.0) + 2.2 * math.sin(z / 133.0 + 1.0)


@dataclass
class Reading:
    """What the camera (or the keyboard) tells us about one player right now."""
    present: bool = False     # is a face there?
    angle: float = 0.0        # head tilt in degrees, positive = to the right
    smile: float = 0.0        # probability of a happy face, 0 to 1
    stamp: int = 0            # grows by one for every new camera frame
    thumb: object = None      # small RGB picture of the face, for the HUD