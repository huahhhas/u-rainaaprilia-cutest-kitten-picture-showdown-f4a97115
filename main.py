#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — entry program.

Draws one endearing picture of a tiny ginger kitten curled asleep in a
warm sunbeam on a windowsill, using only the Python standard library
(zlib + struct for PNG encoding). No network, no external assets.

Writes the picture to <OUTPUT_DIR>/entry.png (OUTPUT_DIR defaults to
/output, which is what the grader uses). Output is deterministic:
the same bytes on every run.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# --- palette (flat, limited: keeps the PNG small) ---
CREAM = (247, 234, 211)      # background
SUNBEAM = (252, 240, 203)    # soft light wash
SILL = (198, 155, 106)       # windowsill wood
SILL_DARK = (170, 128, 82)   # sill edge / shadow
GINGER = (232, 150, 60)      # kitten fur
GINGER_DARK = (214, 126, 43) # stripes / tail shading
GINGER_LIGHT = (245, 178, 96)
BELLY = (251, 227, 184)      # belly / muzzle patch
PINK = (242, 160, 160)       # inner ear / blush
NOSE = (232, 106, 122)       # nose
YARN = (214, 69, 69)         # yarn ball
YARN_DARK = (168, 50, 50)    # yarn thread
OUTLINE = (138, 90, 43)      # soft brown outline
WHISKER = (250, 240, 220)    # whiskers
WHITE = (255, 252, 244)

buf = bytearray(bytes(CREAM) * (W * H))


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = color


