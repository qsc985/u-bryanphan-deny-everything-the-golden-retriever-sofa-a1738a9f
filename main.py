#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Pure-stdlib renderer (no Pillow, no fonts, no external files).
A golden retriever sits proudly in the middle of an exploded sofa
cushion, covered in stuffing, wearing its most innocent smug face.
Writes a 1024x1024 PNG to /output/entry.png (override with the
ENTRY_PNG env var or argv[1] for local testing).
"""

import math
import os
import random
import struct
import sys
import zlib

SIZE = 1024
SS = 2  # supersampling factor for smooth edges


def hexcol(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


# Palette: warm room, deep-teal sofa, golden dog, white stuffing.
INK = hexcol("4a3220")         # warm dark-brown outline
WALL_TOP = hexcol("f7e8c8")
WALL_BOT = hexcol("eed3a4")
FLOOR = hexcol("b97e4e")
FLOOR_D = hexcol("965f34")
RUG = hexcol("c95f4a")
RUG_D = hexcol("a94a38")
SOFA = hexcol("2e7d84")
SOFA_L = hexcol("3d99a1")
SOFA_D = hexcol("1f5c63")
SOFA_XD = hexcol("17474d")
GOLD = hexcol("e8a83e")        # retriever coat
GOLD_L = hexcol("f6c25e")
GOLD_D = hexcol("c47f24")
EAR = hexcol("b06f1e")
CREAM = hexcol("fdeed0")       # chest / muzzle
WHITE = hexcol("ffffff")
FLUFF = hexcol("fffaf0")
FLUFF_SH = hexcol("e3d9c8")
PINK = hexcol("f2a18e")
CORAL = hexcol("e85d4a")


class Canvas:
    def __init__(self, size=SIZE, ss=SS):
        self.ss = ss
        self.w = size * ss
        self.h = size * ss
        self.data = bytearray(self.w * self.h * 3)

    def _bbox(self, x0, y0, x1, y1):
        s = self.ss
        return (max(0, int(x0 * s)), max(0, int(y0 * s)),
                min(self.w - 1, int(x1 * s) + 1), min(self.h - 1, int(y1 * s) + 1))

    def vgradient(self, y0, y1, top, bottom):
        s = self.ss
        ya, yb = int(y0 * s), int(y1 * s)
        for y in range(max(0, ya), min(self.h, yb)):
            t = (y - ya) / max(1, (yb - ya))
            row = bytes(mix(top, bottom, t)) * self.w
            i = y * self.w * 3
            self.data[i:i + self.w * 3] = row

    def _span(self, y, xa, xb, color, alpha=1.0):
        xa = max(0, xa)
        xb = min(self.w - 1, xb)
        if xb < xa or y < 0 or y >= self.h:
            return
        if alpha >= 1.0:
            i = (y * self.w + xa) * 3
            self.data[i:i + (xb - xa + 1) * 3] = bytes(color) * (xb - xa + 1)
        elif alpha > 0.0:
            data = self.data
            a = int(alpha * 255)
            b = 255 - a
            cr, cg, cb = color[0] * a, color[1] * a, color[2] * a
            i = (y * self.w + xa) * 3
            for _ in range(xa, xb + 1):
                data[i] = (cr + data[i] * b) // 255
                data[i + 1] = (cg + data[i + 1] * b) // 255
                data[i + 2] = (cb + data[i + 2] * b) // 255
                i += 3

    def rect(self, x, y, w, h, color, alpha=1.0):
        x0, y0, x1, y1 = self._bbox(x, y, x + w, y + h)
        for yy in range(y0, y1 + 1):
            self._span(yy, x0, x1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0,
                ymin=None, ymax=None):
        s = self.ss
        if rot == 0.0:
            y0 = int((cy - ry) * s)
            y1 = int((cy + ry) * s) + 1
            for yy in range(max(0, y0), min(self.h - 1, y1) + 1):
                py = yy / s
                if ymin is not None and py < ymin:
                    continue
                if ymax is not None and py > ymax:
                    continue
                t = (py - cy) / ry
                if abs(t) > 1.0:
                    continue
                dx = rx * math.sqrt(1.0 - t * t)
                self._span(yy, int((cx - dx) * s), int((cx + dx) * s),
                           color, alpha)
            return
        r = max(rx, ry)
        ca, sa = math.cos(rot), math.sin(rot)
        irx2 = 1.0 / (rx * rx)
        iry2 = 1.0 / (ry * ry)
        qa = ca * ca * irx2 + sa * sa * iry2
        for yy in range(max(0, int((cy - r) * s)),
                        min(self.h - 1, int((cy + r) * s) + 1) + 1):
            py = yy / s
            if ymin is not None and py < ymin:
                continue
            if ymax is not None and py > ymax:
                continue
            dy = py - cy
            qb = 2.0 * dy * ca * sa * (irx2 - iry2)
            qc = dy * dy * (sa * sa * irx2 + ca * ca * iry2) - 1.0
            disc = qb * qb - 4.0 * qa * qc
            if disc < 0:
                continue
            root = math.sqrt(disc)
            dxa = (-qb - root) / (2.0 * qa)
            dxb = (-qb + root) / (2.0 * qa)
            self._span(yy, int((cx + dxa) * s), int((cx + dxb) * s),
                       color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def rounded_rect(self, x, y, w, h, rad, color, alpha=1.0):
        s = self.ss
        x0, y0, x1, y1 = self._bbox(x, y, x + w, y + h)
        cx, cy = x + w / 2.0, y + h / 2.0
        hx, hy = w / 2.0 - rad, h / 2.0 - rad
        for yy in range(y0, y1 + 1):
            qy = abs(yy / s - cy) - hy
            if qy <= 0:
                self._span(yy, x0, x1, color, alpha)
            elif qy <= rad:
                inset = rad - math.sqrt(rad * rad - qy * qy)
                self._span(yy, int((x + inset) * s),
                           int((x + w - inset) * s), color, alpha)

    def poly(self, pts, color, alpha=1.0):
        s = self.ss
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys) * s), int(max(ys) * s)
        n = len(pts)
        for yy in range(max(0, y0), min(self.h - 1, y1) + 1):
            py = yy / s
            nodes = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if (yy1 <= py < yy2) or (yy2 <= py < yy1):
                    nodes.append(x1 + (py - yy1) / (yy2 - yy1) * (x2 - x1))
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[k] * s), int(nodes[k + 1] * s),
                           color, alpha)

    def line(self, p1, p2, width, color, alpha=1.0):
        if alpha >= 1.0:
            r = width / 2.0
            dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
            steps = max(1, int(dist / max(2.0, r * 0.55)))
            for i in range(steps + 1):
                t = i / steps
                self.circle(p1[0] + (p2[0] - p1[0]) * t,
                            p1[1] + (p2[1] - p1[1]) * t, r, color)
            return
        s = self.ss
        r = width / 2.0
        x0, y0, x1, y1 = self._bbox(min(p1[0], p2[0]) - r, min(p1[1], p2[1]) - r,
                                    max(p1[0], p2[0]) + r, max(p1[1], p2[1]) + r)
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        length2 = dx * dx + dy * dy or 1.0
        data = self.data
        a = int(alpha * 255)
        b = 255 - a
        cr, cg, cb = color[0] * a, color[1] * a, color[2] * a
        for yy in range(y0, y1 + 1):
            py = yy / s
            row = yy * self.w
            for xx in range(x0, x1 + 1):
                px = xx / s
                t = max(0.0, min(1.0, ((px - p1[0]) * dx + (py - p1[1]) * dy) / length2))
                ex = p1[0] + t * dx - px
                ey = p1[1] + t * dy - py
                if ex * ex + ey * ey <= r * r:
                    i = (row + xx) * 3
                    data[i] = (cr + data[i] * b) // 255
                    data[i + 1] = (cg + data[i + 1] * b) // 255
                    data[i + 2] = (cb + data[i + 2] * b) // 255

    def bezier(self, p0, p1, p2, p3, width, color, alpha=1.0):
        steps = 80
        prev = p0
        for i in range(1, steps + 1):
            t = i / steps
            mt = 1.0 - t
            x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
                 + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
            y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
                 + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
            self.line(prev, (x, y), width, color, alpha)
            prev = (x, y)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
        steps = 60
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev, p, width, color, alpha)
            prev = p

    def downsample(self):
        s = self.ss
        w = self.w // s
        h = self.h // s
        out = bytearray(w * h * 3)
        src = self.data
        sw = self.w
        for y in range(h):
            for x in range(w):
                r = g = b = 0
                for dy in range(s):
                    base = ((y * s + dy) * sw + x * s) * 3
                    for dx in range(s):
                        i = base + dx * 3
                        r += src[i]
                        g += src[i + 1]
                        b += src[i + 2]
                o = (y * w + x) * 3
                n = s * s
                out[o] = r // n
                out[o + 1] = g // n
                out[o + 2] = b // n
        return w, h, bytes(out)


def write_png(path, w, h, rgb):
    def chunk(tag, payload):
        c = struct.pack(">I", len(payload)) + tag + payload
        return c + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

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


# ---------------------------------------------------------------- helpers

def outlined_ellipse(cv, cx, cy, rx, ry, color, outline=7, rot=0.0):
    cv.ellipse(cx, cy, rx + outline, ry + outline, INK, rot=rot)
    cv.ellipse(cx, cy, rx, ry, color, rot=rot)


def outlined_rrect(cv, x, y, w, h, rad, color, outline=7):
    cv.rounded_rect(x - outline, y - outline, w + 2 * outline,
                    h + 2 * outline, rad + outline, INK)
    cv.rounded_rect(x, y, w, h, rad, color)


def puff(cv, cx, cy, r, outline=True):
    """One cloud of cushion stuffing: overlapping white lobes."""
    lobes = [(0.0, 0.0, 0.62), (-0.55, 0.18, 0.45), (0.55, 0.18, 0.45),
             (-0.3, -0.32, 0.42), (0.32, -0.3, 0.44), (0.0, 0.34, 0.46)]
    if outline:
        for dx, dy, k in lobes:
            cv.circle(cx + dx * r, cy + dy * r, k * r + 5, INK)
    for dx, dy, k in lobes:
        cv.circle(cx + dx * r, cy + dy * r, k * r, FLUFF)
    # soft underside shade + a couple of wispy inner curves
    cv.ellipse(cx, cy + r * 0.38, r * 0.62, r * 0.3, FLUFF_SH, alpha=0.75)
    cv.arc(cx - r * 0.25, cy - r * 0.05, r * 0.3, r * 0.22,
           math.pi * 0.15, math.pi * 0.95, max(3.0, r * 0.07),
           FLUFF_SH, alpha=0.9)
    cv.arc(cx + r * 0.3, cy + r * 0.12, r * 0.26, r * 0.18,
           math.pi * 0.1, math.pi * 0.9, max(3.0, r * 0.07),
           FLUFF_SH, alpha=0.9)


def drift(cv, cx, cy, w, h, seed):
    """A flattened drift of stuffing pooled on a surface."""
    rng = random.Random(seed)
    lobes = []
    for i in range(9):
        t = i / 8.0
        lx = cx + (t - 0.5) * w
        ly = cy + math.sin(t * math.pi) * -h * 0.35 + rng.uniform(-4, 4)
        lr = h * (0.45 + 0.4 * math.sin(t * math.pi)) * rng.uniform(0.85, 1.1)
        lobes.append((lx, ly, lr))
    for lx, ly, lr in lobes:
        cv.circle(lx, ly, lr + 5, INK)
    for lx, ly, lr in lobes:
        cv.circle(lx, ly, lr, FLUFF)
    cv.ellipse(cx, cy + h * 0.28, w * 0.46, h * 0.32, FLUFF_SH, alpha=0.55)


# ------------------------------------------------------------------- scene

def draw_scene(cv):
    rng = random.Random(20261218)

    # ---------- room: wall, floor, rug ----------
    cv.vgradient(0, 1024, WALL_TOP, WALL_BOT)
    cv.rect(0, 800, 1024, 224, FLOOR)
    cv.rect(0, 800, 1024, 9, FLOOR_D)
    for x in range(30, 1024, 170):
        cv.line((x, 812), (x - 70, 1024), 5, FLOOR_D, alpha=0.5)
    cv.line((0, 908), (1024, 908), 5, FLOOR_D, alpha=0.4)
    # rug under the sofa
    cv.ellipse(512, 940, 452, 96, INK)
    cv.ellipse(512, 936, 444, 90, RUG)
    cv.ellipse(512, 936, 392, 72, RUG_D, alpha=0.65)
    cv.ellipse(512, 936, 330, 54, RUG, alpha=0.8)

    # crooked picture frame (knocked askew by the explosion)
    cv.poly([(96, 78), (300, 52), (318, 216), (114, 242)], INK)
    cv.poly([(110, 92), (288, 69), (303, 202), (125, 225)], hexcol("bfe0e8"))
    cv.circle(196, 128, 30, hexcol("f2b544"))
    cv.poly([(122, 220), (196, 152), (248, 196), (282, 164), (298, 202)],
            hexcol("7db87a"))
    # (the torn cushion cover flung to the top-right lives further down)

    # ---------- sofa ----------
    cv.ellipse(512, 880, 420, 42, hexcol("7c4c28"), alpha=0.45)  # shadow
    # backrest
    outlined_rrect(cv, 118, 272, 788, 420, 92, SOFA, outline=8)
    # back cushions (left one intact-ish, right one sagging)
    outlined_rrect(cv, 168, 322, 318, 300, 56, SOFA_L, outline=6)
    outlined_rrect(cv, 540, 336, 318, 286, 56, SOFA_L, outline=6)
    for bx in (248, 328, 408, 620, 700, 780):       # tufting buttons
        for by in (410, 510):
            cv.circle(bx, by, 9, SOFA_D)
            cv.circle(bx - 2, by - 2, 3, SOFA_L)
    # seat base
    outlined_rrect(cv, 118, 648, 788, 196, 46, SOFA_D, outline=8)
    cv.rounded_rect(118, 648, 788, 34, 16, SOFA, alpha=0.7)
    # surviving seat cushions, left and right of the crime scene
    outlined_rrect(cv, 168, 612, 252, 96, 38, SOFA_L, outline=6)
    outlined_rrect(cv, 604, 612, 252, 96, 38, SOFA_L, outline=6)
    # arms
    for ax in (64, 820):
        outlined_rrect(cv, ax, 508, 140, 336, 62, SOFA, outline=8)
        cv.ellipse(ax + 70, 556, 56, 40, SOFA_L, alpha=0.8)
        cv.line((ax + 26, 616), (ax + 26, 790), 6, SOFA_D, alpha=0.7)
    # little wooden feet
    for fx in (176, 812):
        cv.poly([(fx, 840), (fx + 44, 840), (fx + 36, 884), (fx + 8, 884)], INK)
        cv.poly([(fx + 6, 844), (fx + 38, 844), (fx + 32, 878), (fx + 12, 878)],
                hexcol("8a5a33"))

    # ---------- the exploded cushion: torn fabric flaps ----------
    # dark hollow where the cushion used to be
    cv.ellipse(512, 742, 250, 108, SOFA_XD)
    # jagged fabric flaps peeling outward from under the dog
    flap_l = [(512, 700), (300, 640), (352, 706), (262, 700), (336, 766),
              (252, 786), (380, 822), (512, 796)]
    flap_r = [(512, 700), (724, 640), (672, 706), (762, 700), (688, 766),
              (772, 786), (644, 822), (512, 796)]
    for flap in (flap_l, flap_r):
        cv.poly([(x, y + 7) for x, y in flap], INK)
        cv.poly(flap, SOFA_L)
    # paler inner lining + dashed stitching along the torn seam
    cv.poly([(512, 706), (356, 668), (512, 776)], hexcol("9fd3d8"))
    cv.poly([(512, 706), (668, 668), (512, 776)], hexcol("9fd3d8"))
    for side in (-1, 1):
        for i in range(7):
            t = i / 6.0
            x = 512 + side * (40 + t * 190)
            y = 716 + math.sin(t * math.pi) * 34
            cv.line((x, y), (x + side * 16, y + 5), 5, CREAM, alpha=0.9)

    # stuffing bursting out around the seat (behind the dog, peeking out
    # past the haunches on both sides)
    puff(cv, 272, 668, 76)
    puff(cv, 752, 668, 76)
    puff(cv, 228, 748, 58)
    puff(cv, 796, 748, 58)
    puff(cv, 400, 628, 50)
    puff(cv, 624, 628, 50)

    # ---------- tail, wagging innocently off the right side ----------
    cv.bezier((668, 742), (800, 730), (856, 646), (838, 556), 66, INK)
    cv.bezier((668, 742), (800, 730), (856, 646), (838, 556), 50, GOLD)
    cv.bezier((700, 726), (806, 706), (842, 640), (832, 574), 20, GOLD_L,
              alpha=0.85)
    puff(cv, 838, 548, 40)   # stuffing stuck to the tail tip

    # ---------- dog body, sitting proudly ----------
    # haunches splayed either side
    outlined_ellipse(cv, 356, 748, 104, 118, GOLD, outline=8, rot=0.35)
    outlined_ellipse(cv, 668, 748, 104, 118, GOLD, outline=8, rot=-0.35)
    cv.ellipse(330, 706, 52, 72, GOLD_L, alpha=0.6, rot=0.35)
    cv.ellipse(694, 706, 52, 72, GOLD_D, alpha=0.45, rot=-0.35)
    # torso: big proud chest
    outlined_ellipse(cv, 512, 640, 186, 216, GOLD, outline=8)
    cv.ellipse(440, 566, 104, 150, GOLD_L, alpha=0.55)
    cv.ellipse(610, 690, 84, 140, GOLD_D, alpha=0.4)
    # cream chest: a soft oval bib feathering into the belly
    cv.ellipse(512, 648, 82, 138, CREAM)
    cv.ellipse(512, 566, 62, 74, CREAM)
    for (fx, fy) in [(448, 700), (470, 748), (512, 772), (554, 748),
                     (576, 700)]:
        cv.circle(fx, fy, 26, CREAM)
    # red collar + tag (visible above the bib)
    cv.arc(512, 486, 118, 62, math.pi * 0.12, math.pi * 0.88, 30, INK)
    cv.arc(512, 486, 118, 62, math.pi * 0.12, math.pi * 0.88, 20, CORAL)
    cv.circle(512, 552, 19, INK)
    cv.circle(512, 552, 14, hexcol("f2b544"))
    cv.circle(507, 547, 4, WHITE, alpha=0.8)

    # planted front leg (viewer left), paw deep in the fluff
    cv.line((446, 668), (438, 812), 84, INK)
    cv.line((446, 668), (438, 812), 68, GOLD)
    cv.line((428, 690), (424, 792), 22, GOLD_L, alpha=0.8)
    outlined_ellipse(cv, 436, 830, 58, 34, GOLD_L, outline=7)
    for tx in (408, 436, 464):
        cv.line((tx, 812), (tx, 838), 6, GOLD_D)

    # raised front paw (viewer right): "wasn't me" denial wave, held out
    # clear of the ear so the paw pad reads against the teal sofa
    cv.line((584, 648), (706, 602), 84, INK)
    cv.line((584, 648), (706, 602), 68, GOLD)
    cv.line((600, 628), (700, 590), 22, GOLD_L, alpha=0.8)
    # paw pad facing the viewer
    outlined_ellipse(cv, 744, 588, 58, 66, GOLD_L, outline=7, rot=-0.25)
    cv.ellipse(744, 608, 31, 35, PINK, rot=-0.25)
    for (px, py) in [(704, 546), (740, 532), (776, 544)]:
        cv.ellipse(px, py, 14, 19, PINK, rot=-0.25)
    # little denial motion arcs by the raised paw
    cv.arc(744, 588, 100, 108, math.pi * -0.42, math.pi * 0.18, 9, INK,
           alpha=0.55)
    cv.arc(744, 588, 134, 144, math.pi * -0.36, math.pi * 0.12, 9, INK,
           alpha=0.35)

    # hind paws poking out of the drifts
    for side in (-1, 1):
        hx = 512 + side * 196
        outlined_ellipse(cv, hx, 850, 66, 36, GOLD_L, outline=7,
                          rot=side * 0.18)
        for k in (-1, 0, 1):
            cv.line((hx + k * 30, 830), (hx + k * 32, 856), 6, GOLD_D)

    # ---------- head ----------
    # long floppy ears first (behind the skull)
    outlined_ellipse(cv, 336, 392, 72, 150, EAR, outline=8, rot=0.28)
    outlined_ellipse(cv, 688, 392, 72, 150, EAR, outline=8, rot=-0.28)
    cv.ellipse(322, 430, 36, 104, GOLD_D, alpha=0.65, rot=0.28)
    cv.ellipse(702, 430, 36, 104, GOLD_D, alpha=0.65, rot=-0.28)
    for side in (-1, 1):  # wavy ear fur
        for k in range(3):
            ex = 512 + side * (176 - k * 8)
            cv.arc(ex, 452 + k * 34, 34, 26, math.pi * 0.1, math.pi * 0.95,
                   7, hexcol("8a5514"), alpha=0.8)
    # skull
    outlined_ellipse(cv, 512, 368, 196, 172, GOLD, outline=8)
    cv.ellipse(432, 292, 112, 78, GOLD_L, alpha=0.65)
    cv.ellipse(624, 452, 88, 72, GOLD_D, alpha=0.35)
    # cheek fur: two soft scallops low on each cheek
    for side in (-1, 1):
        cv.arc(512 + side * 168, 478, 34, 30, math.pi * 0.05, math.pi * 0.95,
               7, GOLD_D, alpha=0.55)
        cv.arc(512 + side * 156, 512, 30, 26, math.pi * 0.05, math.pi * 0.95,
               7, GOLD_D, alpha=0.45)
    # muzzle
    outlined_ellipse(cv, 512, 456, 112, 82, CREAM, outline=6)
    cv.ellipse(468, 428, 52, 34, WHITE, alpha=0.55)
    # nose, with a blob of stuffing stuck to it
    outlined_ellipse(cv, 512, 420, 46, 34, hexcol("3a2a1c"), outline=5)
    cv.ellipse(494, 408, 16, 9, WHITE, alpha=0.75, rot=-0.4)
    puff(cv, 562, 404, 30)
    # smug asymmetric smirk, one corner curled up
    cv.bezier((512, 454), (512, 478), (496, 492), (466, 492), 9, INK)
    cv.bezier((512, 454), (514, 480), (540, 496), (578, 484), 9, INK)
    cv.arc(578, 476, 18, 14, math.pi * -0.1, math.pi * 0.75, 9, INK)
    # tongue tip peeking out, utterly unbothered
    cv.ellipse(540, 502, 24, 30, PINK, ymin=494)
    cv.line((540, 500), (540, 524), 5, hexcol("d97f6d"))
    # cheeks
    cv.ellipse(384, 446, 38, 24, PINK, alpha=0.55)
    cv.ellipse(640, 446, 38, 24, PINK, alpha=0.55)

    # eyes: half-lidded side-eye, glancing away from the evidence
    for side in (-1, 1):
        ex = 512 + side * 84
        cv.ellipse(ex, 362, 40, 44, INK)
        cv.ellipse(ex, 362, 34, 38, WHITE)
        # iris + pupil shoved hard to the viewer's left (side-eye)
        cv.ellipse(ex - 16, 368, 19, 23, hexcol("6b4423"))
        cv.ellipse(ex - 18, 368, 11, 15, hexcol("241610"))
        cv.circle(ex - 23, 358, 6, WHITE)
        # heavy smug eyelid across the top third
        cv.ellipse(ex, 330, 38, 30, GOLD, ymax=352)
        cv.arc(ex, 362, 38, 40, math.pi * 1.18, math.pi * 1.82, 10, INK)
        # raised innocent brow, high and arched
        cv.arc(ex + 4, 300, 44, 30, math.pi * 1.12, math.pi * 1.88, 12,
               hexcol("8a5514"))

    # a halo of stuffing worn like a wig / crown on top of the head
    puff(cv, 512, 196, 66)
    puff(cv, 424, 226, 48)
    puff(cv, 600, 226, 48)
    puff(cv, 352, 300, 36)   # stuck to the left ear
    puff(cv, 676, 316, 32)   # stuck to the right ear

    # ---------- stuffing everywhere else ----------
    # drifts pooling at the base (kept low so the torn cushion, the seat
    # front and the dog's paws stay visible above them)
    drift(cv, 318, 872, 340, 68, seed=11)
    drift(cv, 706, 872, 340, 68, seed=23)
    drift(cv, 512, 918, 460, 62, seed=37)
    # torn cushion flaps peeling out beside the haunches: curved fabric
    # petals (rotated ellipses) with a paler lining and a stitched seam
    for side in (-1, 1):
        fx = 512 + side * 248
        outlined_ellipse(cv, fx, 712, 58, 104, SOFA, outline=6,
                         rot=side * 0.55)
        cv.ellipse(fx - side * 16, 706, 30, 72, hexcol("9fd3d8"),
                   alpha=0.9, rot=side * 0.55)
        for i in range(5):
            t = i / 4.0
            x = fx + side * (34 - t * 58)
            y = 646 + t * 128
            cv.line((x, y), (x - side * 6, y + 14), 5, CREAM, alpha=0.95)
        # stuffing bursting through the torn inner edge, breaking the oval
        puff(cv, fx - side * 38, 664, 42)
        puff(cv, fx - side * 52, 740, 38)
        puff(cv, fx + side * 44, 640, 40)   # stuffing escaping past the flap
    # paws planted proudly on top of the stuffing (toe lines kept short,
    # at the front edge, so they read as paws and not loaves)
    outlined_ellipse(cv, 440, 842, 50, 30, GOLD_L, outline=7)
    for tx in (418, 440, 462):
        cv.line((tx, 856), (tx, 868), 6, GOLD_D)
    for side in (-1, 1):
        hx = 512 + side * 196
        outlined_ellipse(cv, hx, 852, 56, 32, GOLD_L, outline=7,
                          rot=side * 0.15)
        for k in (-1, 0, 1):
            cv.line((hx + k * 28, 866), (hx + k * 30, 878), 6, GOLD_D)
    puff(cv, 512, 848, 40)   # one last puff between the front paws
    # puffs on the sofa arms and back corners
    puff(cv, 134, 508, 52)
    puff(cv, 890, 508, 52)
    puff(cv, 196, 300, 44)
    puff(cv, 828, 300, 44)
    puff(cv, 512, 700, 46)   # one right in the dog's lap
    # the cushion itself, flung to the top-right and ripped open:
    # a plump teal square with a button, stitched seam, stuffing spilling
    cv.poly([(752, 104), (888, 78), (914, 214), (778, 240)], INK)
    cv.poly([(760, 112), (880, 87), (904, 206), (784, 230)], SOFA_L)
    cv.ellipse(832, 158, 62, 52, SOFA, alpha=0.55, rot=-0.18)
    cv.circle(832, 158, 13, SOFA_D)
    cv.circle(828, 154, 4, SOFA_L)
    for i in range(5):  # stitching along the top seam
        t = i / 4.0
        x = 782 + t * 88
        y = 118 - t * 16
        cv.line((x, y), (x + 13, y - 2), 5, CREAM, alpha=0.95)
    # ripped-open bottom corner: dark gash with stuffing bursting out
    cv.poly([(778, 240), (842, 228), (806, 196)], INK)
    puff(cv, 798, 246, 36)
    puff(cv, 856, 238, 28)
    puff(cv, 724, 196, 38)
    puff(cv, 668, 252, 30)
    # floating puffs still settling through the air
    for (px, py, pr) in [(150, 330, 34), (238, 196, 28), (356, 120, 24),
                         (668, 108, 26), (920, 330, 36), (96, 560, 30),
                         (928, 580, 32), (262, 512, 26), (788, 420, 24)]:
        puff(cv, px, py, pr)
    # wispy strands drifting down
    for _ in range(26):
        x = rng.uniform(70, 954)
        y = rng.uniform(80, 780)
        if 330 < x < 694 and 210 < y < 560:
            continue  # keep the face clear
        cv.circle(x, y, rng.uniform(4.0, 9.0), FLUFF, alpha=rng.uniform(0.7, 1.0))
    # stray bits on the floor and rug
    for (px, py, pr) in [(150, 928, 36), (874, 928, 38), (256, 972, 30),
                         (768, 972, 30), (512, 980, 28)]:
        puff(cv, px, py, pr)


def main():
    out = os.environ.get("ENTRY_PNG") or (sys.argv[1] if len(sys.argv) > 1
                                          else "/output/entry.png")
    cv = Canvas()
    draw_scene(cv)
    w, h, rgb = cv.downsample()
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    size = write_png(out, w, h, rgb)
    print(f"wrote {out}: {w}x{h}, {size} bytes")


if __name__ == "__main__":
    main()
