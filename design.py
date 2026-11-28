"""design.py: everything you SEE. Pseudo-3D road, cars, effects and the HUD.

The road is drawn like classic arcade racers: row by row from the horizon down.
A row near the horizon is far away (small), a row at the bottom is close (big).
  p = how far down the screen a row is (0 at the horizon, 1 at the bottom)
  depth = D0 / p     (distance from the camera in metres)
Cars and obstacles use the same formula, so they sit exactly on the road.
"""
import math
import random

import pygame

from common import (BASE_SPEED, BOOST_SPEED, KMH, TRACK_LENGTH, clamp, mix, road_curve)

D0 = 3.5            # camera depth at the bottom row of the screen
CAR_DEPTH = 4.3     # the player's car is drawn this far in front of the camera
FAR = 320.0         # we draw up to this far ahead

SKY_TOP = (14, 8, 48)
SKY_LOW = (255, 112, 130)
FOG = (255, 120, 140)


def font(size, bold=True):
    return pygame.font.SysFont("arial,segoeui,verdana,dejavusans", size, bold=bold)


def draw_text(surf, text, size, pos, colour=(255, 255, 255), anchor="topleft", shadow=True):
    f = font(size)
    img = f.render(text, True, colour)
    rect = img.get_rect(**{anchor: pos})
    if shadow:
        dark = f.render(text, True, (0, 0, 0))
        surf.blit(dark, rect.move(2, 2))
    surf.blit(img, rect)
    return rect