def blend_px(x, y, color, alpha):
    """Blend color over the current pixel (alpha 0..1)."""
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * (1 - alpha) + color[0] * alpha)
        buf[i + 1] = int(buf[i + 1] * (1 - alpha) + color[1] * alpha)
        buf[i + 2] = int(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def fill_rect(x0, y0, x1, y1, color):
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(W, x1); y1 = min(H, y1)
    row = bytes(color) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def fill_ellipse(cx, cy, rx, ry, color):
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        x0 = max(0, int(cx - dx))
        x1 = min(W, int(cx + dx) + 1)
        row = bytes(color) * (x1 - x0)
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def fill_circle(cx, cy, r, color):
    fill_ellipse(cx, cy, r, r, color)


def fill_poly(points, color):
    """Scanline fill of a simple polygon."""
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        xs = []
        n = len(points)
        for k in range(n):
            x1, y1 = points[k]
            x2, y2 = points[(k + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            x0 = max(0, int(xs[j]))
            x1 = min(W, int(xs[j + 1]) + 1)
            if x1 > x0:
                row = bytes(color) * (x1 - x0)
                i = (y * W + x0) * 3
                buf[i:i + len(row)] = row


def blend_poly(points, color, alpha):
    """Polygon fill blended over the background (soft light wash)."""
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        xs = []
        n = len(points)
        for k in range(n):
            x1, y1 = points[k]
            x2, y2 = points[(k + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            for x in range(max(0, int(xs[j])), min(W, int(xs[j + 1]) + 1)):
                blend_px(x, y, color, alpha)


def disc(cx, cy, r, color):
    fill_circle(int(cx), int(cy), int(r), color)


def thick_line(x0, y0, x1, y1, width, color):
    """Draw a thick line by stamping discs along it."""
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / max(1.0, width / 3)))
    r = width / 2.0
    for s in range(steps + 1):
        t = s / steps
        disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    """Draw an elliptical arc (angles in degrees) as a thick curve."""
    steps = max(8, int(abs(a1 - a0) / 3))
    r = width / 2.0
    for s in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * s / steps)
        disc(cx + rx * math.cos(a), cy + ry * math.sin(a), r, color)


def bezier(points, width, color, steps=60):
    """Quadratic/cubic bezier stroked with discs."""
    n = len(points) - 1
    for s in range(steps + 1):
        t = s / steps
        x = y = 0.0
        for k, (px, py) in enumerate(points):
            b = math.comb(n, k) * (t ** k) * ((1 - t) ** (n - k))
            x += b * px
            y += b * py
        disc(x, y, width / 2.0, color)


def draw():
    # --- soft cream background + diagonal sunbeam wash ---
    blend_poly([(0, 150), (1024, 20), (1024, 430), (0, 560)],
               SUNBEAM, 0.55)
    blend_poly([(0, 620), (1024, 480), (1024, 700), (0, 840)],
               SUNBEAM, 0.30)

    # --- windowsill ---
    fill_rect(0, 812, 1024, 1024, SILL)
    fill_rect(0, 812, 1024, 824, SILL_DARK)
    # soft shadow under the kitten on the sill
    fill_ellipse(540, 838, 330, 26, (178, 138, 92))

    # --- body: curled ball ---
    fill_ellipse(500, 650, 305, 175, GINGER)
    # belly patch
    fill_ellipse(520, 690, 205, 105, BELLY)
    # back stripes (gentle arcs on the body)
    arc(420, 620, 150, 110, 195, 265, 16, GINGER_DARK)
    arc(500, 600, 170, 120, 200, 260, 16, GINGER_DARK)
    arc(580, 620, 150, 110, 275, 345, 16, GINGER_DARK)

    # --- tail: wrapped around the front of the curled body ---
    bezier([(235, 700), (300, 830), (480, 880), (660, 850), (760, 760)],
           52, GINGER_DARK)
    bezier([(235, 700), (300, 830), (480, 880), (660, 850), (760, 760)],
           40, GINGER)
    # tail stripes
    for (tx, ty) in [(330, 815), (470, 862), (620, 858), (715, 815)]:
        disc(tx, ty, 12, GINGER_DARK)
    disc(760, 760, 20, GINGER_LIGHT)  # tail tip

    # --- ears (behind head) ---
    fill_poly([(545, 470), (575, 360), (640, 440)], GINGER)
    fill_poly([(700, 440), (765, 360), (795, 470)], GINGER)
    fill_poly([(568, 448), (585, 388), (622, 438)], PINK)
    fill_poly([(718, 438), (755, 388), (772, 448)], PINK)

    # --- head ---
    fill_circle(670, 540, 135, GINGER)
    # muzzle patch
    fill_ellipse(670, 600, 78, 52, BELLY)
    # forehead stripes
    arc(670, 500, 55, 55, 200, 250, 12, GINGER_DARK)
    arc(670, 500, 55, 55, 290, 340, 12, GINGER_DARK)
    arc(670, 500, 30, 30, 230, 310, 10, GINGER_DARK)
    # blush
    fill_ellipse(585, 590, 26, 15, PINK)
    fill_ellipse(755, 590, 26, 15, PINK)

    # --- closed happy eyes (gentle downward curves) ---
    arc(600, 545, 30, 22, 15, 165, 9, OUTLINE)
    arc(740, 545, 30, 22, 15, 165, 9, OUTLINE)

    # --- pink nose + tiny mouth ---
    fill_poly([(655, 585), (685, 585), (670, 603)], NOSE)
    arc(670, 612, 16, 12, 10, 170, 6, OUTLINE)

    # --- whiskers ---
    for (x0, y0, x1, y1) in [
            (585, 585, 495, 560), (585, 600, 500, 600), (585, 615, 505, 640),
            (755, 585, 845, 560), (755, 600, 840, 600), (755, 615, 835, 640)]:
        thick_line(x0, y0, x1, y1, 4, WHISKER)

    # --- tucked paws at the front of the curl ---
    fill_ellipse(430, 800, 62, 34, GINGER)
    fill_ellipse(560, 812, 62, 34, GINGER)
    arc(430, 800, 40, 20, 20, 160, 6, GINGER_DARK)
    arc(560, 812, 40, 20, 20, 160, 6, GINGER_DARK)

    # --- red yarn ball beside the kitten ---
    fill_circle(845, 745, 72, YARN)
    arc(845, 745, 55, 55, 20, 160, 8, YARN_DARK)
    arc(845, 745, 40, 40, 200, 340, 8, YARN_DARK)
    arc(845, 745, 68, 30, 250, 470, 7, YARN_DARK)
    arc(845, 745, 68, 30, 70, 290, 7, YARN_DARK)
    # loose thread curling from the ball toward the kitten's paw
    bezier([(790, 790), (720, 830), (660, 845), (620, 830)],
           7, YARN_DARK)
    disc(620, 830, 6, YARN_DARK)

    # --- soft light dots (dust motes in the sunbeam) ---
    for (dx, dy, dr) in [(250, 300, 10), (350, 210, 7), (820, 260, 9),
                         (900, 380, 6), (180, 480, 7)]:
        fill_circle(dx, dy, dr, WHITE)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw.extend(buf[y * W * 3:(y + 1) * W * 3])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw()
    size = write_png(os.path.join(out_dir, "entry.png"))
    print(f"wrote {os.path.join(out_dir, 'entry.png')} ({size} bytes)")


if __name__ == "__main__":
    main()
