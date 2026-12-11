# """main.py: start here.   python main.py   (see README.md for all options)"""
# import argparse
# import sys

# import pygame

# from common import FPS, SCREEN_H, SCREEN_W
# from game import Game


# def parse_args():
#     p = argparse.ArgumentParser(description="Face Racer: steer with your head, smile for speed.")
#     p.add_argument("--camera", type=int, default=0, help="camera number (0 is the first webcam)")
#     p.add_argument("--video", help="use a video file instead of a camera (for testing)")
#     p.add_argument("--keys", action="store_true", help="keyboard mode, no camera needed")
#     p.add_argument("--players", type=int, choices=[1, 2], default=2)
#     p.add_argument("--no-rival", action="store_true", help="race without the computer car")
#     p.add_argument("--names", nargs="+", help="player names, e.g. --names Marwan Ali")
#     p.add_argument("--mute", action="store_true")
#     p.add_argument("--fullscreen", action="store_true")
#     p.add_argument("--seed", type=int, default=7, help="the same seed gives the same road")
#     return p.parse_args()


# def make_source(args):
#     """camera or video if possible, otherwise the keyboard. Returns (source, label)."""
#     if args.keys:
#         from inputs import KeyboardSource
#         return KeyboardSource(args.players), "KEYBOARD"
#     try:
#         from vision import Vision
#         vision = Vision(args.video if args.video else args.camera, players=args.players,
#                         mirror=args.video is None)
#         vision.start()
#         return vision, "CAMERA"
#     except Exception as error:                   # no camera, missing model, ...
#         print("Could not start the camera mode:", error)
#         print("Falling back to keyboard mode (add --keys to skip this message).")
#         from inputs import KeyboardSource
#         return KeyboardSource(args.players), "KEYBOARD"


# def main():
#     args = parse_args()
#     pygame.init()
#     flags = pygame.FULLSCREEN | pygame.SCALED if args.fullscreen else pygame.SCALED
#     screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), flags)
#     pygame.display.set_caption("Face Racer")
#     source, label = make_source(args)
#     names = (args.names or []) + ["Player 1", "Player 2"]
#     game = Game(source, players=args.players, rival=not args.no_rival, names=names[:2],
#                 sound=not args.mute, mode_label=label, seed=args.seed)
#     clock = pygame.time.Clock()
#     while game.running:
#         dt = min(clock.tick(FPS) / 1000.0, 0.05)     # a long pause must not make the cars jump
#         for event in pygame.event.get():
#             if event.type == pygame.QUIT:
#                 game.running = False
#             elif event.type == pygame.KEYDOWN:
#                 game.handle_key(event.key)
#         game.update(dt)
#         game.draw(screen)
#         pygame.display.flip()
#     source.stop()
#     pygame.quit()
#     return 0


# if __name__ == "__main__":
#     sys.exit(main())



# main.py (كامل):

"""main.py: start here.   python main.py   (see README.md for all options)"""
import argparse
import sys

import pygame

from common import FPS, SCREEN_H, SCREEN_W
from game import Game


def parse_args():
    p = argparse.ArgumentParser(description="Face Racer: steer with your head, smile for speed.")
    p.add_argument("--camera", type=int, default=0, help="camera number (0 is the first webcam)")
    p.add_argument("--video", help="use a video file instead of a camera (for testing)")
    p.add_argument("--keys", action="store_true", help="keyboard mode, no camera needed")
    p.add_argument("--players", type=int, choices=[1, 2], default=2)
    p.add_argument("--no-rival", action="store_true", help="race without the computer car")
    p.add_argument("--names", nargs="+", help="player names, e.g. --names Marwan Ali")
    p.add_argument("--tilt", action="store_true", help="smallest version: 1 player, shows LEFT / STRAIGHT / RIGHT")
    p.add_argument("--mute", action="store_true")
    p.add_argument("--fullscreen", action="store_true")
    p.add_argument("--seed", type=int, default=7, help="the same seed gives the same road")
    return p.parse_args()


def make_source(args):
    """camera or video if possible, otherwise the keyboard. Returns (source, label)."""
    if args.keys:
        from inputs import KeyboardSource
        return KeyboardSource(args.players), "KEYBOARD"
    try:
        from vision import Vision
        vision = Vision(args.video if args.video else args.camera, players=args.players,
                        mirror=args.video is None)
        vision.start()
        return vision, "CAMERA"
    except Exception as error:                   # no camera, missing model, ...
        print("Could not start the camera mode:", error)
        print("Falling back to keyboard mode (add --keys to skip this message).")
        from inputs import KeyboardSource
        return KeyboardSource(args.players), "KEYBOARD"


def main():
    args = parse_args()
    pygame.init()
    flags = pygame.FULLSCREEN | pygame.SCALED if args.fullscreen else pygame.SCALED
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), flags)
    pygame.display.set_caption("Face Racer")
    if args.tilt:
        args.players = 1
    source, label = make_source(args)
    names = (args.names or []) + ["Player 1", "Player 2"]
    if args.tilt:
        from tilt_view import TiltView
        game = TiltView(source)
    else:
        game = Game(source, players=args.players, rival=not args.no_rival, names=names[:2],
                    sound=not args.mute, mode_label=label, seed=args.seed)
    clock = pygame.time.Clock()
    while game.running:
        # dt = seconds since the last frame. All movement is speed * dt, so the game speed
        # does not depend on the frame rate. The 0.05 cap stops a big jump after a freeze.
        dt = min(clock.tick(FPS) / 1000.0, 0.05)     # a long pause must not make the cars jump
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game.running = False
            elif event.type == pygame.KEYDOWN:
                game.handle_key(event.key)
        game.update(dt)
        game.draw(screen)
        pygame.display.flip()
    source.stop()
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())