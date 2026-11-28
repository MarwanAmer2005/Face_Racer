"""render_check.py: plays the whole game with no window and saves pictures of every screen.
   python tests/render_check.py          -> pictures go to tests/screens/
It uses a scripted "player" (no camera) so it works everywhere."""
import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import pygame

from common import Reading, SCREEN_H, SCREEN_W
from game import Game

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screens")


class ScriptedSource:
    """two fake players: they swing their heads and smile every few seconds"""
    def __init__(self):
        self.t = 0.0
        self.stamp = 0
        self.lose_face = False
        self.swing = False          # heads stay straight until the race starts

    def update(self, dt):
        self.t += dt
        self.stamp += 1

    def read(self, slot):
        angle = 10 * math.sin(self.t * (0.9 + slot * 0.3)) if self.swing else 0.0
        smile = 0.9 if int(self.t / 3 + slot) % 2 == 0 else 0.1
        return Reading(not (self.lose_face and slot == 1), angle, smile, self.stamp, None)


def shot(screen, name):
    os.makedirs(OUT, exist_ok=True)
    pygame.image.save(screen, os.path.join(OUT, name + ".png"))


def run(game, screen, seconds, until=None, snaps=()):
    n = int(seconds * 60)
    for i in range(n):
        game.source.swing = game.state in ("race", "results")
        game.update(1 / 60.0)
        game.draw(screen)
        for at, name in snaps:
            if i == int(at * 60):
                shot(screen, name)
        if until and until():
            break


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    src = ScriptedSource()
    board = os.path.join(OUT, "test_board.json")
    if os.path.exists(board):
        os.remove(board)               # start with an empty leaderboard
    game = Game(src, players=2, sound=True, board_path=board)
    os.makedirs(OUT, exist_ok=True)
    run(game, screen, 1.0, snaps=[(0.9, "1_title")])
    game.handle_key(pygame.K_SPACE)
    run(game, screen, 0.5, snaps=[(0.3, "2_calibrate")])
    run(game, screen, 3.0, until=lambda: game.state == "countdown")
    run(game, screen, 1.3, snaps=[(0.5, "3_countdown")])
    run(game, screen, 4.0, until=lambda: game.state == "race")
    print("state", game.state)
    run(game, screen, 8.0, snaps=[(2.0, "4_race_a"), (5.0, "5_race_b"), (7.5, "5b_race_c")])
    src.lose_face = True
    run(game, screen, 0.5, snaps=[(0.4, "6_no_face")])
    src.lose_face = False
    run(game, screen, 120.0, until=lambda: game.state == "results")
    print("state", game.state, [(c.name, c.finish_time, c.hits) for c in game.race.cars])
    run(game, screen, 0.3, snaps=[(0.2, "7_results")])
    pygame.quit()


if __name__ == "__main__":
    main()
