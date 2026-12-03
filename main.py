#!/usr/bin/env python3
"""THE WORLD IN ONE DAY - front page for Thursday 3 December 2026.

Pure standard library: procedural drawing into an RGB buffer, embedded 5x7
bitmap font, hand-rolled PNG encoder. Deterministic (no clock, no random).
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
PAPER = (247, 243, 232)
INK = (17, 17, 17)
RED = (184, 31, 64)
BUF = bytearray(PAPER * (W * H))
CLIP = [0, 0, W, H]
BOXES = []  # (label, x0, y0, x1, y1) of every text block, for self-check

# ---------------------------------------------------------------- font ----
GLYPHS = {
    'A': '01110/10001/10001/11111/10001/10001/10001',
    'B': '11110/10001/10001/11110/10001/10001/11110',
    'C': '01110/10001/10000/10000/10000/10001/01110',
    'D': '11110/10001/10001/10001/10001/10001/11110',
    'E': '11111/10000/10000/11110/10000/10000/11111',
    'F': '11111/10000/10000/11110/10000/10000/10000',
    'G': '01110/10001/10000/10111/10001/10001/01111',
    'H': '10001/10001/10001/11111/10001/10001/10001',
    'I': '01110/00100/00100/00100/00100/00100/01110',
    'J': '00111/00010/00010/00010/00010/10010/01100',
    'K': '10001/10010/10100/11000/10100/10010/10001',
    'L': '10000/10000/10000/10000/10000/10000/11111',
    'M': '10001/11011/10101/10101/10001/10001/10001',
    'N': '10001/11001/10101/10011/10001/10001/10001',
    'O': '01110/10001/10001/10001/10001/10001/01110',
    'P': '11110/10001/10001/11110/10000/10000/10000',
    'Q': '01110/10001/10001/10001/10101/10010/01101',
    'R': '11110/10001/10001/11110/10100/10010/10001',
    'S': '01111/10000/10000/01110/00001/00001/11110',
    'T': '11111/00100/00100/00100/00100/00100/00100',
    'U': '10001/10001/10001/10001/10001/10001/01110',
    'V': '10001/10001/10001/10001/10001/01010/00100',
    'W': '10001/10001/10001/10101/10101/11011/10001',
    'X': '10001/10001/01010/00100/01010/10001/10001',
    'Y': '10001/10001/01010/00100/00100/00100/00100',
    'Z': '11111/00001/00010/00100/01000/10000/11111',
    '0': '01110/10001/10011/10101/11001/10001/01110',
    '1': '00100/01100/00100/00100/00100/00100/01110',
    '2': '01110/10001/00001/00010/00100/01000/11111',
    '3': '11110/00001/00001/01110/00001/00001/11110',
    '4': '00010/00110/01010/10010/11111/00010/00010',
    '5': '11111/10000/11110/00001/00001/10001/01110',
    '6': '00110/01000/10000/11110/10001/10001/01110',
    '7': '11111/00001/00010/00100/01000/01000/01000',
    '8': '01110/10001/10001/01110/10001/10001/01110',
    '9': '01110/10001/10001/01111/00001/00010/01100',
    '.': '00000/00000/00000/00000/00000/01100/01100',
    ',': '00000/00000/00000/00000/01100/00100/01000',
    ':': '00000/01100/01100/00000/01100/01100/00000',
    ';': '00000/01100/01100/00000/01100/00100/01000',
    "'": '00100/00100/01000/00000/00000/00000/00000',
    '"': '01010/01010/00000/00000/00000/00000/00000',
    '-': '00000/00000/00000/11111/00000/00000/00000',
    '(': '00010/00100/01000/01000/01000/00100/00010',
    ')': '01000/00100/00010/00010/00010/00100/01000',
    '/': '00001/00001/00010/00100/01000/10000/10000',
    '%': '11001/11001/00010/00100/01000/10011/10011',
    '+': '00000/00100/00100/11111/00100/00100/00000',
    '!': '00100/00100/00100/00100/00100/00000/00100',
    '?': '01110/10001/00001/00010/00100/00000/00100',
    '·': '00000/00000/00000/01100/01100/00000/00000',
    ' ': '00000/00000/00000/00000/00000/00000/00000',
}
FONT = {k: v.split('/') for k, v in GLYPHS.items()}


# ----------------------------------------------------------- primitives ----
def set_clip(x0, y0, x1, y1):
    CLIP[:] = [max(0, x0), max(0, y0), min(W, x1), min(H, y1)]


def reset_clip():
    CLIP[:] = [0, 0, W, H]


def rect(x0, y0, x1, y1, c, a=1.0):
    x0 = max(int(x0), CLIP[0]); y0 = max(int(y0), CLIP[1])
    x1 = min(int(x1), CLIP[2]); y1 = min(int(y1), CLIP[3])
    if x1 <= x0:
        return
    for y in range(y0, y1):
        span(y, x0, x1, c, a)


def span(y, xa, xb, c, a=1.0):
    if y < CLIP[1] or y >= CLIP[3]:
        return
    xa = max(int(round(xa)), CLIP[0]); xb = min(int(round(xb)), CLIP[2])
    if xb <= xa:
        return
    o = (y * W + xa) * 3
    n = xb - xa
    if a >= 1.0:
        BUF[o:o + 3 * n] = bytes(c) * n
    else:
        seg = BUF[o:o + 3 * n]
        r, g, b = c
        ia = 1.0 - a
        for i in range(0, 3 * n, 3):
            seg[i] = int(seg[i] * ia + r * a)
            seg[i + 1] = int(seg[i + 1] * ia + g * a)
            seg[i + 2] = int(seg[i + 2] * ia + b * a)
        BUF[o:o + 3 * n] = seg


def poly(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    y0 = max(int(math.floor(min(ys))), CLIP[1])
    y1 = min(int(math.ceil(max(ys))), CLIP[3])
    n = len(pts)
    for y in range(y0, y1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            span(y, math.ceil(xs[j] - 0.5), math.ceil(xs[j + 1] - 0.5), c, a)


def ellipse(cx, cy, rx, ry, c, a=1.0, inner=None):
    for y in range(max(int(cy - ry), CLIP[1]), min(int(cy + ry) + 1, CLIP[3])):
        dy = (y + 0.5 - cy) / ry
        if abs(dy) >= 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        if inner is None:
            span(y, cx - dx, cx + dx, c, a)
        else:
            irx, iry = inner
            idy = (y + 0.5 - cy) / iry
            if abs(idy) >= 1:
                span(y, cx - dx, cx + dx, c, a)
            else:
                idx = irx * math.sqrt(1 - idy * idy)
                span(y, cx - dx, cx - idx, c, a)
                span(y, cx + idx, cx + dx, c, a)


def ring(cx, cy, rx, ry, t, c, a=1.0):
    ellipse(cx, cy, rx, ry, c, a, inner=(rx - t, ry - t))


def line(x0, y0, x1, y1, w, c, a=1.0):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c, a)


def vgrad(x0, y0, x1, y1, c0, c1):
    h = max(1, y1 - y0)
    for y in range(y0, y1):
        t = (y - y0) / h
        col = tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
        rect(x0, y, x1, y + 1, col)


def star(cx, cy, R, r, c, rot=-math.pi / 2):
    pts = []
    for i in range(10):
        rr = R if i % 2 == 0 else r
        ang = rot + i * math.pi / 5
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    poly(pts, c)


def frame(x0, y0, x1, y1, t, c):
    rect(x0, y0, x1, y0 + t, c); rect(x0, y1 - t, x1, y1, c)
    rect(x0, y0, x0 + t, y1, c); rect(x1 - t, y0, x1, y1, c)


# ----------------------------------------------------------------- text ----
def text_w(s, sc):
    return len(s) * 6 * sc - sc


def text(x, y, s, sc, c=INK, bold=False, label=None):
    ext = max(1, sc // 4) if bold else 0
    for i, ch in enumerate(s):
        g = FONT.get(ch)
        if g is None:
            raise ValueError('missing glyph %r' % ch)
        gx = x + i * 6 * sc
        for r, row in enumerate(g):
            for col, bit in enumerate(row):
                if bit == '1':
                    px, py = gx + col * sc, y + r * sc
                    rect(px, py, px + sc + ext, py + sc + (ext if sc >= 6 else 0), c)
    x1 = x + text_w(s, sc) + ext
    BOXES.append((label or s[:24], x, y, x1, y + 7 * sc))
    return x1


def wrap(s, sc, width):
    lines, cur = [], ''
    for w in s.split():
        t = (cur + ' ' + w) if cur else w
        if text_w(t, sc) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def para(x, y, s, sc, width, gap, c=INK, maxlines=9):
    lines = wrap(s, sc, width)
    assert len(lines) <= maxlines, (s, lines)
    for i, ln in enumerate(lines):
        text(x, y + i * (7 * sc + gap), ln, sc, c)
    return y + len(lines) * (7 * sc + gap) - gap


def center(y, s, sc, c=INK, bold=False, x0=0, x1=W):
    x = x0 + (x1 - x0 - text_w(s, sc)) // 2
    text(x, y, s, sc, c, bold)


# ------------------------------------------------------------ lead scene ----
def drone(cx, cy, s, ang=0.0):
    ca, sa = math.cos(ang), math.sin(ang)

    def T(px, py):
        return (cx + (px * ca - py * sa) * s, cy + (px * sa + py * ca) * s)
    dark = (30, 30, 36)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax, ay = T(sx * 9, sy * 4)
            bx, by = T(0, 0)
            line(bx, by, ax, ay, max(1, 1.4 * s), dark)
            ellipse(ax, ay - 1.5 * s, 4.5 * s, 1.1 * s, (70, 70, 80))
    poly([T(-5, -2.5), T(5, -2.5), T(7, 0), T(5, 2.5), T(-5, 2.5)], dark)
    ellipse(*T(6, 0), 1.2 * s, 1.2 * s, RED)


def scene_kyiv(x0, y0, x1, y1):
    set_clip(x0, y0, x1, y1)
    vgrad(x0, y0, x1, y1, (176, 170, 164), (236, 196, 150))
    # smoke plumes
    smoke = [(430, 440, 40), (445, 405, 46), (470, 372, 50), (505, 350, 56),
             (545, 336, 60), (590, 330, 52), (410, 460, 34)]
    for sx, sy, sr in smoke:
        ellipse(sx, sy, sr, sr * 0.85, (70, 66, 70), 0.55)
    # skyline
    base = y1
    sky = (38, 38, 48)
    x = x0
    hs = [38, 56, 44, 70, 50, 62, 40, 76, 48, 58]
    i = 0
    while x < x1:
        bw = 26 + (i * 7) % 14
        bh = hs[i % len(hs)]
        rect(x, base - bh, x + bw, base, sky)
        for wy in range(base - bh + 8, base - 6, 12):
            for wx in range(x + 5, x + bw - 6, 10):
                if (wx * 3 + wy) % 5 < 2:
                    rect(wx, wy, wx + 3, wy + 5, (222, 190, 110))
        x += bw + 2
        i += 1
    # opera house (centre): hall, pediment, columns, dome
    ox0, ox1 = 190, 340
    rect(ox0, base - 52, ox1, base, (122, 114, 104))
    poly([(ox0 - 4, base - 52), (ox1 + 4, base - 52), ((ox0 + ox1) / 2, base - 78)], (140, 130, 118))
    for cxp in range(ox0 + 8, ox1 - 6, 14):
        rect(cxp, base - 48, cxp + 6, base - 4, (190, 182, 168))
    ellipse((ox0 + ox1) / 2, base - 80, 24, 20, (96, 110, 108))
    rect((ox0 + ox1) / 2 - 1, base - 112, (ox0 + ox1) / 2 + 2, base - 96, (50, 50, 50))
    rect(ox0 - 6, base - 6, ox1 + 6, base, (80, 76, 70))
    # German embassy (right) with tricolour, damaged
    ex0, ex1 = 470, 566
    rect(ex0, base - 70, ex1, base, (200, 190, 170))
    rect(ex0 - 4, base - 74, ex1 + 4, base - 66, (150, 140, 126))
    for wy in (base - 58, base - 34):
        for wx in (ex0 + 8, ex0 + 36, ex0 + 64):
            rect(wx, wy, wx + 16, wy + 16, (60, 70, 86))
    # broken windows
    for wx, wy in ((ex0 + 8, base - 58), (ex0 + 36, base - 34)):
        rect(wx, wy, wx + 16, wy + 16, (20, 20, 24))
        line(wx, wy, wx + 16, wy + 16, 2, (200, 200, 200))
        line(wx + 16, wy, wx + 5, wy + 12, 2, (200, 200, 200))
    rect(ex0 + 96 - 2, base - 112, ex0 + 96, base - 70, (40, 40, 40))
    rect(ex0 + 50, base - 112, ex0 + 94, base - 104, (20, 20, 20))
    rect(ex0 + 50, base - 104, ex0 + 94, base - 96, (200, 40, 40))
    rect(ex0 + 50, base - 96, ex0 + 94, base - 88, (240, 190, 40))
    # debris glow at embassy
    ellipse(ex0 - 6, base - 6, 26, 12, (255, 140, 40), 0.55)
    ellipse(ex0 - 6, base - 6, 14, 7, (255, 220, 120), 0.7)
    # drones
    line(60, y0 + 8, 100, y0 + 38, 2, (60, 60, 60), 0.5)
    drone(112, y0 + 46, 2.4, 0.5)
    line(300, y0 + 4, 400, y0 + 40, 2, (60, 60, 60), 0.5)
    drone(412, y0 + 46, 2.6, 0.35)
    reset_clip()


# ---------------------------------------------------------------- icons ----
ICON = 104


def icon_bg(x, y, c):
    rect(x, y, x + ICON, y + ICON, c)


def icon_border(x, y):
    frame(x, y, x + ICON, y + ICON, 2, INK)


def icon_leaders(x, y):
    set_clip(x, y, x + ICON, y + ICON)
    icon_bg(x, y, (226, 220, 200))
    # North Korea flag
    fx, fy, fw, fh = x + 6, y + 10, 46, 30
    rect(fx, fy, fx + fw, fy + fh, (36, 80, 160))
    rect(fx, fy + 5, fx + fw, fy + fh - 5, (250, 250, 250))
    rect(fx, fy + 7, fx + fw, fy + fh - 7, (200, 30, 50))
    ellipse(fx + 15, fy + 15, 7, 7, (250, 250, 250))
    star(fx + 15, fy + 15, 6, 2.4, (200, 30, 50))
    rect(x + 4, y + 8, x + 6, y + 50, INK)
    # China flag
    gx, gy = x + 56, y + 10
    rect(gx, gy, gx + fw, gy + fh, (214, 36, 40))
    star(gx + 10, gy + 9, 6.5, 2.6, (255, 222, 0))
    for sx, sy in ((19, 4), (23, 8), (23, 14), (19, 18)):
        star(gx + sx, gy + sy, 2, 0.9, (255, 222, 0))
    rect(x + 54, y + 8, x + 56, y + 50, INK)
    # armoured train
    rect(x, y + 88, x + ICON, y + 92, (90, 90, 90))
    green = (52, 84, 60)
    rect(x + 4, y + 66, x + 30, y + 84, green)
    rect(x + 30, y + 72, x + 36, y + 84, (40, 40, 40))
    for k in range(3):
        rect(x + 40 + k * 22, y + 70, x + 40 + k * 22 + 20, y + 84, green)
        rect(x + 44 + k * 22, y + 74, x + 44 + k * 22 + 4, y + 78, (20, 30, 20))
    rect(x + 8, y + 60, x + 16, y + 66, (40, 40, 40))
    for wx in (10, 24, 46, 62, 78, 94):
        ellipse(x + wx, y + 86, 4, 4, INK)
    reset_clip()
    icon_border(x, y)


def icon_tanker(x, y):
    set_clip(x, y, x + ICON, y + ICON)
    vgrad(x, y, x + ICON, y + 62, (214, 226, 232), (246, 214, 170))
    vgrad(x, y + 62, x + ICON, y + ICON, (40, 96, 140), (20, 56, 100))
    ellipse(x + 80, y + 20, 9, 9, (255, 236, 160))
    # hull
    poly([(x + 6, y + 56), (x + 98, y + 56), (x + 88, y + 76), (x + 14, y + 76)], (36, 36, 44))
    rect(x + 6, y + 56, x + 98, y + 61, RED)
    # tanks / pipes on deck
    rect(x + 20, y + 51, x + 62, y + 56, (110, 110, 110))
    for k in range(4):
        rect(x + 22 + k * 10, y + 47, x + 24 + k * 10, y + 51, (70, 70, 70))
    # superstructure at stern
    rect(x + 68, y + 36, x + 90, y + 56, (240, 240, 235))
    rect(x + 68, y + 36, x + 90, y + 39, (150, 150, 150))
    for k in range(3):
        rect(x + 71 + k * 6, y + 42, x + 74 + k * 6, y + 45, (60, 80, 100))
    rect(x + 74, y + 26, x + 82, y + 36, (60, 60, 66))
    rect(x + 74, y + 26, x + 82, y + 30, RED)
    # waves
    for row, (yy, amp, col) in enumerate([(70, 3, (70, 130, 176)), (82, 4, (96, 154, 196)), (94, 4, (60, 118, 164))]):
        pts = [(x, y + ICON)]
        for px in range(0, ICON + 1, 4):
            pts.append((x + px, y + yy + amp * math.sin((px + row * 13) / 7.0)))
        pts.append((x + ICON, y + ICON))
        poly(pts, col, 0.75)
    reset_clip()
    icon_border(x, y)


def icon_satellite(x, y):
    set_clip(x, y, x + ICON, y + ICON)
    icon_bg(x, y, (14, 20, 44))
    for sx, sy in ((10, 12), (30, 30), (60, 10), (88, 22), (92, 50), (20, 56), (75, 40), (48, 22), (8, 40)):
        rect(x + sx, y + sy, x + sx + 2, y + sy + 2, (230, 230, 240))
    # Earth
    ellipse(x + 52, y + 150, 100, 78, (36, 90, 170))
    ellipse(x + 40, y + 100, 18, 7, (70, 150, 90))
    ellipse(x + 78, y + 96, 14, 6, (70, 150, 90))
    ring(x + 52, y + 150, 100, 78, 3, (140, 190, 240), 0.8)
    # orbit
    ring(x + 52, y + 52, 46, 22, 2, (240, 200, 90), 0.85)
    # satellite
    cx, cy, ang = x + 52, y + 36, -0.5
    ca, sa = math.cos(ang), math.sin(ang)

    def T(px, py):
        return (cx + px * ca - py * sa, cy + px * sa + py * ca)

    def box(x0_, y0_, x1_, y1_, col):
        poly([T(x0_, y0_), T(x1_, y0_), T(x1_, y1_), T(x0_, y1_)], col)
    box(-34, -6, -12, 6, (60, 110, 200))
    box(12, -6, 34, 6, (60, 110, 200))
    for k in (-26, -20, -14, 18, 24, 30):
        a0, a1 = T(k, -6), T(k, 6)
        line(a0[0], a0[1], a1[0], a1[1], 1, (200, 220, 255))
    box(-12, -2, 12, 2, (160, 160, 170))
    box(-9, -9, 9, 9, (214, 190, 90))
    box(-9, -9, 9, -6, (170, 150, 60))
    d = T(0, -13)
    ellipse(d[0], d[1], 6, 3, (230, 230, 230))
    # red strike spark
    star(x + 84, y + 14, 8, 3.2, RED)
    reset_clip()
    icon_border(x, y)


def icon_candle(x, y):
    set_clip(x, y, x + ICON, y + ICON)
    icon_bg(x, y, (26, 24, 34))
    ellipse(x + 52, y + 40, 46, 40, (255, 170, 60), 0.18)
    ellipse(x + 52, y + 40, 28, 26, (255, 190, 80), 0.22)
    # candles
    for cx, top, wd in ((52, 46, 18), (26, 66, 12), (80, 62, 12)):
        rect(x + cx - wd // 2, y + top, x + cx + wd // 2, y + 92, (240, 232, 210))
        rect(x + cx - wd // 2, y + top, x + cx - wd // 2 + 3, y + 92, (210, 200, 176))
        rect(x + cx - 1, y + top - 6, x + cx + 1, y + top, (40, 40, 40))
        ellipse(x + cx, y + top - 14, 6, 11 if wd > 12 else 8, (255, 150, 40))
        ellipse(x + cx, y + top - 12, 3, 6 if wd > 12 else 4, (255, 232, 140))
    rect(x + 8, y + 92, x + 96, y + 98, (90, 76, 60))
    reset_clip()
    icon_border(x, y)


def icon_scales(x, y):
    set_clip(x, y, x + ICON, y + ICON)
    icon_bg(x, y, (226, 220, 200))
    gold = (170, 120, 30)
    rect(x + 49, y + 14, x + 55, y + 88, gold)
    rect(x + 30, y + 88, x + 74, y + 96, gold)
    ellipse(x + 52, y + 12, 6, 6, gold)
    line(x + 14, y + 26, x + 90, y + 26, 4, gold)
    for px in (18, 86):
        line(x + px, y + 26, x + px - 12, y + 56, 1.5, INK)
        line(x + px, y + 26, x + px + 12, y + 56, 1.5, INK)
        poly([(x + px - 16, y + 56), (x + px + 16, y + 56), (x + px + 9, y + 66), (x + px - 9, y + 66)], gold)
    # little gavel-block marks
    rect(x + 6, y + 80, x + 24, y + 86, INK)
    rect(x + 80, y + 80, x + 98, y + 86, INK)
    reset_clip()
    icon_border(x, y)


def icon_ribbon(x, y):
    set_clip(x, y, x + ICON, y + ICON)
    icon_bg(x, y, (226, 220, 200))
    blk = (26, 26, 30)
    poly([(x + 52, y + 46), (x + 22, y + 92), (x + 36, y + 94), (x + 52, y + 70), (x + 68, y + 94), (x + 82, y + 92)], blk)
    poly([(x + 40, y + 52), (x + 64, y + 52), (x + 52, y + 70)], blk)
    ring(x + 52, y + 30, 22, 26, 9, blk)
    ellipse(x + 52, y + 50, 10, 8, blk)
    reset_clip()
    icon_border(x, y)


# ------------------------------------------------------------------ page ----
def build():
    # masthead
    rect(24, 16, 1000, 22, INK)
    text(36, 32, 'THE WORLD IN ONE DAY', 8, INK, bold=True, label='MASTHEAD')
    rect(24, 96, 1000, 98, INK)
    ds = 'THURSDAY, 3 DECEMBER 2026'
    dw = text_w(ds, 4)
    dx = (W - dw) // 2
    text(dx, 106, ds, 4, INK, bold=True, label='DATE')
    rect(24, 112, dx - 16, 128, RED)
    rect(dx + dw + 16, 112, 1000, 128, RED)
    rect(24, 144, 1000, 152, INK)

    # lead
    text(24, 162, 'LEAD STORY · ATTACK WED 2 DEC, REPORTED THU 3 DEC', 2, RED, bold=True, label='LEAD KICKER')
    text(24, 186, 'RUSSIAN DRONES HIT KYIV;', 6, INK, bold=True, label='LEAD H1')
    text(24, 238, 'GERMAN EMBASSY DAMAGED', 6, INK, bold=True, label='LEAD H2')
    text(24, 292, '8 DEAD IN KYIV, 24 ACROSS UKRAINE, 90+ HURT.', 3, INK, label='LEAD S1')
    text(24, 320, 'DRONE FELL BESIDE GERMAN EMBASSY; STAFF UNHURT.', 3, INK, label='LEAD S2')
    scene_kyiv(24, 352, 630, 478)
    frame(24, 352, 630, 478, 2, INK)
    rect(640, 352, 1000, 478, INK)
    para(652, 360, "ZELENSKY: 'ABSOLUTE VILE ACT OF TERROR.' SECOND DIPLOMATIC BUILDING HIT IN TWO DAYS; "
         "UK ENVOY'S HOME HIT BY DEBRIS TUESDAY.", 2, 336, 6, PAPER, maxlines=6)

    # grid
    rect(24, 488, 1000, 491, INK)
    rows = [496, 646, 796]
    cols = [24, 520]
    cells = [
        (icon_leaders, ['KIM MEETS XI', 'IN BEIJING'],
         'FIRST STATE VISIT TO CHINA, BY ARMOURED TRAIN (2 DEC). BOTH VOW CLOSER TIES.'),
        (icon_tanker, ['EU BOARDS SUSPECTED', 'SHADOW FLEET TANKER'],
         "RUSSIAN 'SHADOW FLEET' LINK, ARABIAN SEA. BBC VERIFY: LONG-STANDING TIES TO IRAN."),
        (icon_satellite, ['PENTAGON CONFIRMS', 'CHINA SPACE WEAPON'],
         'ORBITAL KINETIC WEAPON TESTED IN LATE OCT. CAN HIT SATELLITES. REUTERS 1 DEC.'),
        (icon_candle, ['CAPE TOWN FUNERAL', 'HOME: 122 BODIES'],
         'SOUTH AFRICAN POLICE PROBE SUSPECTED FUNERAL-HOME FRAUD.'),
        (icon_scales, ['EL SALVADOR TRIES', '560+ GANG SUSPECTS'],
         'MASS TRIAL OF 560+ ALLEGED GANG MEMBERS BEGAN ON 2 DEC.'),
        (icon_ribbon, ['WORLD MOURNS', 'BUFFETT AND CAINE'],
         'BOTH DIED TUESDAY 1 DEC: WARREN BUFFETT, 96; SIR MICHAEL CAINE, 93. TRIBUTES CONTINUE.'),
    ]
    for i, (ic, head, summ) in enumerate(cells):
        cx = cols[i % 2]
        ry = rows[i // 2]
        ic(cx, ry + 6)
        tx = cx + 120
        text(tx, ry + 4, head[0], 3, INK, bold=True, label='H%d-1' % i)
        text(tx, ry + 30, head[1], 3, INK, bold=True, label='H%d-2' % i)
        para(tx, ry + 62, summ, 2, 360, 6, INK, maxlines=4)
    rect(511, 496, 513, 946, INK)
    rect(24, 643, 1000, 644, INK)
    rect(24, 793, 1000, 794, INK)

    # footer
    rect(24, 954, 1000, 960, INK)
    center(968, 'THE WORLD IN ONE DAY · 3 DECEMBER 2026 · 7 STORIES', 3, INK, bold=True)
    center(996, "ALSO: PANTONE NAMES 'AQUA SPLASH' COLOUR OF THE YEAR 2027", 2, RED)


# ------------------------------------------------------------------- png ----
def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += BUF[y * stride:(y + 1) * stride]

    def chunk(t, d):
        body = t + d
        return struct.pack('>I', len(d)) + body + struct.pack('>I', zlib.crc32(body) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))


def self_check():
    bad = 0
    for i, a in enumerate(BOXES):
        if a[1] < 0 or a[3] > W or a[2] < 0 or a[4] > H:
            print('OUT OF CANVAS', a); bad += 1
        for b in BOXES[i + 1:]:
            if a[1] < b[3] and b[1] < a[3] and a[2] < b[4] and b[2] < a[4]:
                print('OVERLAP', a, b); bad += 1
    if os.environ.get('MAKEFUN_DEBUG'):
        for b in BOXES:
            print(b)
    return bad


def main():
    build()
    bad = self_check()
    out = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'entry.png'), 'wb') as f:
        f.write(png_bytes())
    if bad:
        print('layout problems:', bad, file=sys.stderr)


if __name__ == '__main__':
    main()
