# """game.py: puts all the parts together: the screens, the timing and the main rules.

# Screens (states):  title -> calibrate -> countdown -> race -> results -> (again)
# Every frame:  read the inputs -> update the rules (engine) -> draw.
# """
# import math
# import random

# import pygame

# import powerups
# from audio import Audio
# from boost import Boost
# from common import PLAYER_COLOURS, SCREEN_H, SCREEN_W, clamp
# from design import ViewRenderer, draw_text, glow_circle
# from engine import Race
# from leaderboard import Leaderboard
# from steering import Steering

# CALIBRATION_SAMPLES = 30      # camera frames with a face, needed to learn the straight position


# class Game:
#     def __init__(self, source, players=2, rival=True, names=None, sound=True,
#                  board_path=None, mode_label="CAMERA", seed=7):
#         self.source = source
#         self.players = players
#         self.with_rival = rival
#         self.seed = seed
#         self.mode_label = mode_label
#         self.names = names or ["Player 1", "Player 2"]
#         self.audio = Audio(sound)
#         self.board = Leaderboard(board_path) if board_path else Leaderboard()
#         self.view_w = SCREEN_W // players
#         self.renderers = [ViewRenderer(self.view_w, SCREEN_H, seed=i + 3) for i in range(players)]
#         self.surfaces = [pygame.Surface((self.view_w, SCREEN_H)) for _ in range(players)]
#         self.full_renderer = ViewRenderer(SCREEN_W, SCREEN_H)
#         self.full_surface = pygame.Surface((SCREEN_W, SCREEN_H))
#         self.steering = [Steering() for _ in range(players)]
#         self.boosts = [Boost() for _ in range(players)]
#         self.present = [False] * players
#         self.thumbs = [None] * players
#         self.last_stamp = [-1] * players
#         self.samples = [[] for _ in range(players)]
#         self.t = 0.0
#         self.state = "title"
#         self.state_time = 0.0
#         self.count_number = 4
#         self.results = []
#         self.record_rank = {}
#         self.show_debug = False
#         self.fps = 0.0
#         self.running = True
#         self.new_race()
#         self.demo = Race([("demo", PLAYER_COLOURS[0])], rival=True, seed=seed)

#     # ---------------------------------------------------------------- state
#     def new_race(self):
#         entries = [(self.names[i], PLAYER_COLOURS[i]) for i in range(self.players)]
#         self.race = Race(entries, rival=self.with_rival, seed=self.seed)
#         for b in self.boosts:
#             b.level, b.locked, b.power, b.smiling, b.smile, b.active = 1.0, False, 0.0, False, 0.0, False

#     def set_state(self, state):
#         self.state = state
#         self.state_time = 0.0

#     def handle_key(self, key):
#         if key == pygame.K_ESCAPE:
#             self.running = False
#         elif key == pygame.K_F3:
#             self.show_debug = not self.show_debug
#         elif key == pygame.K_c and self.state in ("title", "results", "calibrate"):
#             self.start_calibration()
#         elif key in (pygame.K_SPACE, pygame.K_RETURN):
#             if self.state == "title":
#                 self.start_calibration()
#             elif self.state == "results":
#                 self.start_calibration()

#     def start_calibration(self):
#         self.new_race()
#         self.samples = [[] for _ in range(self.players)]
#         for s in self.steering:
#             s.calibrated = False
#         self.set_state("calibrate")

#     # --------------------------------------------------------------- update
#     def update(self, dt):
#         self.t += dt
#         self.state_time += dt
#         if self.state_time > 0 and dt > 0:
#             self.fps = 0.9 * self.fps + 0.1 / dt if self.fps else 1.0 / dt
#         if hasattr(self.source, "update"):
#             self.source.update(dt)
#         self._read_inputs(dt)
#         if self.state in ("title", "results"):
#             self.demo.humans[0].z = (self.demo.humans[0].z + 38 * dt) % 1800
#             self.demo.humans[0].x = 0.45 * math.sin(self.t * 0.8)
#             self.demo.humans[0].steer = 0.4 * math.cos(self.t * 0.8)
#         elif self.state == "calibrate":
#             self._calibrate()
#         elif self.state == "countdown":
#             self._countdown(dt)
#         elif self.state == "race":
#             self._race(dt)

