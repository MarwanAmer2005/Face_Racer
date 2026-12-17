




"""Draw the road, cars, obstacles and player information using Pygame."""
import math
from functools import lru_cache

import pygame

from common import KMH, TRACK_LENGTH, clamp, mix, road_curve

D0 = 3.5              # camera depth at the bottom of the screen
CAR_DEPTH = 4.6       # leave the whole player car above the HUD
FAR = 320.0
WHITE = (245, 245, 255)
PANEL = (18, 18, 38)


@lru_cache(maxsize=64)
def font(size, bold=True):
    return pygame.font.SysFont("arial,segoeui,verdana,dejavusans", size, bold=bold)


def draw_text(surf, text, size, pos, colour=WHITE, anchor="topleft", shadow=True):
    img = font(size).render(str(text), True, colour)
    rect = img.get_rect(**{anchor: pos})
    if shadow:
        surf.blit(font(size).render(str(text), True, (0, 0, 0)), rect.move(2, 2))
    surf.blit(img, rect)
    return rect


def glow_circle(surf, colour, centre, radius, strength=90):
    """A simple glow used by the menu screens."""
    r = max(1, int(radius))
    glow = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
    pygame.draw.circle(glow, (*colour, int(clamp(strength, 0, 255))), (r, r), r)
    surf.blit(glow, (int(centre[0] - r), int(centre[1] - r)))


def draw_car(surf, cx, by, w, colour, lean=0, flame=0, shield=False, brake=False, flash=False):
    """Draw a car from behind: wheels, body, window and lights."""
    if w < 3:
        return
    body = WHITE if flash else colour
    for side in (-1, 1):
        x = cx + side * 0.39 * w
        pygame.draw.rect(surf, (20, 20, 25), (x - 0.12*w, by - 0.32*w, 0.24*w, 0.32*w))
        if flame > 0.05:
            pygame.draw.polygon(surf, (255, 160, 45), [(x-0.08*w, by-0.1*w),
                (x+0.08*w, by-0.1*w), (x, by+0.40*w*flame)])
    pygame.draw.rect(surf, body, (cx-0.5*w, by-0.36*w, w, 0.28*w), border_radius=max(1, int(w*0.06)))
    top = cx + lean * 0.06 * w
    pygame.draw.polygon(surf, mix(body, (0, 0, 0), 0.25), [
        (cx-0.40*w, by-0.36*w), (cx+0.40*w, by-0.36*w),
        (top+0.26*w, by-0.62*w), (top-0.26*w, by-0.62*w)])
    pygame.draw.rect(surf, (105, 190, 225), (top-0.23*w, by-0.57*w, 0.46*w, 0.17*w))
    tail = (255, 190, 130) if brake else (255, 45, 60)
    for side in (-1, 1):
        pygame.draw.rect(surf, tail, (cx+side*0.32*w-0.1*w, by-0.29*w, 0.2*w, 0.1*w))
    if shield:
        pygame.draw.ellipse(surf, (90, 240, 255), (cx-0.66*w, by-0.75*w, 1.32*w, 0.85*w), 2)


def draw_obstacle(surf, x, y, s, kind):
    if s < 3:
        return
    if kind == "cone":
        pygame.draw.polygon(surf, (255, 125, 30), [(x-s/2, y), (x+s/2, y), (x, y-1.5*s)])
        pygame.draw.line(surf, WHITE, (x-s/4, y-s/2), (x+s/4, y-s/2), max(1, int(s/5)))
    elif kind == "barrel":
        pygame.draw.rect(surf, (200, 40, 45), (x-s/2, y-1.3*s, s, 1.3*s))
        pygame.draw.rect(surf, WHITE, (x-s/2, y-0.8*s, s, 0.2*s))
    else:  # road block
        pygame.draw.rect(surf, (220, 65, 65), (x-s, y-0.9*s, 2*s, 0.9*s))
        pygame.draw.rect(surf, WHITE, (x-s, y-0.55*s, 2*s, 0.2*s))


