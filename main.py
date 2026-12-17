#!/usr/bin/env python3
"""Sofa Fluff Denial: a golden retriever, proudly innocent, amid exploded
sofa-cushion fluff. Original editorial-cartoon scene drawn with a small
stdlib-only rasterizer (supersampled 2x, box-downscaled, PNG via zlib).
Writes /output/entry.png (1024x1024). An optional argv[1] overrides the
output path for local testing; the grader runs with no arguments.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2                      # supersample factor for antialiasing
CW, CH = W * SS, H * SS

# palette
INK    = (74, 48, 32)       # warm brown outline
WALL_T = (250, 231, 196)
WALL_B = (243, 205, 155)
FLOOR  = (176, 118, 72)
FLOOR_D= (150, 96, 56)
RUG    = (196, 84, 76)
RUG_D  = (168, 64, 60)
SOFA   = (46, 128, 134)     # teal sofa
SOFA_D = (34, 102, 110)
SOFA_L = (74, 156, 160)
CUSH   = (238, 164, 76)     # mustard cushion (the victim)
CUSH_D = (210, 132, 52)
GOLD   = (232, 168, 84)     # retriever coat
GOLD_D = (198, 128, 54)
GOLD_L = (247, 203, 128)
CREAM  = (252, 238, 205)
FLUFF  = (255, 253, 248)
FLUFF_S= (226, 222, 214)    # fluff shading
NOSE   = (52, 36, 34)
PINK   = (240, 150, 140)
HALO   = (255, 205, 64)
WHITE  = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def _span(self, y, x0, x1, c):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0); x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        i = (y * CW + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, c):
        x0, y0 = int(x * SS), int(y * SS)
        x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
        for yy in range(y0, y1 + 1):
            self._span(yy, x0, x1, c)

    def ellipse(self, cx, cy, rx, ry, c, rot=0.0):
        if rot:
            pts = []
            for i in range(72):
                a = 2 * math.pi * i / 72
                ex, ey = rx * math.cos(a), ry * math.sin(a)
                pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                            cy + ex * math.sin(rot) + ey * math.cos(rot)))
            self.poly(pts, c)
            return
        y0 = int((cy - ry) * SS); y1 = int((cy + ry) * SS)
        for yy in range(y0, y1 + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self._span(yy, int((cx - dx) * SS), int((cx + dx) * SS), c)

    def poly(self, pts, c):
        P = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in P]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(P)
        for yy in range(y0, y1 + 1):
            yc = yy + 0.5
            xs = []
            for i in range(n):
                x1, y1p = P[i]; x2, y2p = P[(i + 1) % n]
                if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                    xs.append(x1 + (yc - y1p) * (x2 - x1) / (y2p - y1p))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i]), int(xs[i + 1]), c)

    def line(self, x1, y1, x2, y2, w, c):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 2))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, c)

    def path(self, pts, w, c):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], w, c)

    def arc(self, cx, cy, rx, ry, a0, a1, w, c):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], w, c)
            prev = p

    # outlined variants: ink silhouette slightly larger, then fill
    def oellipse(self, cx, cy, rx, ry, c, rot=0.0, ow=5):
        self.ellipse(cx, cy, rx + ow / 2, ry + ow / 2, INK, rot)
        self.ellipse(cx, cy, rx, ry, c, rot)

    def orect(self, x, y, w, h, c, r=18, ow=5):
        self.rrect(x - ow / 2, y - ow / 2, w + ow, h + ow, INK, r + ow / 2)
        self.rrect(x, y, w, h, c, r)

    def rrect(self, x, y, w, h, c, r=18):
        r = min(r, w / 2, h / 2)
        self.rect(x + r, y, w - 2 * r, h, c)
        self.rect(x, y + r, w, h - 2 * r, c)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.ellipse(cx, cy, r, r, c)

    def opoly(self, pts, c, ow=5):
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        big = []
        for x, y in pts:
            d = math.hypot(x - cx, y - cy) or 1
            big.append((x + (x - cx) / d * ow / 2, y + (y - cy) / d * ow / 2))
        self.poly(big, INK)
        self.poly(pts, c)


# ---- tiny 5x7 bitmap font (only the glyphs the speech bubble needs) ----
FONT = {
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ' ': ["00000"] * 7,
}


def draw_text(cv, text, cx, cy, scale, c):
    w = len(text) * 6 * scale - scale
    x = cx - w / 2
    y = cy - 7 * scale / 2
    for ch in text:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    cv.rect(x + gx * scale, y + gy * scale,
                            scale * 0.94, scale * 0.94, c)
        x += 6 * scale


def fluff_puff(cv, cx, cy, r, seed=0):
    """One cloud-like puff of cushion stuffing with a soft outline."""
    blobs = [(0, 0, 1.0), (-0.62, 0.18, 0.68), (0.62, 0.16, 0.72),
             (-0.3, -0.42, 0.66), (0.34, -0.4, 0.7), (0, 0.34, 0.78)]
    for dx, dy, s in blobs:
        cv.ellipse(cx + dx * r, cy + dy * r + 3, r * s, r * s * 0.86, FLUFF_S)
    for dx, dy, s in blobs:
        cv.ellipse(cx + dx * r, cy + dy * r, r * s, r * s * 0.86, FLUFF)
    # a couple of inner swirl hints
    cv.arc(cx - r * 0.25, cy + r * 0.05, r * 0.3, r * 0.22,
           math.pi * 0.15, math.pi * 1.25, 3.5, FLUFF_S)
    cv.arc(cx + r * 0.35, cy - r * 0.2, r * 0.24, r * 0.18,
           math.pi * 1.1, math.pi * 2.15, 3.5, FLUFF_S)


def feather(cv, cx, cy, length, ang):
    """A single escaped feather."""
    tip = (cx + length * math.cos(ang), cy + length * math.sin(ang))
    cv.ellipse((cx + tip[0]) / 2, (cy + tip[1]) / 2, length / 2,
               length * 0.16, FLUFF, rot=ang)
    cv.line(cx, cy, tip[0], tip[1], 3, FLUFF_S)


def draw(cv):
    # ---------- room ----------
    for i in range(64):                      # wall gradient
        t = i / 63
        c = tuple(int(WALL_T[k] + (WALL_B[k] - WALL_T[k]) * t) for k in range(3))
        cv.rect(0, i * 12, W, 12, c)
    cv.rect(0, 768, W, H - 768, FLOOR)
    for i in range(6):                       # floorboards
        cv.rect(0, 786 + i * 42, W, 5, FLOOR_D)
    cv.rect(0, 760, W, 10, (222, 182, 132))  # skirting
    # crooked picture frame (collateral damage)
    cv.opoly([(96, 96), (300, 128), (282, 292), (80, 258)], (146, 96, 58))
    cv.poly([(112, 116), (284, 142), (270, 272), (98, 242)], (196, 226, 232))
    cv.ellipse(196, 196, 44, 44, (250, 208, 92))          # sun in picture
    cv.poly([(104, 240), (170, 186), (222, 232), (268, 200), (270, 272),
             (98, 242)], (120, 176, 116))
    # rug
    cv.oellipse(512, 918, 452, 96, RUG, ow=6)
    cv.ellipse(512, 918, 392, 76, RUG_D)
    cv.ellipse(512, 918, 320, 56, RUG)

    # ---------- sofa (behind the dog) ----------
    cv.orect(88, 428, 848, 300, SOFA, r=52, ow=7)          # backrest
    cv.orect(88, 428, 848, 86, SOFA_L, r=52, ow=0)         # top light
    cv.rect(120, 470, 784, 8, SOFA_D)
    # seat cushions
    cv.orect(150, 640, 330, 118, SOFA_L, r=30, ow=6)
    cv.orect(544, 640, 330, 118, SOFA_L, r=30, ow=6)
    cv.orect(70, 560, 128, 250, SOFA_D, r=46, ow=7)        # arms
    cv.orect(826, 560, 128, 250, SOFA_D, r=46, ow=7)
    cv.rect(96, 806, 40, 44, INK); cv.rect(888, 806, 40, 44, INK)  # feet
    # surviving throw pillow, left, slightly askew
    cv.opoly([(196, 520), (322, 496), (344, 622), (214, 646)], CUSH, ow=6)
    cv.ellipse(272, 570, 16, 16, CUSH_D)
    # THE victim: torn mustard cushion on the right seat, guts out
    cv.opoly([(648, 528), (836, 556), (820, 706), (662, 694),
              (692, 626), (646, 604)], CUSH, ow=6)
    cv.poly([(696, 552), (792, 574), (758, 642), (692, 622)], (120, 72, 40))
    for (x1, y1, x2, y2) in [(696, 552, 728, 590), (792, 574, 756, 600),
                             (758, 642, 720, 614), (692, 622, 728, 598)]:
        cv.line(x1, y1, x2, y2, 6, CUSH_D)                 # torn flaps
    fluff_puff(cv, 744, 594, 60)                           # erupting stuffing
    fluff_puff(cv, 682, 552, 38)
    fluff_puff(cv, 798, 646, 42)
    # stuffing spilling off the sofa edge
    fluff_puff(cv, 830, 742, 46)
    fluff_puff(cv, 168, 742, 42)

    # flying fluff + feathers in the air
    for (x, y, r) in [(150, 392, 34), (262, 330, 26), (858, 360, 38),
                      (908, 478, 28), (756, 300, 24), (120, 520, 24),
                      (330, 428, 20), (690, 420, 22)]:
        fluff_puff(cv, x, y, r)
    feather(cv, 356, 300, 74, -0.7)
    feather(cv, 812, 246, 84, 0.5)
    feather(cv, 176, 640, 66, 2.6)
    # motion swooshes

    # ---------- the dog (center, sitting proudly upright) ----------
    # tail curving out to the right, tip in the fluff
    cv.path([(640, 856), (756, 880), (838, 842), (862, 782)], 64, INK)
    cv.path([(640, 856), (756, 880), (838, 842), (862, 782)], 52, GOLD_D)
    cv.path([(640, 850), (748, 870), (828, 834)], 26, GOLD)
    # haunches
    cv.oellipse(392, 822, 108, 96, GOLD, ow=7)
    cv.oellipse(632, 822, 108, 96, GOLD, ow=7)
    # body: proud upright chest
    cv.opoly([(512, 468), (622, 540), (664, 700), (640, 872),
              (384, 872), (360, 700), (402, 540)], GOLD, ow=7)
    cv.ellipse(512, 700, 108, 168, GOLD_L)                 # chest
    cv.ellipse(512, 716, 78, 132, CREAM)
    # chest fur zigzag
    for i, yy in enumerate(range(600, 800, 42)):
        cv.poly([(478, yy), (512, yy + 30), (546, yy), (530, yy + 8),
                 (512, yy + 34), (494, yy + 8)], GOLD_L)
    # front leg planted straight (left)
    cv.opoly([(428, 686), (472, 686), (484, 884), (416, 884)], GOLD, ow=6)
    cv.oellipse(450, 892, 52, 30, GOLD_L, ow=6)            # paw
    for dx in (-18, 0, 18):
        cv.line(450 + dx, 876, 450 + dx, 900, 5, INK)
    # hind paws peeking out
    cv.oellipse(330, 906, 58, 30, GOLD_L, ow=6)
    cv.oellipse(694, 906, 58, 30, GOLD_L, ow=6)
    for dx in (-20, 0, 20):
        cv.line(330 + dx, 890, 330 + dx, 914, 5, INK)
        cv.line(694 + dx, 890, 694 + dx, 914, 5, INK)
    # raised right paw: "wasn't me" wave
    cv.path([(618, 640), (716, 566), (762, 478)], 76, INK)
    cv.path([(618, 640), (716, 566), (762, 478)], 62, GOLD)
    cv.oellipse(770, 448, 52, 58, GOLD_L, ow=6)            # raised paw pad
    cv.ellipse(770, 464, 24, 20, PINK)
    for (dx, dy) in [(-30, -34), (0, -44), (30, -34)]:
        cv.ellipse(770 + dx, 448 + dy, 13, 16, PINK)
    # wave motion arcs
    cv.arc(770, 448, 90, 90, -0.9, 0.15, 7, INK)
    cv.arc(770, 448, 120, 120, -0.85, 0.1, 7, INK)

    # ears (floppy, darker) behind head
    cv.oellipse(372, 420, 66, 128, GOLD_D, rot=0.28, ow=7)
    cv.oellipse(652, 420, 66, 128, GOLD_D, rot=-0.28, ow=7)
    cv.ellipse(380, 446, 36, 92, (176, 108, 44), rot=0.28)
    cv.ellipse(644, 446, 36, 92, (176, 108, 44), rot=-0.28)
    # head, chin held high
    cv.oellipse(512, 392, 152, 140, GOLD, ow=7)
    cv.ellipse(512, 330, 120, 82, GOLD_L)                  # forehead light
    cv.ellipse(512, 392, 152, 140, GOLD)                   # re-cover, keep rim
    cv.ellipse(470, 312, 74, 46, GOLD_L)
    # muzzle
    cv.oellipse(512, 468, 88, 62, CREAM, ow=6)
    cv.oellipse(512, 428, 40, 28, NOSE, ow=4)
    cv.ellipse(496, 418, 13, 8, (140, 120, 118))           # nose shine
    cv.line(512, 456, 512, 484, 6, INK)
    # smug asymmetric smile, mouth shut tight
    cv.arc(478, 470, 36, 26, math.pi * 0.08, math.pi * 0.62, 7, INK)
    cv.arc(548, 462, 34, 30, math.pi * 0.38, math.pi * 0.95, 7, INK)
    cv.line(580, 452, 596, 440, 7, INK)                    # smirk flick
    # eyes: side-eye, looking pointedly away (to viewer's left)
    for ex in (446, 578):
        cv.oellipse(ex, 384, 34, 38, WHITE, ow=5)
        cv.ellipse(ex - 16, 392, 15, 19, NOSE)             # pupils far left
        cv.ellipse(ex - 21, 384, 5, 6, WHITE)
        cv.arc(ex, 384, 38, 42, math.pi * 1.08, math.pi * 1.92, 8, INK)  # lid
    # raised innocent brows
    cv.arc(446, 332, 40, 26, math.pi * 1.12, math.pi * 1.88, 9, GOLD_D)
    cv.arc(578, 332, 40, 26, math.pi * 1.12, math.pi * 1.88, 9, GOLD_D)
    # blush of pure innocence
    cv.ellipse(408, 452, 30, 17, PINK)
    cv.ellipse(616, 452, 30, 17, PINK)
    # halo of innocence, slightly tilted
    cv.ellipse(512, 216, 104, 30, INK, rot=-0.07)
    cv.ellipse(512, 216, 104, 30, HALO, rot=-0.07)
    cv.ellipse(512, 216, 74, 17, WALL_T, rot=-0.07)
    for (x, y) in [(386, 196), (640, 182), (512, 158)]:
        cv.path([(x - 16, y), (x + 16, y)], 6, HALO)
        cv.path([(x, y - 16), (x, y + 16)], 6, HALO)
    # evidence: fluff tuft stuck on head + one on the nose bridge
    fluff_puff(cv, 596, 288, 34)
    fluff_puff(cv, 424, 268, 24)
    feather(cv, 470, 250, 66, -2.2)

    # ---------- foreground fluff piles ----------
    for (x, y, r) in [(140, 920, 58), (262, 956, 48), (880, 922, 60),
                      (768, 962, 46), (512, 972, 52), (70, 830, 40),
                      (956, 826, 42), (402, 946, 36), (626, 946, 36)]:
        fluff_puff(cv, x, y, r)
    feather(cv, 240, 880, 78, 0.25)
    feather(cv, 800, 884, 78, 2.9)
    # torn fabric scrap in front
    cv.opoly([(150, 812), (238, 792), (258, 848), (196, 830), (172, 862)],
             CUSH, ow=5)

    # ---------- speech bubble ----------
    cv.opoly([(656, 84), (962, 84), (962, 222), (656, 222)], WHITE, ow=7)
    cv.poly([(700, 218), (648, 292), (772, 222)], WHITE)   # tail
    cv.path([(700, 216), (652, 288)], 7, INK)
    cv.path([(768, 220), (656, 290)], 7, INK)
    draw_text(cv, "WASN'T", 809, 124, 8, INK)
    draw_text(cv, "ME!", 809, 184, 8, (196, 64, 52))


def encode_png(cv):
    raw = bytearray()
    px = cv.px
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = r0 + 2 * x * 3
            i1 = r1 + 2 * x * 3
            raw.append((px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2)
            raw.append((px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2)
            raw.append((px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    cv = Canvas()
    draw(cv)
    data = encode_png(cv)
    d = os.path.dirname(out)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