#     def _read_inputs(self, dt):
#         for slot in range(self.players):
#             r = self.source.read(slot)
#             self.present[slot] = r.present
#             if r.stamp != self.last_stamp[slot]:        # a NEW camera frame
#                 self.last_stamp[slot] = r.stamp
#                 if r.present:
#                     self.steering[slot].feed(r.angle)
#                     self.boosts[slot].feed(r.smile)
#                     self.thumbs[slot] = r.thumb
#                     if self.state == "calibrate":
#                         self.samples[slot].append(r.angle)
#                 elif self.state == "calibrate":
#                     self.samples[slot] = []              # lost the face: start this player again
#             if not r.present:
#                 self.steering[slot].relax(dt)
#                 self.thumbs[slot] = None

#     def _calibrate(self):
#         for slot in range(self.players):
#             if not self.steering[slot].calibrated and len(self.samples[slot]) >= CALIBRATION_SAMPLES:
#                 self.steering[slot].calibrate(self.samples[slot])
#         if all(s.calibrated for s in self.steering) and self.state_time > 1.5:
#             self.count_number = 4
#             self.set_state("countdown")

#     def _countdown(self, dt):
#         number = 3 - int(self.state_time)               # 3, 2, 1, then 0 = GO
#         number = max(number, 0)
#         if number != self.count_number:
#             self.count_number = number
#             self.audio.play("go" if number == 0 else "beep")
#         for b in self.boosts:
#             b.update(dt, True)
#         if self.state_time >= 3.8:
#             self.set_state("race")

#     def _race(self, dt):
#         controls = {}
#         for slot in range(self.players):
#             boost = self.boosts[slot]
#             was_active = boost.active
#             boost.update(dt, self.present[slot])
#             if boost.active and not was_active:
#                 self.audio.play("boost")
#             steer = self.steering[slot].value if self.present[slot] else 0.0
#             controls[slot] = (steer, boost.power)
#         self.race.step(dt, controls)
#         for kind, car, extra in self.race.events:
#             if kind == "hit":
#                 self.audio.play("crash")
#                 if car.human:
#                     self.renderers[car.slot].add_burst(self.view_w / 2 + car.x * 200, SCREEN_H * 0.7, (255, 150, 60))
#             elif kind == "item":
#                 if extra == "shield_break":
#                     self.audio.play("crash")
#                 else:
#                     boost = self.boosts[car.slot] if car.human else None
#                     powerups.apply(extra, car, boost)
#                     if car.human:
#                         self.audio.play("item")
#             elif kind == "finish" and car.human:
#                 self.audio.play("finish")
#         if self.race.state == "done":
#             self._finish()

#     def _finish(self):
#         self.results = self.race.ranking()
#         for car in self.race.cars:
#             car.toast = None
#         self.record_rank = {}
#         for car in self.race.humans:
#             if car.finish_time is not None:
#                 self.record_rank[car.name] = self.board.add(car.name, car.finish_time)
#         self.set_state("results")

#     # ----------------------------------------------------------------- draw
#     def _info(self, slot):
#         b, s = self.boosts[slot], self.steering[slot]
#         return {"name": self.names[slot], "colour": PLAYER_COLOURS[slot], "steer": s.value,
#                 "smile": b.smile, "meter": b.level, "locked": b.locked,
#                 "thumb": self.thumbs[slot], "present": self.present[slot]}

