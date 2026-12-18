#!/usr/bin/env python3
"""Night Shift Operator: retro-futuristic mission patch.

Pure-stdlib flat screen-print illustration. A small scanline rasterizer
renders at 2x supersampling and downscales to a 1024x1024 PNG.
Central emblem: a helmeted autonomous operator robot with a headset,
raised waving arm and a steaming mug at its console, backed by a striped
retro moon, an orbit ring with a satellite, and a night skyline -- all
inside a stitched circular patch whose orange ring reads
NIGHT SHIFT / OPERATOR in bold cream lettering.
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
buf = bytearray(W * H * 3)
CLIP = None  # (cx, cy, r) in 1024-space


def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))


INK = C("#101735")      # deep navy ink / outlines
SKY = C("#16204A")      # inner night sky
BG = C("#070B18")       # cloth behind the patch
CREAM = C("#F6EBD2")
ORANGE = C("#E86A2C")
ORANGE_D = C("#C74E1D")
MUSTARD = C("#F2B134")
TEAL = C("#2EC4B6")
TEAL_D = C("#177E78")
RED = C("#E5484D")
PANEL = C("#1E2C52")


def fill_span(y, x0, x1, col):
    if y < 0 or y >= H:
        return
    if CLIP is not None:
        cx, cy, r = CLIP[0] * SS, CLIP[1] * SS, CLIP[2] * SS
        dy = y + 0.5 - cy
        if abs(dy) >= r:
            return
        dx = math.sqrt(r * r - dy * dy)
        x0 = max(x0, int(cx - dx))
        x1 = min(x1, int(cx + dx))
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(col) * n


def poly(pts, col):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]
            x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_span(y, int(xs[i]), int(xs[i + 1]), col)


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = max(0, int(cy - ry)), min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        t = (y + 0.5 - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        fill_span(y, int(cx - dx), int(cx + dx), col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def rect(x0, y0, x1, y1, col):
    poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col)


def line(x1, y1, x2, y2, w, col):
    """Thick segment with round caps."""
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    circle(x1, y1, w / 2, col)
    circle(x2, y2, w / 2, col)


def path(pts, w, col, closed=False):
    seq = list(pts) + ([pts[0]] if closed else [])
    for a, b in zip(seq, seq[1:]):
        line(a[0], a[1], b[0], b[1], w, col)


def arc_pts(cx, cy, rx, ry, a0, a1, steps=48, tilt=0.0):
    ct, st = math.cos(tilt), math.sin(tilt)
    out = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + x * ct - y * st, cy + x * st + y * ct))
    return out


def rrect(x0, y0, x1, y1, r, col):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
        pts += arc_pts(cx, cy, r, r, a0, a0 + math.pi / 2, 10)
    poly(pts, col)


def sparkle(cx, cy, r, col):
    pts = []
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.30
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    poly(pts, col)


def star5(cx, cy, r, col, rot=-math.pi / 2):
    pts = []
    for i in range(10):
        a = rot + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    poly(pts, col)


# ---- bold stroke lettering (own glyphs, x: 0..0.72, y: 0 top .. 1 bottom)
def _g_arc():
    pts = []
    for i in range(25):
        a = -0.9 - i / 24 * (2 * math.pi - 1.5)  # open on the right
        pts.append((0.36 + 0.36 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
    return pts


GLYPHS = {
    "N": [[(0, 1), (0, 0), (0.72, 1), (0.72, 0)]],
    "I": [[(0.14, 0), (0.58, 0)], [(0.36, 0), (0.36, 1)], [(0.14, 1), (0.58, 1)]],
    "G": [_g_arc(), [(0.36, 0.56), (0.72, 0.56), (0.72, 0.86)]],
    "H": [[(0, 0), (0, 1)], [(0.72, 0), (0.72, 1)], [(0, 0.5), (0.72, 0.5)]],
    "T": [[(0, 0), (0.72, 0)], [(0.36, 0), (0.36, 1)]],
    "S": [[(0.66, 0.14), (0.46, 0.0), (0.18, 0.07), (0.05, 0.27), (0.16, 0.44),
           (0.54, 0.55), (0.68, 0.72), (0.56, 0.94), (0.26, 1.0), (0.05, 0.87)]],
    "F": [[(0.68, 0), (0, 0), (0, 1)], [(0, 0.48), (0.54, 0.48)]],
    "P": [[(0, 1), (0, 0), (0.48, 0), (0.68, 0.17), (0.68, 0.38),
           (0.48, 0.55), (0, 0.55)]],
    "E": [[(0.68, 0), (0, 0), (0, 1), (0.68, 1)], [(0, 0.5), (0.54, 0.5)]],
    "R": [[(0, 1), (0, 0), (0.48, 0), (0.68, 0.17), (0.68, 0.38),
           (0.48, 0.55), (0, 0.55)], [(0.36, 0.55), (0.72, 1)]],
    "A": [[(0, 1), (0.36, 0), (0.72, 1)], [(0.15, 0.68), (0.57, 0.68)]],
}


def glyph(ch, pos, right, down, col):
    """Draw one letter; local x scaled 58, y scaled 66, stroke 11."""
    def tf(p):
        lx, ly = (p[0] - 0.36) * 58, (p[1] - 0.5) * 66
        return (pos[0] + right[0] * lx + down[0] * ly,
                pos[1] + right[1] * lx + down[1] * ly)
    if ch == "O":
        pts = [tf((0.36 + 0.36 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
               for a in [i * 2 * math.pi / 40 for i in range(40)]]
        path(pts, 11, col, closed=True)
        return
    for stroke in GLYPHS[ch]:
        path([tf(p) for p in stroke], 11, col)


def ring_text():
    cx = cy = 512
    radius = 423
    top = "NIGHT SHIFT"
    step = math.radians(10.4)
    start = -step * (len(top) - 1) / 2
    for i, ch in enumerate(top):
        if ch == " ":
            continue
        th = start + i * step
        pos = (cx + radius * math.sin(th), cy - radius * math.cos(th))
        right = (math.cos(th), math.sin(th))
        down = (-math.sin(th), math.cos(th))
        glyph(ch, pos, right, down, CREAM)
    bottom = "OPERATOR"
    start = -step * (len(bottom) - 1) / 2
    for i, ch in enumerate(bottom):
        th = start + i * step
        pos = (cx + radius * math.sin(th), cy + radius * math.cos(th))
        right = (math.cos(th), -math.sin(th))
        down = (math.sin(th), math.cos(th))
        glyph(ch, pos, right, down, CREAM)
    star5(cx - radius, cy, 26, CREAM)
    star5(cx + radius, cy, 26, CREAM)


def draw():
    global CLIP
    rect(0, 0, 1024, 1024, BG)
    # faint cloth stars outside the patch
    for x, y, r in ((70, 90, 5), (150, 40, 4), (940, 70, 5), (975, 180, 4),
                    (55, 930, 5), (140, 985, 4), (950, 950, 5), (880, 990, 4),
                    (40, 480, 4), (985, 520, 4)):
        sparkle(x, y, r * 2.2, C("#2A3766"))

    # ---- patch body: cream edge, navy pinstripe, orange letter ring
    circle(512, 512, 490, CREAM)
    circle(512, 512, 478, INK)
    circle(512, 512, 468, ORANGE)
    # screen-print shading on the ring: darker arc low on the band
    path(arc_pts(512, 512, 455, 455, math.radians(25), math.radians(155), 60),
         16, ORANGE_D)
    circle(512, 512, 378, CREAM)
    circle(512, 512, 368, SKY)
    ring_text()
    # stitching just inside the cream edge
    for i in range(72):
        a = i * 2 * math.pi / 72
        x1, y1 = 512 + 481 * math.cos(a), 512 + 481 * math.sin(a)
        a2 = a + 0.045
        x2, y2 = 512 + 481 * math.cos(a2), 512 + 481 * math.sin(a2)
        line(x1, y1, x2, y2, 5, ORANGE_D)

    # ---- inner scene, clipped to the field
    CLIP = (512, 512, 368)

    # striped retro moon behind the operator
    circle(512, 438, 222, MUSTARD)
    circle(512, 438, 222, MUSTARD)
    for y, h in ((520, 10), (552, 14), (590, 18), (634, 24)):
        rect(290, y, 734, y + h, SKY)
    # moon rim light crescent on the upper left
    path(arc_pts(512, 438, 205, 205, math.radians(150), math.radians(255), 40),
         13, CREAM)

    # stars + sparkles (kept off the moon where possible)
    for x, y, r, col in ((245, 300, 17, CREAM), (300, 205, 12, TEAL),
                         (760, 250, 15, CREAM), (820, 420, 12, MUSTARD),
                         (205, 470, 13, TEAL), (690, 185, 11, CREAM),
                         (350, 250, 9, CREAM), (815, 590, 10, CREAM)):
        sparkle(x, y, r, col)
    for x, y in ((270, 390), (735, 330), (640, 225), (420, 195), (195, 590),
                 (845, 500)):
        circle(x, y, 5, CREAM)

    # small ringed planet, upper left
    circle(272, 318, 27, TEAL)
    circle(272, 318, 27, TEAL)
    path(arc_pts(272, 318, 27, 27, math.radians(120), math.radians(235), 24),
         8, CREAM)
    path(arc_pts(272, 318, 52, 15, math.radians(8), math.radians(172), 32,
                 tilt=math.radians(-16)), 8, MUSTARD)

    # orbit ring, back half (behind the robot)
    tilt = math.radians(-16)
    path(arc_pts(512, 512, 338, 112, math.radians(180), math.radians(360), 72,
                 tilt=tilt), 13, CREAM)
    path(arc_pts(512, 512, 338, 112, math.radians(180), math.radians(360), 72,
                 tilt=tilt), 5, TEAL)

    # night skyline silhouettes at the field edges
    for x0, x1, top in ((150, 225, 700), (225, 300, 745), (300, 355, 715),
                        (675, 745, 725), (745, 815, 690), (815, 880, 740)):
        rect(x0, top, x1, 880, C("#0D1531"))
    for x, y in ((185, 735), (260, 775), (325, 750), (710, 760), (780, 725),
                 (845, 775), (185, 790), (780, 790)):
        rect(x, y, x + 13, y + 17, MUSTARD)

    # ---- the operator robot
    # raised right arm (viewer right), behind the torso edge
    line(632, 648, 722, 566, 58, INK)
    line(632, 648, 722, 566, 44, TEAL_D)
    line(722, 566, 748, 478, 54, INK)
    line(722, 566, 748, 478, 40, TEAL)
    # waving hand: palm + three fingers
    for fx, fy in ((716, 408), (750, 396), (782, 414)):
        line(748, 462, fx, fy, 30, INK)
        line(748, 462, fx, fy, 19, CREAM)
    circle(748, 462, 37, INK)
    circle(748, 462, 30, CREAM)
    circle(748, 462, 12, ORANGE)
    # left arm down to the console
    line(392, 648, 338, 742, 58, INK)
    line(392, 648, 338, 742, 44, TEAL_D)
    circle(332, 758, 34, INK)
    circle(332, 758, 27, CREAM)

    # torso: cream suit, navy outline, orange chest V, dark chest panel
    poly([(388, 612), (636, 612), (676, 812), (348, 812)], INK)
    poly([(398, 622), (626, 622), (662, 802), (362, 802)], CREAM)
    poly([(462, 622), (562, 622), (512, 706)], ORANGE)
    rrect(444, 700, 580, 792, 20, INK)
    rrect(452, 708, 572, 784, 15, PANEL)
    # crescent badge on the chest panel
    circle(512, 738, 24, MUSTARD)
    circle(524, 730, 20, PANEL)
    for x, col in ((478, TEAL), (512, RED), (546, MUSTARD)):
        circle(x, 772, 8, col)
    # collar
    poly([(440, 600), (584, 600), (556, 648), (468, 648)], TEAL_D)
    poly([(452, 606), (572, 606), (550, 640), (474, 640)], TEAL)

    # helmet dome
    ellipse(512, 452, 160, 154, INK)
    ellipse(512, 452, 150, 144, CREAM)
    # orange crown stripe
    path(arc_pts(512, 452, 128, 122, math.radians(205), math.radians(335), 48),
         26, ORANGE)
    # forehead crescent badge
    circle(512, 348, 21, INK)
    circle(512, 348, 17, MUSTARD)
    circle(520, 342, 14, ORANGE)
    # antenna + beacon star
    line(512, 312, 512, 258, 12, INK)
    star5(512, 240, 30, ORANGE)
    star5(512, 240, 30, ORANGE)
    circle(512, 240, 9, CREAM)
    # ear cups / headset
    for ex in (356, 668):
        circle(ex, 478, 46, INK)
        circle(ex, 478, 38, TEAL)
        circle(ex, 478, 20, ORANGE)
        circle(ex, 478, 9, INK)
    # visor face
    rrect(398, 398, 626, 552, 62, TEAL_D)
    rrect(408, 408, 616, 542, 54, INK)
    # glowing eyes + highlights
    for ex in (466, 558):
        ellipse(ex, 468, 24, 33, MUSTARD)
        circle(ex - 7, 454, 8, CREAM)
    # smile grille
    path(arc_pts(512, 492, 34, 26, math.radians(25), math.radians(155), 28),
         10, TEAL)
    # cheeks
    circle(438, 512, 12, ORANGE)
    circle(586, 512, 12, ORANGE)
    # headset mic boom to the mouth
    path([(668, 512), (640, 556), (578, 560)], 11, INK)
    circle(572, 560, 13, ORANGE)
    circle(572, 560, 6, INK)

    # orbit ring, front half (across the waist, under the console)
    path(arc_pts(512, 512, 338, 112, math.radians(18), math.radians(162), 72,
                 tilt=tilt), 13, CREAM)
    path(arc_pts(512, 512, 338, 112, math.radians(18), math.radians(162), 72,
                 tilt=tilt), 5, ORANGE)
    # satellite riding the orbit, upper right
    sx, sy = 756, 336
    poly([(sx - 58, sy - 16), (sx - 22, sy - 30), (sx - 14, sy - 2),
          (sx - 50, sy + 12)], TEAL)
    poly([(sx + 22, sy + 2), (sx + 58, sy - 12), (sx + 66, sy + 16),
          (sx + 30, sy + 30)], TEAL)
    rrect(sx - 24, sy - 24, sx + 24, sy + 24, 10, INK)
    rrect(sx - 18, sy - 18, sx + 18, sy + 18, 8, CREAM)
    circle(sx, sy, 10, ORANGE)
    line(sx, sy - 24, sx + 14, sy - 46, 7, CREAM)
    circle(sx + 16, sy - 50, 8, RED)

    # ---- console desk across the bottom of the field
    poly([(292, 798), (732, 798), (800, 905), (224, 905)], INK)
    poly([(302, 806), (722, 806), (784, 900), (240, 900)], PANEL)
    line(302, 806, 722, 806, 10, TEAL)
    # three gauges with needles
    for gx, ang in ((408, -0.7), (512, 0.5), (616, -0.2)):
        circle(gx, 840, 34, INK)
        circle(gx, 840, 28, CREAM)
        for t in (-2.2, -1.1, 0, 1.1, 2.2):
            tx = gx + 21 * math.sin(t)
            ty = 840 - 21 * math.cos(t)
            circle(tx, ty, 3.5, INK)
        line(gx, 840, gx + 20 * math.sin(ang), 840 - 20 * math.cos(ang), 7,
             ORANGE)
        circle(gx, 840, 7, INK)
    # indicator lamps flanking the gauges
    for lx, col in ((338, RED), (686, TEAL)):
        circle(lx, 840, 13, INK)
        circle(lx, 840, 9, col)
    # steaming mug on the desk, left
    path([(352, 742), (388, 742), (388, 782), (352, 782)], 13, INK)
    rrect(288, 726, 356, 800, 12, INK)
    rrect(295, 733, 349, 793, 9, ORANGE)
    rect(295, 733, 349, 748, CREAM)
    star5(322, 770, 15, CREAM)
    for mx in (308, 336):
        pts = [(mx + 10 * math.sin(i / 2.4), 714 - i * 7) for i in range(6)]
        path(pts, 7, CREAM)

    CLIP = None
    # crisp inner rim over any scene spill
    path(arc_pts(512, 512, 368, 368, 0, 2 * math.pi, 140), 7, CREAM)


def downscale():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        o = y * 3072
        for x in range(1024):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] +
                          buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] +
                          buf[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    for y in range(1024):
        raw.append(1)  # Sub filter
        row = rgb[y * 3072:(y + 1) * 3072]
        enc = bytearray(3072)
        for i, v in enumerate(row):
            enc[i] = (v - row[i - 3]) & 0xFF if i >= 3 else v
        raw += enc

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downscale()
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    n = write_png(out, rgb)
    print(out, n)


if __name__ == "__main__":
    main()