def glow_circle(surf, colour, centre, radius, strength=90):
    """a soft glowing ball made from a few see-through circles"""
    size = int(radius * 4)
    if size < 4:
        return
    tmp = pygame.Surface((size, size), pygame.SRCALPHA)
    for i in range(6, 0, -1):
        r = int(radius * (0.5 + i * 0.28))
        pygame.draw.circle(tmp, colour + (int(strength / i),), (size // 2, size // 2), r)
    surf.blit(tmp, (centre[0] - size // 2, centre[1] - size // 2))


def draw_car(surf, cx, by, w, colour, lean=0.0, flame=0.0, shield=False, brake=False, flash=False):
    """A car seen from behind. cx = centre x, by = ground y, w = width in pixels."""
    if w < 3:
        return
    u = w
    dark = mix(colour, (0, 0, 0), 0.45)
    light = mix(colour, (255, 255, 255), 0.35)

    def sx(x, y):                                     # lean: the top of the car tilts a little
        return (cx + x * u + lean * 0.07 * u * (by - y) / (0.56 * u), y)

    shadow = pygame.Surface((int(u * 1.3), max(2, int(u * 0.22))), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 110), shadow.get_rect())
    surf.blit(shadow, (cx - u * 0.65, by - u * 0.1))
    for side in (-1, 1):                              # wheels
        pygame.draw.rect(surf, (18, 18, 24), (cx + side * 0.5 * u - 0.09 * u, by - 0.30 * u, 0.18 * u, 0.30 * u), border_radius=max(1, int(u * 0.03)))
    if flame > 0.05:                                  # boost flames
        for side in (-1, 1):
            fx = cx + side * 0.2 * u
            fl = u * (0.25 + 0.55 * flame) * random.uniform(0.8, 1.15)
            y0 = by - 0.12 * u
            pygame.draw.polygon(surf, (255, 140, 30), [(fx - 0.09 * u, y0), (fx + 0.09 * u, y0), (fx, y0 + fl)])
            pygame.draw.polygon(surf, (255, 235, 140), [(fx - 0.05 * u, y0), (fx + 0.05 * u, y0), (fx, y0 + fl * 0.6)])
            pygame.draw.polygon(surf, (120, 200, 255), [(fx - 0.025 * u, y0), (fx + 0.025 * u, y0), (fx, y0 + fl * 0.3)])
    body_col = (255, 255, 255) if flash else colour
    pygame.draw.polygon(surf, body_col, [sx(-0.48, by - 0.08 * u), sx(0.48, by - 0.08 * u),
                                         sx(0.45, by - 0.34 * u), sx(-0.45, by - 0.34 * u)])
    pygame.draw.polygon(surf, dark, [sx(-0.48, by - 0.08 * u), sx(0.48, by - 0.08 * u),
                                     sx(0.47, by - 0.14 * u), sx(-0.47, by - 0.14 * u)])   # bumper
    pygame.draw.polygon(surf, mix(body_col, (0, 0, 0), 0.25), [sx(-0.37, by - 0.34 * u), sx(0.37, by - 0.34 * u),
                                                                 sx(0.27, by - 0.57 * u), sx(-0.27, by - 0.57 * u)])
    pygame.draw.polygon(surf, (28, 38, 72), [sx(-0.31, by - 0.36 * u), sx(0.31, by - 0.36 * u),
                                              sx(0.23, by - 0.54 * u), sx(-0.23, by - 0.54 * u)])
    pygame.draw.polygon(surf, (80, 100, 160), [sx(-0.28, by - 0.37 * u), sx(-0.08, by - 0.37 * u),
                                                sx(-0.02, by - 0.53 * u), sx(-0.2, by - 0.53 * u)])
    pygame.draw.polygon(surf, light, [sx(-0.5, by - 0.43 * u), sx(0.5, by - 0.43 * u),      # spoiler
                                      sx(0.5, by - 0.48 * u), sx(-0.5, by - 0.48 * u)])
    tail = (255, 40, 40) if not (brake or flame > 0.05) else (255, 160, 160)
    for side in (-1, 1):                              # tail lights
        pygame.draw.polygon(surf, tail, [sx(side * 0.22, by - 0.22 * u), sx(side * 0.43, by - 0.22 * u),
                                         sx(side * 0.43, by - 0.30 * u), sx(side * 0.22, by - 0.30 * u)])
        pygame.draw.circle(surf, (30, 30, 36), (int(cx + side * 0.17 * u), int(by - 0.12 * u)), max(1, int(u * 0.045)))
    pygame.draw.rect(surf, (240, 240, 240), (cx - 0.08 * u, by - 0.26 * u, 0.16 * u, 0.07 * u))
    if shield:
        glow_circle(surf, (80, 230, 255), (int(cx), int(by - 0.3 * u)), u * 0.6, 120)
        pygame.draw.ellipse(surf, (150, 240, 255), (cx - 0.62 * u, by - 0.72 * u, 1.24 * u, 0.85 * u), max(1, int(u * 0.02)))


def draw_cone(surf, cx, by, s):
    if s < 3:
        return
    pygame.draw.rect(surf, (30, 30, 30), (cx - 0.55 * s, by - 0.07 * s, 1.1 * s, 0.07 * s))
    pygame.draw.polygon(surf, (255, 120, 20), [(cx - 0.45 * s, by - 0.07 * s), (cx + 0.45 * s, by - 0.07 * s), (cx, by - 1.5 * s)])
    pygame.draw.polygon(surf, (255, 255, 255), [(cx - 0.3 * s, by - 0.55 * s), (cx + 0.3 * s, by - 0.55 * s),
                                                (cx + 0.2 * s, by - 0.85 * s), (cx - 0.2 * s, by - 0.85 * s)])


def draw_barrel(surf, cx, by, s):
    if s < 3:
        return
    r = pygame.Rect(cx - 0.55 * s, by - 1.3 * s, 1.1 * s, 1.3 * s)
    pygame.draw.rect(surf, (200, 40, 40), r, border_radius=max(1, int(s * 0.2)))
    for k in (0.3, 0.65):
        pygame.draw.rect(surf, (235, 235, 235), (r.x, r.y + k * r.h, r.w, 0.14 * r.h))
    pygame.draw.rect(surf, (90, 10, 10), r, max(1, int(s * 0.06)), border_radius=max(1, int(s * 0.2)))


def draw_block(surf, cx, by, s):
    if s < 3:
        return
    r = pygame.Rect(cx - 1.0 * s, by - 0.9 * s, 2.0 * s, 0.9 * s)
    pygame.draw.rect(surf, (230, 230, 235), r)
    for i in range(4):
        x0 = r.x + i * r.w / 4
        pygame.draw.polygon(surf, (230, 60, 60), [(x0, r.bottom), (x0 + r.w / 8, r.bottom), (x0 + r.w / 4, r.top), (x0 + r.w / 8, r.top)])
    pygame.draw.rect(surf, (60, 60, 70), r, max(1, int(s * 0.05)))


def draw_item(surf, cx, by, s, kind, t):
    if s < 3:
        return
    y = by - 1.4 * s + math.sin(t * 5) * 0.12 * s
    colour = (255, 210, 60) if kind == "nitro" else (80, 230, 255)
    glow_circle(surf, colour, (int(cx), int(y)), s * 0.9, 140)
    pygame.draw.circle(surf, (20, 20, 40), (int(cx), int(y)), int(s * 0.8))
    pygame.draw.circle(surf, colour, (int(cx), int(y)), int(s * 0.8), max(1, int(s * 0.12)))
    if kind == "nitro":
        pts = [(0.1, -0.6), (-0.35, 0.1), (-0.02, 0.1), (-0.12, 0.6), (0.35, -0.12), (0.02, -0.12)]
    else:
        pts = [(0, -0.6), (0.45, -0.4), (0.4, 0.1), (0, 0.6), (-0.4, 0.1), (-0.45, -0.4)]
    pygame.draw.polygon(surf, colour, [(cx + px * s, y + py * s) for px, py in pts])


class ViewRenderer:
    """Draws the world as one player sees it, into a surface of size w x h."""

    def __init__(self, w, h, seed=3):
        self.w, self.h = w, h
        self.hz = int(h * 0.36)                        # the horizon row
        self.rng = random.Random(seed)
        self.sky = self._make_sky()
        self.particles = []
        self.vignette = self._make_vignette()
        self.road_half = 0.46                           # road half-width at the bottom, as a part of w

    # ---------- background ----------
    def _make_sky(self):
        w2, hz = self.w * 2, self.hz + 2                # twice as wide, so it can scroll
        sky = pygame.Surface((w2, hz))
        for y in range(hz):
            pygame.draw.line(sky, mix(SKY_TOP, SKY_LOW, (y / hz) ** 1.4), (0, y), (w2, y))
        rng = random.Random(11)
        for _ in range(70):                              # stars
            x, y = rng.randrange(w2), rng.randrange(int(hz * 0.6))
            c = rng.randint(150, 255)
            sky.set_at((x, y), (c, c, c))
        sun_x, sun_r = int(w2 * 0.30), int(hz * 0.36)
        glow_surface = pygame.Surface((w2, hz), pygame.SRCALPHA)
        for i in range(8, 0, -1):
            pygame.draw.circle(glow_surface, (255, 150, 150, 14), (sun_x, hz - sun_r // 3), int(sun_r * (1 + i * 0.12)))
        sky.blit(glow_surface, (0, 0))
        sun = pygame.Surface((sun_r * 2, sun_r * 2), pygame.SRCALPHA)
        for y in range(sun_r * 2):                        # a sun with stripes, in two colours
            c = mix((255, 235, 110), (255, 70, 140), y / (sun_r * 2))
            pygame.draw.line(sun, c, (0, y), (sun_r * 2, y))
        mask = pygame.Surface((sun_r * 2, sun_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (sun_r, sun_r), sun_r)
        for k in range(6):                                # cut stripes in the lower half
            y = sun_r + int(sun_r * (0.15 + k * 0.15))
            pygame.draw.rect(mask, (0, 0, 0, 0), (0, y, sun_r * 2, 1 + k))
        sun.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        sky.blit(sun, (sun_x - sun_r, hz - sun_r * 2 + int(sun_r * 0.8)))
        for layer, (amp, base, col) in enumerate([(0.10, 0.50, (60, 28, 100)), (0.07, 0.30, (36, 16, 70))]):
            pts = [(0, hz)]
            for x in range(0, w2 + 1, 8):                 # periodic, so the loop has no seam
                a = 2 * math.pi * x / w2
                height = (math.sin(a * 3 + layer) * 0.5 + math.sin(a * 7 + 2 * layer) * 0.3 + math.sin(a * 13) * 0.2)
                pts.append((x, hz - hz * (base * 0.35 + amp * (height + 1) * 0.5)))
            pts.append((w2, hz))
            pygame.draw.polygon(sky, col, pts)
        return sky

    def _make_vignette(self):
        v = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        for i in range(14):
            a = int(10 * (14 - i) / 14 * 1.4)
            pygame.draw.rect(v, (0, 10, 60, a), (i * 6, i * 6, self.w - i * 12, self.h - i * 12), 6)
        return v

    # ---------- the road ----------
    def road_width(self, p, fov=1.0):
        return p * self.w * self.road_half * fov

    def _draw_road(self, surf, pos, fov, t):
        w, h, hz = self.w, self.h, self.hz
        base_curve = road_curve(pos)
        step = 2
        finish = TRACK_LENGTH
        pygame.draw.rect(surf, mix((8, 100, 84), FOG, 0.85), (0, hz, w, h - hz))   # far ground, behind the rows
        for y in range(hz + 1, h, step):
            p = (y - hz) / float(h - hz)
            depth = D0 / p
            if depth > FAR:
                continue
            zw = pos + depth
            fog = clamp((depth / FAR) ** 0.8, 0.0, 1.0) * 0.85
            band = int(zw // 14) % 2
            rw = self.road_width(p, fov)
            cx = w / 2 + (road_curve(zw) - base_curve) * rw
            grass = mix((10, 120, 96) if band else (6, 96, 80), FOG, fog)
            pygame.draw.rect(surf, grass, (0, y, w, step))
            rumble = (240, 240, 240) if band else (230, 40, 70)
            pygame.draw.rect(surf, mix(rumble, FOG, fog), (cx - rw * 1.13, y, rw * 2.26, step))
            tarmac = (74, 74, 92) if band else (66, 66, 84)
            if finish <= zw < finish + 7:                # chequered finish line
                cells = 12
                for c in range(cells):
                    black = (c + int((zw - finish) // 3.5)) % 2 == 0
                    col = (20, 20, 20) if black else (245, 245, 245)
                    pygame.draw.rect(surf, mix(col, FOG, fog), (cx - rw + c * rw * 2 / cells, y, rw * 2 / cells + 1, step))
                continue
            pygame.draw.rect(surf, mix(tarmac, FOG, fog), (cx - rw, y, rw * 2, step))
            if int(zw // 9) % 2 == 0:                    # dashed middle line
                pygame.draw.rect(surf, mix((250, 240, 200), FOG, fog), (cx - rw * 0.015, y, max(1.0, rw * 0.03), step))
            lw = max(1.0, rw * 0.02)
            for side in (-1, 1):                         # white lines near the edges
                pygame.draw.rect(surf, mix((235, 235, 235), FOG, fog), (cx + side * rw * 0.95 - lw / 2, y, lw, step))

    def project(self, z, x, pos, fov=1.0):
        """world point -> screen: (centre x, ground y, road half-width in pixels) or None"""
        depth = z - pos + CAR_DEPTH
        if depth < D0 + 0.1 or depth > FAR:
            return None
        p = D0 / depth
        rw = self.road_width(p, fov)
        sx = self.w / 2 + (x + road_curve(z) - road_curve(pos)) * rw
        return sx, self.hz + (self.h - self.hz) * p, rw, depth

    # ---------- effects ----------
    def add_burst(self, x, y, colour, n=22):
        for _ in range(n):
            ang = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(80, 360)
            self.particles.append([x, y, math.cos(ang) * sp, math.sin(ang) * sp - 150, self.rng.uniform(0.3, 0.8), colour])

    def _speed_lines(self, surf, power):
        cx, cy = self.w / 2, self.hz + 20
        for _ in range(int(26 * power)):
            a = self.rng.uniform(0, math.tau)
            r1 = self.rng.uniform(0.25, 0.6) * self.w * 0.5
            r2 = r1 + self.rng.uniform(40, 150) * power
            c = mix((150, 190, 255), (255, 255, 255), self.rng.random())
            pygame.draw.line(surf, c, (cx + math.cos(a) * r1, cy + math.sin(a) * r1 * 0.8),
                             (cx + math.cos(a) * r2, cy + math.sin(a) * r2 * 0.8), self.rng.choice([1, 2]))

    def _particles(self, surf, dt):
        alive = []
        for pt in self.particles:
            pt[0] += pt[2] * dt
            pt[1] += pt[3] * dt
            pt[3] += 500 * dt
            pt[4] -= dt
            if pt[4] > 0:
                pygame.draw.circle(surf, pt[5], (int(pt[0]), int(pt[1])), max(1, int(pt[4] * 7)))
                alive.append(pt)
        self.particles = alive

    # ---------- the whole view ----------
    def draw(self, surf, race, car, t, dt, info):
        """info: dict with name, steer, tilt, smile, meter, locked, thumb, present, colour"""
        w, h, hz = self.w, self.h, self.hz
        pos = car.z
        fov = 1.0 + 0.07 * car.boost_power + (0.04 if car.nitro_time > 0 else 0.0)
        heading = (road_curve(pos + 60) - road_curve(pos)) * w * 0.10
        off = int(heading) % (w * 2)
        surf.blit(self.sky, (-off, 0))
        surf.blit(self.sky, (w * 2 - off, 0))
        self._draw_road(surf, pos, fov, t)

        sprites = []                                       # (depth, draw function)
        lo = max(0, int(self._index(race.obstacle_z, pos - 5)))
        for idx in range(lo, min(len(race.obstacles), lo + 40)):
            ob = race.obstacles[idx]
            pr = self.project(ob.z, ob.x, pos, fov)
            if pr:
                sprites.append((pr[3], ("obstacle", ob, pr)))
        lo = max(0, int(self._index(race.item_z, pos - 5)))
        for idx in range(lo, min(len(race.items), lo + 12)):
            if ("item", idx) in car.taken:
                continue
            it = race.items[idx]
            pr = self.project(it.z, it.x, pos, fov)
            if pr:
                sprites.append((pr[3], ("item", it, pr)))
        first = int(pos // 30) * 30
        for k in range(first, first + 300, 30):
            for side in (-1, 1):
                pr = self.project(k, side * 1.45, pos, fov)
                if pr and k < TRACK_LENGTH + 60:
                    sprites.append((pr[3], ("pole", ((k // 30) % 2 == 0) ^ (side > 0), pr)))
        pr = self.project(TRACK_LENGTH, 0.0, pos, fov)
        if pr:
            sprites.append((pr[3], ("gantry", None, pr)))
        for other in race.cars:
            if other is car:
                continue
            pr = self.project(other.z, other.x, pos, fov)
            if pr:
                sprites.append((pr[3], ("car", other, pr)))
        sprites.append((CAR_DEPTH, ("me", car, (w / 2 + car.x * self.road_width(D0 / CAR_DEPTH, fov),
                                                hz + (h - hz) * D0 / CAR_DEPTH,
                                                self.road_width(D0 / CAR_DEPTH, fov), CAR_DEPTH))))
        sprites.sort(key=lambda s: -s[0])
        for _, (kind, obj, pr) in sprites:
            sx, by, rw, depth = pr
            if kind == "obstacle":
                s = rw * 0.13
                {"cone": draw_cone, "barrel": draw_barrel, "block": draw_block}[obj.kind](surf, sx, by, s)
            elif kind == "pole":
                colour = (255, 80, 200) if obj else (80, 230, 255)
                height = rw * 0.55
                pygame.draw.line(surf, (40, 36, 70), (sx, by), (sx, by - height), max(1, int(rw * 0.02)))
                pygame.draw.circle(surf, colour, (int(sx), int(by - height)), max(2, int(rw * 0.04)))
            elif kind == "item":
                draw_item(surf, sx, by, rw * 0.11, obj.kind, t)
            elif kind == "gantry":
                pole = rw * 0.1
                for side in (-1, 1):
                    pygame.draw.rect(surf, (230, 230, 240), (sx + side * rw * 1.15 - pole / 2, by - rw * 1.1, pole, rw * 1.1))
                banner = pygame.Rect(sx - rw * 1.2, by - rw * 1.25, rw * 2.4, rw * 0.3)
                pygame.draw.rect(surf, (20, 20, 30), banner)
                for i in range(16):
                    for j in range(2):
                        if (i + j) % 2 == 0:
                            pygame.draw.rect(surf, (245, 245, 245), (banner.x + i * banner.w / 16, banner.y + j * banner.h / 2, banner.w / 16 + 1, banner.h / 2 + 1))
            elif kind == "car":
                draw_car(surf, sx, by, rw * 0.40, obj.colour, lean=obj.steer, flame=obj.boost_power if obj.human else 0.0,
                         shield=obj.shield)
            elif kind == "me":
                blink = obj.invulnerable > 0 and int(t * 18) % 2 == 0
                if not blink:
                    draw_car(surf, sx, by, rw * 0.40, obj.colour, lean=obj.steer,
                             flame=max(obj.boost_power, 0.6 if obj.nitro_time > 0 else 0.0),
                             shield=obj.shield, brake=obj.hit_flash > 0, flash=obj.hit_flash > 0.2)
                if car.boost_power > 0.2 and int(t * 60) % 2 == 0:
                    self.particles.append([sx + random.uniform(-rw * 0.2, rw * 0.2), by - rw * 0.04,
                                           random.uniform(-60, 60), random.uniform(60, 160), 0.35, (255, 170, 60)])
        self._particles(surf, dt)
        if car.boost_power > 0.1 or car.nitro_time > 0:
            self._speed_lines(surf, max(car.boost_power, 0.6 if car.nitro_time > 0 else 0))
        surf.blit(self.vignette, (0, 0))
        if car.hit_flash > 0:
            red = pygame.Surface((w, h), pygame.SRCALPHA)
            red.fill((255, 40, 30, int(120 * car.hit_flash / 0.35)))
            surf.blit(red, (0, 0))
        if info.get("hud", True):
            self._hud(surf, car, race, t, info)

    @staticmethod
    def _index(sorted_list, value):
        lo, hi = 0, len(sorted_list)
        while lo < hi:
            mid = (lo + hi) // 2
            if sorted_list[mid] < value:
                lo = mid + 1
            else:
                hi = mid
        return lo

    # ---------- the HUD ----------
    def _hud(self, surf, car, race, t, info):
        w, h = self.w, self.h
        colour = info["colour"]
        tag = pygame.Rect(14, 52, 190, 34)
        pygame.draw.rect(surf, colour, tag, border_radius=17)
        draw_text(surf, info["name"].upper(), 24, tag.center, (255, 255, 255), "center")
        place = race.place(car)
        suffix = {1: "ST", 2: "ND", 3: "RD"}.get(place, "TH")
        draw_text(surf, str(place), 64, (w - 62, 46), (255, 230, 90) if place == 1 else (255, 255, 255), "topright")
        draw_text(surf, suffix, 24, (w - 16, 58), (255, 255, 255), "topright")
        if car.toast:
            text, left, c = car.toast
            size = int(44 + 14 * min(1.0, left * 3))
            draw_text(surf, text, size, (w // 2, int(h * 0.30)), c, "center")
        if not info["present"]:
            box = pygame.Rect(0, 0, w * 0.8, 44)
            box.center = (w // 2, int(h * 0.5))
            pygame.draw.rect(surf, (160, 20, 40), box, border_radius=12)
            draw_text(surf, "NO FACE FOUND - move into the camera", 22, box.center, (255, 255, 255), "center")
        # bottom panel
        panel = pygame.Surface((w, 96), pygame.SRCALPHA)
        pygame.draw.rect(panel, (8, 6, 30, 190), panel.get_rect())
        pygame.draw.line(panel, colour, (0, 0), (w, 0), 3)
        surf.blit(panel, (0, h - 96))
        by0 = h - 96
        thumb = info.get("thumb")
        if thumb is not None:
            try:
                img = pygame.image.frombuffer(thumb.tobytes(), (thumb.shape[1], thumb.shape[0]), "RGB")
                surf.blit(img, (12, by0 + 6))
                pygame.draw.rect(surf, colour, (12, by0 + 6, 84, 84), 2)
            except Exception:
                pass
        else:
            pygame.draw.rect(surf, (40, 40, 70), (12, by0 + 6, 84, 84), 2)
            draw_text(surf, "KEYS", 18, (54, by0 + 48), (160, 160, 200), "center")
        kmh = int(car.speed * KMH)
        draw_text(surf, str(kmh), 54, (112, by0 + 8), (255, 255, 255))
        draw_text(surf, "KM/H", 18, (114, by0 + 66), (170, 170, 220))
        bx = 262
        bar_w = w - bx - 20
        draw_text(surf, "COOLING" if info["locked"] else "BOOST", 16, (bx, by0 + 6), (255, 190, 80) if info["locked"] else (130, 220, 255))
        pygame.draw.rect(surf, (30, 30, 60), (bx, by0 + 26, bar_w, 18), border_radius=9)
        fill = int(bar_w * info["meter"])
        if fill > 4:
            c = (255, 190, 80) if info["locked"] else mix((60, 160, 255), (120, 255, 255), car.boost_power)
            pygame.draw.rect(surf, c, (bx, by0 + 26, fill, 18), border_radius=9)
            if car.boost_power > 0.3:
                glow_circle(surf, (120, 220, 255), (bx + fill, by0 + 35), 12, 120)
        draw_text(surf, "SMILE", 16, (bx, by0 + 50), (255, 220, 120))
        pygame.draw.rect(surf, (30, 30, 60), (bx + 62, by0 + 54, bar_w - 62, 10), border_radius=5)
        sm = int((bar_w - 62) * clamp(info["smile"], 0, 1))
        if sm > 3:
            pygame.draw.rect(surf, (255, 210, 80), (bx + 62, by0 + 54, sm, 10), border_radius=5)
        draw_text(surf, "TILT", 16, (bx, by0 + 70), (190, 190, 255))
        gx, gw = bx + 62, bar_w - 62
        pygame.draw.rect(surf, (30, 30, 60), (gx, by0 + 74, gw, 10), border_radius=5)
        pygame.draw.line(surf, (200, 200, 230), (gx + gw // 2, by0 + 70), (gx + gw // 2, by0 + 88), 2)
        mx = gx + gw / 2 + clamp(info["steer"], -1, 1) * gw / 2
        pygame.draw.circle(surf, colour, (int(mx), by0 + 79), 8)
        if car.shield:
            draw_text(surf, "SHIELD", 18, (w - 20, 100), (80, 230, 255), "topright")

    def draw_progress(self, surf, race, width):
        """the bar at the top of the screen: where every car is on the track"""
        x0, x1, y = 70, width - 70, 22
        pygame.draw.rect(surf, (10, 8, 30), (x0 - 20, y - 14, x1 - x0 + 40, 28), border_radius=14)
        pygame.draw.line(surf, (90, 90, 140), (x0, y), (x1, y), 4)
        for k in range(8):
            pygame.draw.rect(surf, (255, 255, 255) if k % 2 == 0 else (20, 20, 20), (x1 + 2, y - 12 + k * 3, 6, 3))
        for car in race.cars:
            frac = clamp(car.z / TRACK_LENGTH, 0, 1)
            cx = int(x0 + (x1 - x0) * frac)
            pygame.draw.circle(surf, (0, 0, 0), (cx, y), 11)
            pygame.draw.circle(surf, car.colour, (cx, y), 9)
            label = "R" if not car.human else str(car.slot + 1)
            draw_text(surf, label, 14, (cx, y), (255, 255, 255), "center", shadow=False)