#     def draw(self, screen):
#         screen.fill((0, 0, 0))
#         if self.state in ("title", "results"):
#             # menu screens use the clean demo road behind them: no race HUD can show through
#             car = self.demo.humans[0]
#             self.full_renderer.draw(self.full_surface, self.demo, car, self.t, 1 / 60.0, self._demo_info())
#             screen.blit(self.full_surface, (0, 0))
#             if self.state == "title":
#                 self._overlay_title(screen)
#             else:
#                 self._overlay_results(screen)
#         else:
#             for slot in range(self.players):
#                 car = self.race.humans[slot]
#                 self.renderers[slot].draw(self.surfaces[slot], self.race, car, self.t, 1 / 60.0, self._info(slot))
#                 shake = int(10 * car.hit_flash / 0.35)
#                 dx = random.randint(-shake, shake) if shake else 0
#                 dy = random.randint(-shake, shake) if shake else 0
#                 screen.blit(self.surfaces[slot], (slot * self.view_w + dx, dy))
#             if self.players == 2:
#                 pygame.draw.rect(screen, (255, 80, 200), (SCREEN_W // 2 - 3, 0, 6, SCREEN_H))
#                 pygame.draw.rect(screen, (80, 220, 255), (SCREEN_W // 2 - 1, 0, 2, SCREEN_H))
#             self.full_renderer.draw_progress(screen, self.race, SCREEN_W)
#             if self.state == "calibrate":
#                 self._overlay_calibrate(screen)
#             elif self.state == "countdown":
#                 self._overlay_countdown(screen)
#             elif self.state == "race" and self.state_time < 1.0:
#                 self._big(screen, "GO!", (80, 255, 140), 1.0 - self.state_time)
#         if self.show_debug:
#             vision_ms = getattr(self.source, "frame_ms", 0.0)
#             draw_text(screen, "fps %d   vision %d ms" % (self.fps, vision_ms), 18, (10, SCREEN_H - 24), (255, 255, 0))

#     def _demo_info(self):
#         return {"name": "demo", "colour": PLAYER_COLOURS[0], "steer": 0.0, "smile": 0.0, "meter": 1.0,
#                 "locked": False, "thumb": None, "present": True, "hud": False}

#     def _dim(self, screen, alpha=150):
#         shade = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
#         shade.fill((6, 4, 24, alpha))
#         screen.blit(shade, (0, 0))

#     def _big(self, screen, text, colour, fade=1.0):
#         size = int(150 + 60 * (1.0 - clamp(fade, 0, 1)))
#         glow_circle(screen, colour, (SCREEN_W // 2, SCREEN_H // 2 - 40), 90, int(90 * clamp(fade, 0, 1)))
#         draw_text(screen, text, size, (SCREEN_W // 2, SCREEN_H // 2 - 40), colour, "center")

#     def _overlay_title(self, screen):
#         self._dim(screen, 120)
#         cx = SCREEN_W // 2
#         glow_circle(screen, (255, 80, 200), (cx, 170), 160, 60)
#         draw_text(screen, "FACE RACER", 120, (cx, 150), (255, 255, 255), "center")
#         draw_text(screen, "STEER WITH YOUR HEAD   -   SMILE FOR SPEED", 30, (cx, 245), (120, 230, 255), "center")
#         rows = [("Tilt your head left / right", "steer"), ("Smile", "boost (the meter drains, then refills)"),
#                 ("Grab the glowing orbs", "nitro and shield"), ("First car over the line", "wins")]
#         for i, (a, b) in enumerate(rows):
#             draw_text(screen, a, 28, (cx - 20, 330 + i * 40), (255, 220, 120), "topright")
#             draw_text(screen, b, 28, (cx + 20, 330 + i * 40), (255, 255, 255), "topleft")
#         if self.mode_label == "KEYBOARD":
#             draw_text(screen, "KEYBOARD MODE   P1: A / D + W      P2: LEFT / RIGHT + UP", 22, (cx, 520), (200, 200, 255), "center")
#         else:
#             draw_text(screen, "CAMERA MODE   player 1 sits on the left, player 2 on the right", 22, (cx, 520), (200, 200, 255), "center")
#         if int(self.t * 2) % 2 == 0:
#             draw_text(screen, "PRESS SPACE TO START", 44, (cx, 600), (255, 255, 255), "center")
#         draw_text(screen, "C calibrate   F3 debug   ESC quit", 18, (cx, 670), (160, 160, 200), "center")