def draw_item(surf, x, y, s, kind, t):
    """Yellow = nitro, blue = shield."""
    if s < 3:
        return
    y -= s * (1.4 + 0.1 * math.sin(t * 5))
    colour = (255, 220, 60) if kind == "nitro" else (80, 230, 255)
    pygame.draw.circle(surf, colour, (int(x), int(y)), int(s * 0.9))
    draw_text(surf, "N" if kind == "nitro" else "S", max(7, int(s)), (x, y), PANEL, "center", False)


class ViewRenderer:
    def __init__(self, w, h, seed=3):
        self.w, self.h = w, h
        self.hz = int(h * 0.36)
        self.road_half = 0.46
        self.flash_time = 0
        self.flash_colour = (255, 100, 50)
        # Draw the sunset once, instead of recreating it every frame.
        self.sky = pygame.Surface((w, self.hz))
        for y in range(self.hz):
            colour = mix((24, 18, 65), (160, 75, 130), y / self.hz)
            pygame.draw.line(self.sky, colour, (0, y), (w, y))
        pygame.draw.circle(self.sky, (255, 174, 95), (w//2, self.hz-36), 68)

    def road_width(self, p, fov=1.0):
        return p * self.w * self.road_half * fov

    def project(self, z, x, pos, fov=1.0):
        """Convert a world position into a screen position and scale."""
        depth = z - pos + CAR_DEPTH
        if not D0 + 0.1 <= depth <= FAR:
            return None
        p = D0 / depth
        rw = self.road_width(p, fov)
        sx = self.w / 2 + (x + road_curve(z) - road_curve(pos)) * rw
        y = self.hz + (self.h - self.hz) * p
        return sx, y, rw, depth

    def _draw_road(self, surf, pos, fov):
        surf.blit(self.sky, (0, 0))
        pygame.draw.rect(surf, (38, 110, 83), (0, self.hz, self.w, self.h-self.hz))
        # Near rows are wide; far rows are narrow.
        for y in range(self.hz + 1, self.h, 3):
            p = (y - self.hz) / (self.h - self.hz)
            depth = D0 / p
            if depth > FAR:
                continue
            z = pos + depth - CAR_DEPTH
            rw = self.road_width(p, fov)
            x = self.w / 2 + (road_curve(z) - road_curve(pos)) * rw
            band = int(z // 14) % 2
            grass = (39, 118, 88) if band else (31, 102, 78)
            edge = (230, 58, 76) if band else WHITE
            asphalt = (69, 69, 88) if band else (61, 61, 80)
            pygame.draw.rect(surf, grass, (0, y, self.w, 3))
            pygame.draw.rect(surf, edge, (x-rw*1.1, y, rw*2.2, 3))
            pygame.draw.rect(surf, asphalt, (x-rw, y, rw*2, 3))
            if TRACK_LENGTH <= z < TRACK_LENGTH + 7:
                for c in range(10):
                    col = WHITE if (c + int((z-TRACK_LENGTH)//3.5)) % 2 else PANEL
                    pygame.draw.rect(surf, col, (x-rw+c*rw/5, y, rw/5+1, 3))
            elif int(z // 9) % 2 == 0:
                pygame.draw.rect(surf, WHITE, (x-rw*0.015, y, max(1, rw*0.03), 3))

    def add_burst(self, x, y, colour, n=22):
        """Crash feedback. The arguments stay compatible with game.py."""
        self.flash_time = 0.25
        self.flash_colour = colour

    def draw(self, surf, race, car, t, dt, info):
        pos = car.z
        fov = 1 + 0.07 * car.boost_power
        self._draw_road(surf, pos, fov)
        sprites = []
        # Collect visible objects, then draw far objects first.
        for kind, objects in (("obstacle", race.obstacles), ("item", race.items), ("car", race.cars)):
            for i, obj in enumerate(objects):
                if kind == "item" and ("item", i) in car.taken:
                    continue
                projection = self.project(obj.z, obj.x, pos, fov)
                if projection:
                    sprites.append((projection, kind, obj))
        sprites.sort(key=lambda sprite: -sprite[0][3])
        for (x, y, rw, depth), kind, obj in sprites:
            if kind == "obstacle":
                draw_obstacle(surf, x, y, rw * 0.13, obj.kind)
            elif kind == "item":
                draw_item(surf, x, y, rw * 0.11, obj.kind, t)
            else:
                blink = obj is car and obj.invulnerable > 0 and int(t*18) % 2 == 0
                if not blink:
                    flame = max(obj.boost_power, 0.6 if obj.nitro_time > 0 else 0)
                    draw_car(surf, x, y, rw*0.4, obj.colour, obj.steer,
                             flame, obj.shield, obj.hit_flash > 0, obj.hit_flash > 0.2)
        if self.flash_time > 0:
            pygame.draw.rect(surf, self.flash_colour, surf.get_rect(), 6)
            self.flash_time = max(0, self.flash_time - dt)
        if info.get("hud", True):
            self._hud(surf, car, race, info)

    @staticmethod
    def _bar(surf, x, y, w, value, colour):
        pygame.draw.rect(surf, (48, 48, 70), (x, y, w, 12), border_radius=5)
        fill = int(w * clamp(value, 0, 1))
        if fill > 0:
            pygame.draw.rect(surf, colour, (x, y, fill, 12), border_radius=5)

    def _hud(self, surf, car, race, info):
        w, h, colour = self.w, self.h, info["colour"]
        draw_text(surf, info["name"].upper(), 26, (14, 52), colour)
        draw_text(surf, "PLACE: " + str(race.place(car)), 26, (w-16, 52), WHITE, "topright")
        if car.toast:
            text, _, c = car.toast
            draw_text(surf, text, 38, (w//2, int(h*0.30)), c, "center")
        if not info["present"]:
            draw_text(surf, "NO FACE FOUND", 30, (w//2, h//2), (255, 95, 95), "center")
        if car.shield:
            draw_text(surf, "SHIELD", 18, (w-16, 90), (80, 230, 255), "topright")

        y = h - 96
        pygame.draw.rect(surf, PANEL, (0, y, w, 96))
        pygame.draw.line(surf, colour, (0, y), (w, y), 3)
        thumb = info.get("thumb")
        if thumb is not None:
            img = pygame.image.frombuffer(thumb.tobytes(), (thumb.shape[1], thumb.shape[0]), "RGB")
            surf.blit(pygame.transform.scale(img, (76, 76)), (12, y+10))
        else:
            pygame.draw.rect(surf, (65, 65, 88), (12, y+10, 76, 76), 2)
            draw_text(surf, "INPUT", 16, (50, y+48), WHITE, "center")
        draw_text(surf, int(car.speed * KMH), 40, (105, y+7))
        draw_text(surf, "KM/H", 16, (110, y+57))
        x, bw = 235, w - 253
        for label, value, bar_colour, yy in (
            ("COOLING" if info["locked"] else "BOOST", info["meter"], (80, 200, 255), y+9),
            ("SMILE", info["smile"], (255, 215, 80), y+37)):
            draw_text(surf, label, 15, (x, yy))
            self._bar(surf, x+90, yy+2, bw-90, value, bar_colour)
        draw_text(surf, "TILT", 15, (x, y+65))
        gx, gw = x+90, bw-90
        pygame.draw.rect(surf, (48, 48, 70), (gx, y+67, gw, 12), border_radius=5)
        pygame.draw.line(surf, WHITE, (gx+gw//2, y+65), (gx+gw//2, y+81), 2)
        marker = gx + gw * (1 + clamp(info["steer"], -1, 1)) / 2
        pygame.draw.circle(surf, colour, (int(marker), y+73), 7)

    def draw_progress(self, surf, race, width):
        x0, x1, y = 70, width-70, 22
        pygame.draw.rect(surf, PANEL, (x0-20, y-14, x1-x0+40, 28), border_radius=14)
        pygame.draw.line(surf, (115, 115, 150), (x0, y), (x1, y), 4)
        pygame.draw.line(surf, WHITE, (x1, y-10), (x1, y+10), 3)
        for car in race.cars:
            x = int(x0 + (x1-x0)*clamp(car.z/TRACK_LENGTH, 0, 1))
            pygame.draw.circle(surf, car.colour, (x, y), 10)
            draw_text(surf, str(car.slot+1) if car.human else "R", 14, (x, y), WHITE, "center", False)

















