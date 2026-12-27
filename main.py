#!/usr/bin/env python3
"""One Image: The Penguin on the Night Shift at the Tiny Lighthouse.

Pure-stdlib drawing program. Renders a single warm, funny picture --
a lone penguin in a nightcap, cocoa in one flipper, lighting the lamp
of a lighthouse barely taller than itself so the sleepy boats can
drift home -- and writes it to /output/entry.png (falling back to
./entry.png when /output is not writable).

No third-party packages: shapes are rasterised by hand onto an RGB
buffer at 2x size, box-downscaled for smooth edges, and encoded as
PNG with zlib + struct.
"""

import math
import os
import random
import struct
import zlib

W, H = 1024, 768
SS = 2  # supersampling factor


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def _blend(self, x, y, color, alpha):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                inv = 1.0 - alpha
                self.px[i] = int(color[0] * alpha + self.px[i] * inv)
                self.px[i + 1] = int(color[1] * alpha + self.px[i + 1] * inv)
                self.px[i + 2] = int(color[2] * alpha + self.px[i + 2] * inv)

    def hline(self, x0, x1, y, color, alpha=1.0):
        if y < 0 or y >= self.h:
            return
        x0, x1 = max(0, int(x0)), min(self.w - 1, int(x1))
        if x1 < x0:
            return
        if alpha >= 1.0:
            i = (y * self.w + x0) * 3
            self.px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)
        else:
            for x in range(x0, x1 + 1):
                self._blend(x, y, color, alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(int(y0), int(y1) + 1):
            self.hline(x0, x1, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.hline(cx - dx, cx + dx, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.hline(nodes[i], nodes[i + 1], y, color, alpha)

    def capsule(self, x1, y1, x2, y2, r, color, alpha=1.0):
        """Thick line segment with round caps."""
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
        for s in range(steps + 1):
            t = s / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color, alpha)

    def polyline(self, pts, r, color, alpha=1.0):
        for a, b in zip(pts, pts[1:]):
            self.capsule(a[0], a[1], b[0], b[1], r, color, alpha)

    def downscale(self, factor):
        ow, oh = self.w // factor, self.h // factor
        out = bytearray(ow * oh * 3)
        n = factor * factor
        for y in range(oh):
            for x in range(ow):
                r = g = b = 0
                for dy in range(factor):
                    base = ((y * factor + dy) * self.w + x * factor) * 3
                    for dx in range(factor):
                        i = base + dx * 3
                        r += self.px[i]
                        g += self.px[i + 1]
                        b += self.px[i + 2]
                o = (y * ow + x) * 3
                out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
        return ow, oh, out


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- palette
SKY_TOP = (16, 24, 64)
SKY_MID = (38, 52, 110)
SKY_LOW = (92, 84, 140)
SEA_TOP = (24, 74, 104)
SEA_LOW = (10, 38, 66)
CREAM = (255, 243, 214)
WARM = (255, 196, 86)
LAMP = (255, 224, 130)
RED = (214, 64, 64)
RED_DK = (168, 42, 50)
TEAL = (46, 160, 158)
INK = (26, 32, 54)
BELLY = (252, 248, 238)
ORANGE = (245, 146, 44)
ROCK = (52, 60, 88)
ROCK_LT = (78, 88, 118)
PINK = (248, 160, 150)


def draw(c):
    s = SS  # scale helper: all coordinates below are in output pixels

    def X(v):
        return v * s

    # ---- sky gradient -------------------------------------------------
    horizon = 545
    for y in range(horizon * s):
        t = y / (horizon * s)
        col = lerp(SKY_TOP, SKY_MID, t / 0.6) if t < 0.6 else \
            lerp(SKY_MID, SKY_LOW, (t - 0.6) / 0.4)
        c.hline(0, c.w - 1, y, col)
    # ---- sea gradient -------------------------------------------------
    for y in range(horizon * s, c.h):
        t = (y - horizon * s) / (c.h - horizon * s)
        c.hline(0, c.w - 1, y, lerp(SEA_TOP, SEA_LOW, t))

    # ---- stars ---------------------------------------------------------
    rng = random.Random(7)
    for _ in range(150):
        x, y = rng.uniform(8, W - 8), rng.uniform(8, 430)
        r = rng.choice([1.2, 1.6, 2.2])
        c.circle(X(x), X(y), X(r), (255, 250, 225), rng.uniform(0.35, 0.95))
    for x, y, r in [(180, 120, 7), (880, 90, 8), (760, 190, 6), (90, 300, 6)]:
        pts = []
        for i in range(8):
            ang = i * math.pi / 4
            rad = r if i % 2 == 0 else r * 0.32
            pts.append((X(x + rad * math.cos(ang)), X(y + rad * math.sin(ang))))
        c.polygon(pts, (255, 246, 200), 0.95)

    # ---- crescent moon, top left, also half asleep --------------------
    c.circle(X(118), X(104), X(46), (250, 232, 170))
    c.circle(X(140), X(90), X(40), lerp(SKY_TOP, SKY_MID, 0.25))
    c.polyline([(X(94), X(110)), (X(104), X(115)), (X(114), X(110))],
               X(3), INK)  # closed, contented eye
    c.circle(X(92), X(130), X(7), PINK, 0.7)              # cheek

    # ---- lighthouse beam (behind everything solid) ---------------------
    lamp_x, lamp_y = 668, 292
    beam = [(X(lamp_x), X(lamp_y - 16)), (X(28), X(486)),
            (X(28), X(660)), (X(lamp_x), X(lamp_y + 16))]
    c.polygon(beam, (255, 186, 92), 0.52)
    beam2 = [(X(lamp_x), X(lamp_y - 9)), (X(28), X(524)),
             (X(28), X(622)), (X(lamp_x), X(lamp_y + 9))]
    c.polygon(beam2, (255, 222, 140), 0.55)
    # second, fainter beam to the right-hand boat
    beam3 = [(X(lamp_x), X(lamp_y - 12)), (X(996), X(524)),
             (X(996), X(636)), (X(lamp_x), X(lamp_y + 12))]
    c.polygon(beam3, (255, 186, 92), 0.40)

    # ---- sea sparkle + wavelets ---------------------------------------
    for _ in range(90):
        x, y = rng.uniform(10, W - 40), rng.uniform(560, 750)
        ln = rng.uniform(10, 34)
        c.capsule(X(x), X(y), X(x + ln), X(y), X(2),
                  (150, 200, 225), rng.uniform(0.18, 0.45))
    # (warmth on the water comes from the beams themselves)

    # ---- sleepy boats ---------------------------------------------------
    def boat(cx, cy, scale, hull, flip=1):
        # hull
        pts = [(X(cx - 62 * scale), X(cy)), (X(cx + 62 * scale), X(cy)),
               (X(cx + 42 * scale), X(cy + 30 * scale)),
               (X(cx - 42 * scale), X(cy + 30 * scale))]
        c.polygon(pts, hull)
        c.rect(X(cx - 66 * scale), X(cy - 8 * scale),
               X(cx + 66 * scale), X(cy + 2 * scale), lerp(hull, CREAM, 0.25))
        # mast + droopy sail-blanket
        c.capsule(X(cx), X(cy - 6 * scale), X(cx), X(cy - 78 * scale),
                  X(3.5 * scale), (120, 82, 52))
        sail = [(X(cx + 4 * scale), X(cy - 76 * scale)),
                (X(cx + 52 * scale * flip), X(cy - 14 * scale)),
                (X(cx + 4 * scale), X(cy - 12 * scale))]
        c.polygon(sail, CREAM)
        sail2 = [(X(cx - 4 * scale), X(cy - 66 * scale)),
                 (X(cx - 40 * scale * flip), X(cy - 14 * scale)),
                 (X(cx - 4 * scale), X(cy - 12 * scale))]
        c.polygon(sail2, lerp(CREAM, TEAL, 0.35))
        # sleepy face on the hull
        ex = cx + 18 * scale * flip
        c.capsule(X(ex - 9 * scale), X(cy + 13 * scale),
                   X(ex + 9 * scale), X(cy + 15 * scale), X(2.6 * scale), INK)
        c.circle(X(ex + 16 * scale * flip), X(cy + 19 * scale),
                 X(5.5 * scale), PINK, 0.8)
        # little lantern at the bow
        lx = cx - 56 * scale * flip
        c.circle(X(lx), X(cy - 16 * scale), X(13 * scale), WARM, 0.35)
        c.circle(X(lx), X(cy - 16 * scale), X(6 * scale), LAMP)

    def zzz(x, y, scale, alpha=0.95):
        col = (205, 222, 255)
        for i, sc in enumerate([0.7, 1.0, 1.4]):
            zx, zy, wdt = x + i * 26 * scale, y - i * 30 * scale, 17 * sc * scale
            hgt = 20 * sc * scale
            c.polyline([(X(zx), X(zy)), (X(zx + wdt), X(zy)),
                        (X(zx), X(zy + hgt)), (X(zx + wdt), X(zy + hgt))],
                       X(3.2 * sc * scale), col, alpha)

    boat(168, 618, 1.0, (176, 84, 60), flip=1)
    zzz(196, 520, 1.0)
    boat(878, 648, 0.78, (64, 110, 140), flip=-1)
    zzz(856, 566, 0.75)

    # ---- rocky island ---------------------------------------------------
    c.ellipse(X(520), X(676), X(268), X(74), ROCK)
    c.ellipse(X(500), X(652), X(230), X(58), ROCK_LT)
    c.ellipse(X(430), X(640), X(150), X(40), lerp(ROCK_LT, CREAM, 0.12))
    for x, y, rx, ry in [(330, 668, 42, 18), (720, 664, 52, 20),
                         (610, 690, 60, 18), (400, 696, 70, 16)]:
        c.ellipse(X(x), X(y), X(rx), X(ry), ROCK, 0.45)
    # foam ring
    for i in range(26):
        ang = i / 26 * 2 * math.pi
        x, y = 520 + 262 * math.cos(ang), 688 + 58 * math.sin(ang)
        if y > 660:
            c.ellipse(X(x), X(y), X(16), X(4), (190, 225, 240), 0.5)

    # ---- tiny lighthouse (barely taller than the penguin: the gag) -----
    base_y, top_y = 648, 330
    cx = 668
    # tapered tower in red/cream bands
    bands = 5
    for i in range(bands):
        y0 = base_y - (base_y - top_y) * i / bands
        y1 = base_y - (base_y - top_y) * (i + 1) / bands
        w0 = 58 - 20 * i / bands
        w1 = 58 - 20 * (i + 1) / bands
        col = RED if i % 2 == 0 else CREAM
        c.polygon([(X(cx - w0), X(y0)), (X(cx + w0), X(y0)),
                   (X(cx + w1), X(y1)), (X(cx - w1), X(y1))], col)
    # shading stripe down the right side
    c.polygon([(X(cx + 18), X(base_y)), (X(cx + 58), X(base_y)),
               (X(cx + 38), X(top_y)), (X(cx + 14), X(top_y))], INK, 0.14)
    # door + warm window
    c.ellipse(X(cx), X(612), X(17), X(26), (96, 58, 40))
    c.rect(X(cx - 17), X(612), X(cx + 17), X(648), (96, 58, 40))
    c.circle(X(cx + 9), X(622), X(3), WARM)
    c.circle(X(cx), X(500), X(15), (70, 60, 80))
    c.circle(X(cx), X(500), X(11), WARM)
    c.capsule(X(cx - 11), X(500), X(cx + 11), X(500), X(2), (70, 60, 80))
    c.capsule(X(cx), X(489), X(cx), X(511), X(2), (70, 60, 80))
    # gallery deck + railing
    c.rect(X(cx - 52), X(318), X(cx + 52), X(334), INK)
    for dx in range(-48, 49, 12):
        c.capsule(X(cx + dx), X(318), X(cx + dx), X(300), X(2), INK)
    c.capsule(X(cx - 50), X(300), X(cx + 50), X(300), X(2.5), INK)
    # lamp room: glowing glass, mullions, roof
    c.circle(X(lamp_x), X(lamp_y), X(74), WARM, 0.28)
    c.circle(X(lamp_x), X(lamp_y), X(46), WARM, 0.30)
    c.rect(X(cx - 30), X(262), X(cx + 30), X(318), LAMP)
    c.circle(X(cx), X(290), X(17), (255, 246, 205))
    for dx in (-30, -10, 10, 30):
        c.capsule(X(cx + dx), X(262), X(cx + dx), X(318), X(3), INK)
    c.rect(X(cx - 34), X(256), X(cx + 34), X(266), INK)
    c.polygon([(X(cx - 44), X(258)), (X(cx + 44), X(258)), (X(cx), X(214))],
              RED_DK)
    c.circle(X(cx), X(212), X(7), WARM)
    # sparkles around the lamp
    for x, y, r in [(596, 252, 9), (742, 246, 8), (752, 322, 7)]:
        pts = []
        for i in range(8):
            ang = i * math.pi / 4
            rad = r if i % 2 == 0 else r * 0.3
            pts.append((X(x + rad * math.cos(ang)), X(y + rad * math.sin(ang))))
        c.polygon(pts, (255, 240, 190), 0.95)

    # ---- THE PENGUIN (hero, centre-left, nearly lighthouse-height) -----
    px, feet = 428, 648
    # soft shadow
    c.ellipse(X(px), X(feet + 8), X(118), X(16), INK, 0.35)
    # feet
    c.ellipse(X(px - 52), X(feet), X(42), X(14), ORANGE)
    c.ellipse(X(px + 52), X(feet), X(42), X(14), ORANGE)
    # body
    c.ellipse(X(px), X(492), X(112), X(162), INK)
    c.ellipse(X(px - 34), X(470), X(70), X(130), (52, 64, 100), 0.55)
    # belly
    c.ellipse(X(px), X(528), X(78), X(118), BELLY)
    # face patch
    c.ellipse(X(px), X(392), X(76), X(66), BELLY)
    c.ellipse(X(px), X(352), X(80), X(40), INK)  # cap of black feathers
    # droopy, determined eyes (night shift!): big pupils, heavy lids
    # drawn as a skin-tone cap so the sleepiness reads at a glance
    for ex in (px - 34, px + 34):
        c.ellipse(X(ex), X(404), X(12), X(14), INK)
        c.circle(X(ex + 4), X(399), X(4), (255, 255, 255))
        c.ellipse(X(ex), X(392), X(15), X(9), BELLY)    # lowered lid
        c.polyline([(X(ex - 14), X(398)), (X(ex), X(402)),
                    (X(ex + 14), X(398))], X(2.5), INK)  # gentle lid line
    # rosy cheeks + beak
    c.circle(X(px - 56), X(424), X(13), PINK, 0.75)
    c.circle(X(px + 56), X(424), X(13), PINK, 0.75)
    c.polygon([(X(px - 17), X(414)), (X(px + 17), X(414)), (X(px), X(436))],
              ORANGE)
    c.capsule(X(px - 10), X(426), X(px + 10), X(426), X(2.5),
              lerp(ORANGE, RED_DK, 0.5))
    # nightcap: soft teal cone, two cream bands, flopped tip, pompom
    c.polygon([(X(px - 72), X(358)), (X(px + 66), X(352)),
               (X(px + 10), X(268)), (X(px - 34), X(296))], TEAL)
    c.polygon([(X(px - 52), X(336)), (X(px + 44), X(332)),
               (X(px + 36), X(318)), (X(px - 42), X(322))], CREAM, 0.9)
    # little stars printed on the cap
    for sx, sy in [(px - 20, 340), (px + 28, 342), (px - 2, 314)]:
        pts = []
        for i in range(8):
            ang = i * math.pi / 4
            rad = 6 if i % 2 == 0 else 2
            pts.append((X(sx + rad * math.cos(ang)), X(sy + rad * math.sin(ang))))
        c.polygon(pts, (255, 240, 190))
    # flopped tip hanging to the side
    c.capsule(X(px + 6), X(274), X(px + 84), X(316), X(17), TEAL)
    c.capsule(X(px + 44), X(294), X(px + 62), X(306), X(15), CREAM, 0.85)
    c.circle(X(px + 92), X(322), X(19), CREAM)
    # cap brim
    c.capsule(X(px - 74), X(358), X(px + 68), X(352), X(13), CREAM)

    # left flipper (tapered) reaching down to a mug of cocoa
    c.polygon([(X(px - 84), X(462)), (X(px - 118), X(500)),
               (X(px - 132), X(560)), (X(px - 104), X(566)),
               (X(px - 76), X(516))], INK)
    c.circle(X(px - 118), X(560), X(17), INK)
    mug_x, mug_y = px - 150, 566
    c.rect(X(mug_x - 26), X(mug_y - 24), X(mug_x + 26), X(mug_y + 26), RED)
    c.ellipse(X(mug_x), X(mug_y - 24), X(26), X(8), (122, 74, 46))  # cocoa
    c.ellipse(X(mug_x), X(mug_y - 25), X(15), X(5), CREAM)          # foam
    # mug handle: a clean C-curve on the outer side + heart on the mug
    handle = []
    for i in range(17):
        ang = -math.pi * 0.72 + i / 16 * math.pi * 1.44
        handle.append((X(mug_x - 24 + 17 * math.cos(ang)),
                       X(mug_y + 18 * math.sin(ang))))
    c.polyline(handle, X(6), RED)
    c.circle(X(mug_x - 7), X(mug_y - 2), X(7), CREAM)
    c.circle(X(mug_x + 7), X(mug_y - 2), X(7), CREAM)
    c.polygon([(X(mug_x - 13), X(mug_y + 1)), (X(mug_x + 13), X(mug_y + 1)),
               (X(mug_x), X(mug_y + 17))], CREAM)
    # steam curls rising as little hearts
    for dx, dy, r in [(-12, -52, 6), (8, -72, 7), (-4, -94, 5)]:
        hx, hy = mug_x + dx, mug_y + dy
        c.circle(X(hx - r * 0.55), X(hy), X(r * 0.62), (255, 214, 200), 0.9)
        c.circle(X(hx + r * 0.55), X(hy), X(r * 0.62), (255, 214, 200), 0.9)
        c.polygon([(X(hx - r), X(hy + r * 0.3)), (X(hx + r), X(hy + r * 0.3)),
                   (X(hx), X(hy + r * 1.5))], (255, 214, 200), 0.9)

    # right flipper (tapered) raised, holding a GIANT match to the lamp
    c.polygon([(X(px + 78), X(500)), (X(px + 116), X(452)),
               (X(px + 158), X(386)), (X(px + 128), X(372)),
               (X(px + 84), X(438)), (X(px + 62), X(484))], INK)
    # matchstick from flipper tip up to the lamp glass
    mx0, my0 = px + 146, 398
    mx1, my1 = 634, 300
    c.capsule(X(mx0), X(my0), X(mx1), X(my1), X(7), (232, 196, 140))
    c.capsule(X(mx0), X(my0), X(mx1), X(my1), X(3), (250, 226, 178))
    # flame where match meets lamp, just outside the glass
    fx, fy = mx1 - 2, my1 - 8
    c.circle(X(fx), X(fy), X(30), WARM, 0.30)
    c.ellipse(X(fx), X(fy), X(11), X(20), (255, 140, 40), 0.95)
    c.ellipse(X(fx), X(fy + 4), X(6.5), X(13), WARM)
    c.ellipse(X(fx), X(fy + 7), X(3.2), X(7), (255, 250, 220))
    # flipper tip gripping the match
    c.circle(X(px + 146), X(390), X(18), INK)

    # scarf wrapped low around the neck (beak stays clear above it),
    # with a striped tail hanging down the belly
    c.capsule(X(px - 58), X(466), X(px + 58), X(460), X(14), RED)
    c.capsule(X(px - 58), X(462), X(px + 58), X(456), X(4), CREAM, 0.65)
    c.polygon([(X(px + 36), X(466)), (X(px + 66), X(462)),
               (X(px + 60), X(532)), (X(px + 34), X(526))], RED)
    for dy in (492, 512):
        c.capsule(X(px + 36), X(dy), X(px + 63), X(dy - 3), X(4), CREAM, 0.8)
    for dx in range(38, 62, 6):  # fringe
        c.capsule(X(px + dx), X(528), X(px + dx), X(540), X(2.5), RED)

    # alarm clock on the rock: the shift is NOT over yet (hands near dawn)
    ax, ay = 764, 626
    c.capsule(X(ax - 14), X(ay + 22), X(ax - 22), X(ay + 36), X(4), INK)
    c.capsule(X(ax + 14), X(ay + 22), X(ax + 22), X(ay + 36), X(4), INK)
    c.circle(X(ax - 20), X(ay - 26), X(11), WARM)   # bells
    c.circle(X(ax + 20), X(ay - 26), X(11), WARM)
    c.circle(X(ax), X(ay), X(30), RED)
    c.circle(X(ax), X(ay), X(24), CREAM)
    for i in range(12):
        ang = i * math.pi / 6
        c.circle(X(ax + 19 * math.cos(ang)), X(ay + 19 * math.sin(ang)),
                 X(1.8), INK)
    c.capsule(X(ax), X(ay), X(ax + 3), X(ay - 15), X(3.5), INK)   # hour
    c.capsule(X(ax), X(ay), X(ax - 13), X(ay + 8), X(2.5), RED_DK)  # minute
    c.circle(X(ax), X(ay), X(3.5), RED_DK)

    # a few foreground wavelets lapping the rock
    for x, y, ln in [(120, 700, 60), (300, 724, 80), (760, 716, 70),
                     (880, 700, 56), (520, 740, 90)]:
        pts = [(X(x + i * ln / 12),
                X(y + 5 * math.sin(i / 12 * 2 * math.pi))) for i in range(13)]
        c.polyline(pts, X(3), (160, 210, 232), 0.55)


# ---------------------------------------------------------------- PNG out
def write_png(path, w, h, rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    canvas = Canvas(W * SS, H * SS)
    draw(canvas)
    w, h, rgb = canvas.downscale(SS)
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out, w, h, rgb)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        size = write_png(out, w, h, rgb)
    print(f"wrote {out} ({w}x{h}, {size} bytes)")


if __name__ == "__main__":
    main()