#     def _overlay_calibrate(self, screen):
#         self._dim(screen, 120)
#         for slot in range(self.players):
#             cx = slot * self.view_w + self.view_w // 2
#             name = self.names[slot]
#             if self.steering[slot].calibrated:
#                 draw_text(screen, name + ": READY", 40, (cx, 300), (80, 255, 140), "center")
#                 continue
#             draw_text(screen, name, 36, (cx, 230), PLAYER_COLOURS[slot], "center")
#             if not self.present[slot]:
#                 draw_text(screen, "Move into the camera", 34, (cx, 300), (255, 110, 110), "center")
#             else:
#                 draw_text(screen, "Hold your head STRAIGHT", 34, (cx, 300), (255, 255, 255), "center")
#                 draw_text(screen, "and look at the screen", 26, (cx, 340), (200, 200, 255), "center")
#             frac = clamp(len(self.samples[slot]) / float(CALIBRATION_SAMPLES), 0, 1)
#             bar = pygame.Rect(0, 0, self.view_w * 0.6, 22)
#             bar.center = (cx, 400)
#             pygame.draw.rect(screen, (30, 30, 70), bar, border_radius=11)
#             if frac > 0.02:
#                 pygame.draw.rect(screen, PLAYER_COLOURS[slot], (bar.x, bar.y, bar.w * frac, bar.h), border_radius=11)

#     def _overlay_countdown(self, screen):
#         number = self.count_number
#         if number == 4:
#             number = 3
#         frac = 1.0 - (self.state_time % 1.0)
#         if number == 0:
#             self._big(screen, "GO!", (80, 255, 140), frac)
#         else:
#             self._big(screen, str(number), (255, 220, 90), frac)

#     def _overlay_results(self, screen):
#         self._dim(screen, 170)
#         cx = SCREEN_W // 2
#         winner = self.results[0] if self.results else None
#         title = "%s WINS!" % winner.name.upper() if winner and winner.finish_time is not None else "RACE OVER"
#         glow_circle(screen, (255, 210, 70), (cx, 100), 130, 60)
#         draw_text(screen, title, 84, (cx, 90), (255, 220, 90), "center")
#         y = 170
#         for i, car in enumerate(self.results):
#             t = "%.2f s" % car.finish_time if car.finish_time is not None else "DNF"
#             draw_text(screen, "%d." % (i + 1), 34, (cx - 330, y), (255, 255, 255), "topleft")
#             pygame.draw.circle(screen, car.colour, (cx - 250, y + 18), 12)
#             draw_text(screen, car.name, 34, (cx - 220, y), (255, 255, 255), "topleft")
#             draw_text(screen, t, 34, (cx + 230, y), (255, 255, 255), "topright")
#             draw_text(screen, "%d crashes" % car.hits, 22, (cx + 450, y + 8), (255, 150, 120), "topright")
#             y += 48
#         y += 20
#         draw_text(screen, "BEST TIMES", 32, (cx, y), (120, 230, 255), "midtop")
#         y += 46
#         for i, e in enumerate(self.board.top(5)):
#             draw_text(screen, "%d.  %s" % (i + 1, e["name"]), 26, (cx - 200, y), (255, 255, 255), "topleft")
#             draw_text(screen, "%.2f s" % e["time"], 26, (cx + 200, y), (255, 255, 255), "topright")
#             y += 34
#         for name, rank in self.record_rank.items():
#             if rank == 1:
#                 draw_text(screen, "NEW RECORD: " + name, 28, (cx, SCREEN_H - 110), (255, 220, 90), "center")
#                 break
#         draw_text(screen, "SPACE: race again     C: calibrate again     ESC: quit", 24, (cx, SCREEN_H - 50), (200, 200, 255), "center")





