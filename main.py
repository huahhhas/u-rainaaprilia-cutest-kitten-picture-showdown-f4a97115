#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — entry program.

One endearing picture: a tiny ginger kitten curled asleep in a warm
sunbeam on a windowsill, with a red yarn ball beside it. Drawn entirely
in code with the Python standard library (zlib + struct PNG encoder).
No network, no external assets, no text in the picture.

Writes <OUTPUT_DIR>/entry.png (OUTPUT_DIR defaults to /output).
Deterministic: identical bytes on every run.
"""

import math
import os
import struct
import zlib

SIZE = 1024

# --- palette ---
CREAM = (247, 234, 211)
BEAM = (252, 240, 203)
WOOD = (198, 155, 106)
WOOD_EDGE = (170, 128, 82)
SHADOW = (178, 138, 92)
FUR = (232, 150, 60)
FUR_DEEP = (214, 126, 43)
FUR_PALE = (245, 178, 96)
CREAM_FUR = (251, 227, 184)
ROSE = (242, 160, 160)
NOSE_PINK = (232, 106, 122)
BALL = (214, 69, 69)
BALL_DEEP = (168, 50, 50)
BROWN = (138, 90, 43)
WHISK = (250, 240, 220)
MILK = (255, 252, 244)


class Canvas:
    """A flat RGB pixel buffer with simple shape helpers."""

    def __init__(self, size, base):
        self.n = size
        self.px = bytearray(bytes(base) * (size * size))

    def dot(self, x, y, col):
        n = self.n
        if 0 <= x < n and 0 <= y < n:
            i = (y * n + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = col

    def wash(self, x, y, col, a):
        n = self.n
        if 0 <= x < n and 0 <= y < n:
            i = (y * n + x) * 3
            self.px[i] = int(self.px[i] * (1 - a) + col[0] * a)
            self.px[i + 1] = int(self.px[i + 1] * (1 - a) + col[1] * a)
            self.px[i + 2] = int(self.px[i + 2] * (1 - a) + col[2] * a)

    def box(self, x0, y0, x1, y1, col):
        n = self.n
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(n, x1)
        y1 = min(n, y1)
        row = bytes(col) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * n + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, col):
        n = self.n
        for y in range(max(0, cy - ry), min(n, cy + ry + 1)):
            dy = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            x0 = max(0, int(cx - dx))
            x1 = min(n, int(cx + dx) + 1)
            row = bytes(col) * (x1 - x0)
            i = (y * n + x0) * 3
            self.px[i:i + len(row)] = row

    def disc(self, cx, cy, r, col):
        self.ellipse(int(cx), int(cy), int(r), int(r), col)

    def tri(self, pts, col):
        n = self.n
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(n, max(ys) + 1)):
            xs = []
            for k in range(len(pts)):
                ax, ay = pts[k]
                bx, by = pts[(k + 1) % len(pts)]
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                x0 = max(0, int(xs[j]))
                x1 = min(n, int(xs[j + 1]) + 1)
                if x1 > x0:
                    row = bytes(col) * (x1 - x0)
                    i = (y * n + x0) * 3
                    self.px[i:i + len(row)] = row

    def poly_wash(self, pts, col, a):
        n = self.n
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(n, max(ys) + 1)):
            xs = []
            for k in range(len(pts)):
                ax, ay = pts[k]
                bx, by = pts[(k + 1) % len(pts)]
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(max(0, int(xs[j])), min(n, int(xs[j + 1]) + 1)):
                    self.wash(x, y, col, a)

    def stroke(self, x0, y0, x1, y1, w, col):
        d = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(d / max(1.0, w / 3)))
        for s in range(steps + 1):
            t = s / steps
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2.0, col)

    def curve(self, cx, cy, rx, ry, a0, a1, w, col):
        steps = max(8, int(abs(a1 - a0) / 3))
        for s in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * s / steps)
            self.disc(cx + rx * math.cos(a), cy + ry * math.sin(a), w / 2.0, col)

    def spline(self, pts, w, col, steps=60):
        m = len(pts) - 1
        for s in range(steps + 1):
            t = s / steps
            x = y = 0.0
            for k, (px, py) in enumerate(pts):
                b = math.comb(m, k) * (t ** k) * ((1 - t) ** (m - k))
                x += b * px
                y += b * py
            self.disc(x, y, w / 2.0, col)


def paint(cv):
    # warm diagonal sunbeams over the cream wall
    cv.poly_wash([(0, 150), (1024, 20), (1024, 430), (0, 560)], BEAM, 0.55)
    cv.poly_wash([(0, 620), (1024, 480), (1024, 700), (0, 840)], BEAM, 0.30)

    # wooden windowsill along the bottom
    cv.box(0, 812, 1024, 1024, WOOD)
    cv.box(0, 812, 1024, 824, WOOD_EDGE)
    cv.ellipse(540, 838, 330, 26, SHADOW)

    # curled body: one big soft ball of fur
    cv.ellipse(500, 650, 305, 175, FUR)
    cv.ellipse(520, 690, 205, 105, CREAM_FUR)
    cv.curve(420, 620, 150, 110, 195, 265, 16, FUR_DEEP)
    cv.curve(500, 600, 170, 120, 200, 260, 16, FUR_DEEP)
    cv.curve(580, 620, 150, 110, 275, 345, 16, FUR_DEEP)

    # tail wrapped around the front of the curl
    tail = [(235, 700), (300, 830), (480, 880), (660, 850), (760, 760)]
    cv.spline(tail, 52, FUR_DEEP)
    cv.spline(tail, 40, FUR)
    for tx, ty in [(330, 815), (470, 862), (620, 858), (715, 815)]:
        cv.disc(tx, ty, 12, FUR_DEEP)
    cv.disc(760, 760, 20, FUR_PALE)

    # ears, with pink insides
    cv.tri([(545, 470), (575, 360), (640, 440)], FUR)
    cv.tri([(700, 440), (765, 360), (795, 470)], FUR)
    cv.tri([(568, 448), (585, 388), (622, 438)], ROSE)
    cv.tri([(718, 438), (755, 388), (772, 448)], ROSE)

    # sleepy head
    cv.disc(670, 540, 135, FUR)
    cv.ellipse(670, 600, 78, 52, CREAM_FUR)
    cv.curve(670, 500, 55, 55, 200, 250, 12, FUR_DEEP)
    cv.curve(670, 500, 55, 55, 290, 340, 12, FUR_DEEP)
    cv.curve(670, 500, 30, 30, 230, 310, 10, FUR_DEEP)
    cv.ellipse(585, 590, 26, 15, ROSE)
    cv.ellipse(755, 590, 26, 15, ROSE)

    # closed, happy eyes
    cv.curve(600, 545, 30, 22, 15, 165, 9, BROWN)
    cv.curve(740, 545, 30, 22, 15, 165, 9, BROWN)

    # little pink nose and mouth
    cv.tri([(655, 585), (685, 585), (670, 603)], NOSE_PINK)
    cv.curve(670, 612, 16, 12, 10, 170, 6, BROWN)

    # whiskers fanning out from the muzzle
    for x0, y0, x1, y1 in [
            (585, 585, 495, 560), (585, 600, 500, 600), (585, 615, 505, 640),
            (755, 585, 845, 560), (755, 600, 840, 600), (755, 615, 835, 640)]:
        cv.stroke(x0, y0, x1, y1, 4, WHISK)

    # front paws tucked into the curl, with tiny pink toe beans
    cv.ellipse(430, 800, 62, 34, FUR)
    cv.ellipse(560, 812, 62, 34, FUR)
    cv.curve(430, 800, 40, 20, 20, 160, 6, FUR_DEEP)
    cv.curve(560, 812, 40, 20, 20, 160, 6, FUR_DEEP)
    for bx, by in [(410, 812), (430, 818), (450, 812),
                   (540, 824), (560, 830), (580, 824)]:
        cv.disc(bx, by, 7, ROSE)

    # red yarn ball, with a loose thread reaching for a paw
    cv.disc(845, 745, 72, BALL)
    cv.curve(845, 745, 55, 55, 20, 160, 8, BALL_DEEP)
    cv.curve(845, 745, 40, 40, 200, 340, 8, BALL_DEEP)
    cv.curve(845, 745, 68, 30, 250, 470, 7, BALL_DEEP)
    cv.curve(845, 745, 68, 30, 70, 290, 7, BALL_DEEP)
    cv.spline([(790, 790), (720, 830), (660, 845), (620, 830)], 7, BALL_DEEP)
    cv.disc(620, 830, 6, BALL_DEEP)

    # dust motes drifting in the sunbeam
    for dx, dy, dr in [(250, 300, 10), (350, 210, 7), (820, 260, 9),
                       (900, 380, 6), (180, 480, 7)]:
        cv.disc(dx, dy, dr, MILK)


def encode_png(cv, path):
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        raw.extend(cv.px[y * SIZE * 3:(y + 1) * SIZE * 3])
    blob = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", blob)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    cv = Canvas(SIZE, CREAM)
    paint(cv)
    size = encode_png(cv, os.path.join(out, "entry.png"))
    print("wrote %s (%d bytes)" % (os.path.join(out, "entry.png"), size))


if __name__ == "__main__":
    main()
