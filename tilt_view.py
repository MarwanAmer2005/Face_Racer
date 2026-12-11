"""tilt_view.py: the smallest working version. One player, no road, no cars.

The screen shows LEFT, STRAIGHT or RIGHT from the head tilt (the same steering code the
game uses). First hold your head straight for a moment: that learns your own straight.
Start it with:   python main.py --tilt        (add --keys to test with the keyboard)
"""
import pygame

from common import STALE_SECONDS, SCREEN_H, SCREEN_W
from design import draw_text
from steering import Steering

SAMPLES = 30                      # camera frames needed to learn the straight position


class TiltView:
    def __init__(self, source):
        self.source = source
        self.steering = Steering()
        self.samples = []
        self.last_stamp = -1
        self.last_new = 0.0
        self.t = 0.0
        self.present = False
        self.running = True

    def label(self):
        """LEFT, STRAIGHT or RIGHT from the steering value (the dead zone gives STRAIGHT)."""
        v = self.steering.value
        return "LEFT" if v < 0 else "RIGHT" if v > 0 else "STRAIGHT"

    def update(self, dt):
        self.t += dt
        if hasattr(self.source, "update"):
            self.source.update(dt)
        r = self.source.read(0)
        if r.stamp != self.last_stamp:
            self.last_stamp, self.last_new = r.stamp, self.t
            if r.present:
                self.steering.feed(r.angle)
                if not self.steering.calibrated:
                    self.samples.append(r.angle)
            elif not self.steering.calibrated:
                self.samples = []
        self.present = r.present and self.t - self.last_new <= STALE_SECONDS
        if not self.steering.calibrated and len(self.samples) >= SAMPLES:
            self.steering.calibrate(self.samples)

    def handle_key(self, key):
        if key == pygame.K_ESCAPE:
            self.running = False
        elif key == pygame.K_c:                      # learn the straight position again
            self.steering.calibrated = False
            self.samples = []

    def draw(self, screen):
        screen.fill((14, 10, 40))
        mid = SCREEN_W // 2
        draw_text(screen, "TILT TEST (1 player)", 34, (mid, 40), (255, 255, 255), "center")
        if not self.steering.calibrated:
            draw_text(screen, "Hold your head straight...  %d / %d" % (len(self.samples), SAMPLES),
                      44, (mid, SCREEN_H // 2), (255, 220, 80), "center")
            return
        if not self.present:
            draw_text(screen, "NO FACE FOUND", 60, (mid, SCREEN_H // 2), (255, 80, 90), "center")
            return
        word = self.label()
        colour = (80, 255, 140) if word == "STRAIGHT" else (255, 200, 40)
        draw_text(screen, word, 150, (mid, SCREEN_H // 2 - 40), colour, "center")
        draw_text(screen, "tilt %+.1f degrees   steering %+.2f" % (self.steering.tilt, self.steering.value),
                  30, (mid, SCREEN_H // 2 + 70), (200, 200, 255), "center")
        bar = pygame.Rect(mid - 300, SCREEN_H // 2 + 130, 600, 28)       # the steering as a bar
        pygame.draw.rect(screen, (40, 36, 90), bar, border_radius=10)
        x = mid + int(self.steering.value * 300)
        pygame.draw.rect(screen, colour, (x - 8, bar.y - 6, 16, bar.height + 12), border_radius=6)
        draw_text(screen, "C = calibrate again   ESC = quit", 22, (mid, SCREEN_H - 30), (150, 150, 200), "center")