"""game.py: puts all the parts together: the screens, the timing and the main rules.

Screens (states):  title -> calibrate -> countdown -> race -> results -> (again)
Every frame:  read the inputs -> update the rules (engine) -> draw.
"""
import math
import random

import pygame

import powerups
from audio import Audio
from boost import Boost
from common import PLAYER_COLOURS, SCREEN_H, SCREEN_W, STALE_SECONDS, Reading, clamp
from design import ViewRenderer, draw_text, glow_circle
from engine import Race
from leaderboard import Leaderboard
from steering import Steering

CALIBRATION_SAMPLES = 30      # camera frames with a face, needed to learn the straight position


class Game:
    def __init__(self, source, players=2, rival=True, names=None, sound=True,
                 board_path=None, mode_label="CAMERA", seed=7):
        self.source = source
        self.players = players
        self.with_rival = rival
        self.seed = seed
        self.mode_label = mode_label
        self.names = names or ["Player 1", "Player 2"]
        self.audio = Audio(sound)
        self.board = Leaderboard(board_path) if board_path else Leaderboard()
        self.view_w = SCREEN_W // players
        self.renderers = [ViewRenderer(self.view_w, SCREEN_H, seed=i + 3) for i in range(players)]
        self.surfaces = [pygame.Surface((self.view_w, SCREEN_H)) for _ in range(players)]
        self.full_renderer = ViewRenderer(SCREEN_W, SCREEN_H)
        self.full_surface = pygame.Surface((SCREEN_W, SCREEN_H))
        self.steering = [Steering() for _ in range(players)]
        self.boosts = [Boost() for _ in range(players)]
        self.present = [False] * players
        self.thumbs = [None] * players
        self.last_stamp = [-1] * players
        self.last_new = [0.0] * players          # game time of the last new camera frame
        self.samples = [[] for _ in range(players)]
        self.t = 0.0
        self.state = "title"
        self.state_time = 0.0
        self.count_number = 4
        self.results = []
        self.record_rank = {}
        self.show_debug = False
        self.fps = 0.0
        self.running = True
        self.new_race()
        self.demo = Race([("demo", PLAYER_COLOURS[0])], rival=True, seed=seed)

    # ---------------------------------------------------------------- state
    def new_race(self):
        entries = [(self.names[i], PLAYER_COLOURS[i]) for i in range(self.players)]
        self.race = Race(entries, rival=self.with_rival, seed=self.seed)
        for b in self.boosts:
            b.level, b.locked, b.power, b.smiling, b.smile, b.active = 1.0, False, 0.0, False, 0.0, False

    def set_state(self, state):
        self.state = state
        self.state_time = 0.0

    def handle_key(self, key):
        if key == pygame.K_ESCAPE:
            self.running = False
        elif key == pygame.K_F3:
            self.show_debug = not self.show_debug
        elif key == pygame.K_c and self.state in ("title", "results", "calibrate"):
            self.start_calibration()
        elif key in (pygame.K_SPACE, pygame.K_RETURN):
            if self.state == "title":
                self.start_calibration()
            elif self.state == "results":
                self.start_calibration()

    def start_calibration(self):
        self.new_race()
        self.samples = [[] for _ in range(self.players)]
        for s in self.steering:
            s.calibrated = False
        self.set_state("calibrate")

    # --------------------------------------------------------------- update
    def update(self, dt):
        self.t += dt
        self.state_time += dt
        if self.state_time > 0 and dt > 0:
            self.fps = 0.9 * self.fps + 0.1 / dt if self.fps else 1.0 / dt
        if hasattr(self.source, "update"):
            self.source.update(dt)
        self._read_inputs(dt)
        if self.state in ("title", "results"):
            self.demo.humans[0].z = (self.demo.humans[0].z + 38 * dt) % 1800
            self.demo.humans[0].x = 0.45 * math.sin(self.t * 0.8)
            self.demo.humans[0].steer = 0.4 * math.cos(self.t * 0.8)
        elif self.state == "calibrate":
            self._calibrate()
        elif self.state == "countdown":
            self._countdown(dt)
        elif self.state == "race":
            self._race(dt)

    def _read_inputs(self, dt):
        """Read the newest camera numbers. The camera runs at its own speed in another thread,
        so a reading is only used once (when its stamp is new). A face that is lost, or a
        camera that stops sending pictures for STALE_SECONDS, counts as NO FACE: the car then
        gets NEUTRAL controls (straight, no boost) and the screen says NO FACE FOUND."""
        for slot in range(self.players):
            r = self.source.read(slot)
            if r.stamp != self.last_stamp[slot]:        # a NEW camera frame
                self.last_new[slot] = self.t
            fresh = self.t - self.last_new[slot] <= STALE_SECONDS
            r = r if fresh else Reading(False, 0.0, 0.0, r.stamp, None)
            self.present[slot] = r.present
            if r.stamp != self.last_stamp[slot]:
                self.last_stamp[slot] = r.stamp
                if r.present:
                    self.steering[slot].feed(r.angle)
                    self.boosts[slot].feed(r.smile)
                    self.thumbs[slot] = r.thumb
                    if self.state == "calibrate":
                        self.samples[slot].append(r.angle)
                elif self.state == "calibrate":
                    self.samples[slot] = []              # lost the face: start this player again
            if not r.present:
                self.steering[slot].relax(dt)
                self.thumbs[slot] = None

    def _calibrate(self):
        for slot in range(self.players):
            if not self.steering[slot].calibrated and len(self.samples[slot]) >= CALIBRATION_SAMPLES:
                self.steering[slot].calibrate(self.samples[slot])
        if all(s.calibrated for s in self.steering) and self.state_time > 1.5:
            self.count_number = 4
            self.set_state("countdown")

    def _countdown(self, dt):
        number = 3 - int(self.state_time)               # 3, 2, 1, then 0 = GO
        number = max(number, 0)
        if number != self.count_number:
            self.count_number = number
            self.audio.play("go" if number == 0 else "beep")
        for b in self.boosts:
            b.update(dt, True)
        if self.state_time >= 3.8:
            self.set_state("race")

    def _race(self, dt):
        controls = {}
        # dt = real seconds since the last frame: every speed below is "per second", so the
        # race is equally fast at 20 fps and at 60 fps (see engine.py)
        for slot in range(self.players):
            boost = self.boosts[slot]
            was_active = boost.active
            boost.update(dt, self.present[slot])
            if boost.active and not was_active:
                self.audio.play("boost")
            steer = self.steering[slot].value if self.present[slot] else 0.0   # no face = neutral
            controls[slot] = (steer, boost.power)
        self.race.step(dt, controls)
        for kind, car, extra in self.race.events:
            if kind == "hit":
                self.audio.play("crash")
                if car.human:
                    self.renderers[car.slot].add_burst(self.view_w / 2 + car.x * 200, SCREEN_H * 0.7, (255, 150, 60))
            elif kind == "item":
                if extra == "shield_break":
                    self.audio.play("crash")
                else:
                    boost = self.boosts[car.slot] if car.human else None
                    powerups.apply(extra, car, boost)
                    if car.human:
                        self.audio.play("item")
            elif kind == "finish" and car.human:
                self.audio.play("finish")
        if self.race.state == "done":
            self._finish()

    def _finish(self):
        self.results = self.race.ranking()
        for car in self.race.cars:
            car.toast = None
        self.record_rank = {}
        for car in self.race.humans:
            if car.finish_time is not None:
                self.record_rank[car.name] = self.board.add(car.name, car.finish_time)
        self.set_state("results")

    # ----------------------------------------------------------------- draw
    def _info(self, slot):
        b, s = self.boosts[slot], self.steering[slot]
        return {"name": self.names[slot], "colour": PLAYER_COLOURS[slot], "steer": s.value,
                "smile": b.smile, "meter": b.level, "locked": b.locked,
                "thumb": self.thumbs[slot], "present": self.present[slot]}

    def draw(self, screen):
        screen.fill((0, 0, 0))
        if self.state in ("title", "results"):
            # menu screens use the clean demo road behind them: no race HUD can show through
            car = self.demo.humans[0]
            self.full_renderer.draw(self.full_surface, self.demo, car, self.t, 1 / 60.0, self._demo_info())
            screen.blit(self.full_surface, (0, 0))
            if self.state == "title":
                self._overlay_title(screen)
            else:
                self._overlay_results(screen)
        else:
            for slot in range(self.players):
                car = self.race.humans[slot]
                self.renderers[slot].draw(self.surfaces[slot], self.race, car, self.t, 1 / 60.0, self._info(slot))
                shake = int(10 * car.hit_flash / 0.35)
                dx = random.randint(-shake, shake) if shake else 0
                dy = random.randint(-shake, shake) if shake else 0
                screen.blit(self.surfaces[slot], (slot * self.view_w + dx, dy))
            if self.players == 2:
                pygame.draw.rect(screen, (255, 80, 200), (SCREEN_W // 2 - 3, 0, 6, SCREEN_H))
                pygame.draw.rect(screen, (80, 220, 255), (SCREEN_W // 2 - 1, 0, 2, SCREEN_H))
            self.full_renderer.draw_progress(screen, self.race, SCREEN_W)
            if self.state == "calibrate":
                self._overlay_calibrate(screen)
            elif self.state == "countdown":
                self._overlay_countdown(screen)
            elif self.state == "race" and self.state_time < 1.0:
                self._big(screen, "GO!", (80, 255, 140), 1.0 - self.state_time)
        if self.show_debug:
            vision_ms = getattr(self.source, "frame_ms", 0.0)
            draw_text(screen, "fps %d   vision %d ms" % (self.fps, vision_ms), 18, (10, SCREEN_H - 24), (255, 255, 0))

    def _demo_info(self):
        return {"name": "demo", "colour": PLAYER_COLOURS[0], "steer": 0.0, "smile": 0.0, "meter": 1.0,
                "locked": False, "thumb": None, "present": True, "hud": False}

    def _dim(self, screen, alpha=150):
        shade = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        shade.fill((6, 4, 24, alpha))
        screen.blit(shade, (0, 0))

    def _big(self, screen, text, colour, fade=1.0):
        size = int(150 + 60 * (1.0 - clamp(fade, 0, 1)))
        glow_circle(screen, colour, (SCREEN_W // 2, SCREEN_H // 2 - 40), 90, int(90 * clamp(fade, 0, 1)))
        draw_text(screen, text, size, (SCREEN_W // 2, SCREEN_H // 2 - 40), colour, "center")

    def _overlay_title(self, screen):
        self._dim(screen, 120)
        cx = SCREEN_W // 2
        glow_circle(screen, (255, 80, 200), (cx, 170), 160, 60)
        draw_text(screen, "FACE RACER", 120, (cx, 150), (255, 255, 255), "center")
        draw_text(screen, "STEER WITH YOUR HEAD   -   SMILE FOR SPEED", 30, (cx, 245), (120, 230, 255), "center")
        rows = [("Tilt your head left / right", "steer"), ("Smile", "boost (the meter drains, then refills)"),
                ("Grab the glowing orbs", "nitro and shield"), ("First car over the line", "wins")]
        for i, (a, b) in enumerate(rows):
            draw_text(screen, a, 28, (cx - 20, 330 + i * 40), (255, 220, 120), "topright")
            draw_text(screen, b, 28, (cx + 20, 330 + i * 40), (255, 255, 255), "topleft")
        if self.mode_label == "KEYBOARD":
            draw_text(screen, "KEYBOARD MODE   P1: A / D + W      P2: LEFT / RIGHT + UP", 22, (cx, 520), (200, 200, 255), "center")
        else:
            draw_text(screen, "CAMERA MODE   player 1 sits on the left, player 2 on the right", 22, (cx, 520), (200, 200, 255), "center")
        if int(self.t * 2) % 2 == 0:
            draw_text(screen, "PRESS SPACE TO START", 44, (cx, 600), (255, 255, 255), "center")
        draw_text(screen, "C calibrate   F3 debug   ESC quit", 18, (cx, 670), (160, 160, 200), "center")

    def _overlay_calibrate(self, screen):
        self._dim(screen, 120)
        for slot in range(self.players):
            cx = slot * self.view_w + self.view_w // 2
            name = self.names[slot]
            if self.steering[slot].calibrated:
                draw_text(screen, name + ": READY", 40, (cx, 300), (80, 255, 140), "center")
                continue
            draw_text(screen, name, 36, (cx, 230), PLAYER_COLOURS[slot], "center")
            if not self.present[slot]:
                draw_text(screen, "Move into the camera", 34, (cx, 300), (255, 110, 110), "center")
            else:
                draw_text(screen, "Hold your head STRAIGHT", 34, (cx, 300), (255, 255, 255), "center")
                draw_text(screen, "and look at the screen", 26, (cx, 340), (200, 200, 255), "center")
            frac = clamp(len(self.samples[slot]) / float(CALIBRATION_SAMPLES), 0, 1)
            bar = pygame.Rect(0, 0, self.view_w * 0.6, 22)
            bar.center = (cx, 400)
            pygame.draw.rect(screen, (30, 30, 70), bar, border_radius=11)
            if frac > 0.02:
                pygame.draw.rect(screen, PLAYER_COLOURS[slot], (bar.x, bar.y, bar.w * frac, bar.h), border_radius=11)

    def _overlay_countdown(self, screen):
        number = self.count_number
        if number == 4:
            number = 3
        frac = 1.0 - (self.state_time % 1.0)
        if number == 0:
            self._big(screen, "GO!", (80, 255, 140), frac)
        else:
            self._big(screen, str(number), (255, 220, 90), frac)

    def _overlay_results(self, screen):
        self._dim(screen, 170)
        cx = SCREEN_W // 2
        winner = self.results[0] if self.results else None
        title = "%s WINS!" % winner.name.upper() if winner and winner.finish_time is not None else "RACE OVER"
        glow_circle(screen, (255, 210, 70), (cx, 100), 130, 60)
        draw_text(screen, title, 84, (cx, 90), (255, 220, 90), "center")
        y = 170
        for i, car in enumerate(self.results):
            t = "%.2f s" % car.finish_time if car.finish_time is not None else "DNF"
            draw_text(screen, "%d." % (i + 1), 34, (cx - 330, y), (255, 255, 255), "topleft")
            pygame.draw.circle(screen, car.colour, (cx - 250, y + 18), 12)
            draw_text(screen, car.name, 34, (cx - 220, y), (255, 255, 255), "topleft")
            draw_text(screen, t, 34, (cx + 230, y), (255, 255, 255), "topright")
            draw_text(screen, "%d crashes" % car.hits, 22, (cx + 450, y + 8), (255, 150, 120), "topright")
            y += 48
        y += 20
        draw_text(screen, "BEST TIMES", 32, (cx, y), (120, 230, 255), "midtop")
        y += 46
        for i, e in enumerate(self.board.top(5)):
            draw_text(screen, "%d.  %s" % (i + 1, e["name"]), 26, (cx - 200, y), (255, 255, 255), "topleft")
            draw_text(screen, "%.2f s" % e["time"], 26, (cx + 200, y), (255, 255, 255), "topright")
            y += 34
        for name, rank in self.record_rank.items():
            if rank == 1:
                draw_text(screen, "NEW RECORD: " + name, 28, (cx, SCREEN_H - 110), (255, 220, 90), "center")
                break
        draw_text(screen, "SPACE: race again     C: calibrate again     ESC: quit", 24, (cx, SCREEN_H - 50), (200, 200, 255), "center")
