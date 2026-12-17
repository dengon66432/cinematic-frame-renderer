# -*- coding: utf-8 -*-
"""Shots 20-28 of the New York short."""
import math
import numpy as np
from PIL import Image, ImageDraw
from .gfx import (W, H, vgrad, add_radial, paint_disc, fill_rect, fill_round, draw_lines,
                  blend_mask, blend_text, glow_text, text_mask, draw_rain, bokeh_data,
                  draw_bokeh, draw_stars, skyline_data, draw_skyline, draw_windows,
                  smooth, ease_out, lerp)
from .parts import (taxi, subway_train, suspension_bridge, water, brooklyn_bridge,
                    billboard_stack, person_silhouette, eye, drone_show, ferry,
                    glass_facade, tile_wall, ring)
from .landmarks import draw_empire, draw_chrysler, draw_wtc


# ---------------------------------------------------------------- shot 20
def s20(t, d, fi):
    """Staten Island ferry crossing the harbour at night."""
    a = vgrad([(0, (6, 8, 20)), (0.5, (18, 20, 40)), (1, (8, 10, 18))])
    blds, wins = skyline_data(111, -60, W + 60, H * 0.56, 180, 480, 70, 150, 0.40)
    draw_skyline(a, blds, (11, 13, 24))
    draw_windows(a, wins, t, 0.9, (255, 200, 130))
    draw_empire(a, W * 0.24, H * 0.56, 420, (11, 13, 24), edge=(255, 210, 140))
    draw_wtc(a, W * 0.80, H * 0.56, 400, (11, 13, 24), edge=(150, 190, 255))
    water(a, int(H * 0.56), top=(24, 26, 44), bot=(6, 8, 16), t=t, streaks=90, seed=16,
          glows=((0.24, (255, 190, 120), 0.22), (0.80, (140, 180, 255), 0.18)))
    ferry(a, W * 0.28 + t * 10, H * 0.60, 1.45, t)   # one-way drift, not a sine bob
    # ferry reflection
    add_radial(a, W * 0.28 + 300, H * 0.80, 420, 110, (255, 200, 140), 0.20, 1.5)
    add_radial(a, W * 0.5, H * 0.60, 1400, 500, (120, 150, 230), 0.08)
    return a


# ---------------------------------------------------------------- shot 21
def s21(t, d, fi):
    """Silhouette against a huge setting sun."""
    a = vgrad([(0, (22, 16, 52)), (0.30, (96, 40, 84)), (0.55, (226, 104, 66)),
               (0.72, (255, 166, 76)), (1, (255, 214, 140))])
    add_radial(a, W * 0.5, H * 0.52, 900, 420, (255, 180, 90), 0.40)
    paint_disc(a, W * 0.5, H * 0.52, 300, (255, 236, 180), (255, 170, 84))
    water(a, int(H * 0.66), top=(70, 36, 56), bot=(24, 12, 26), t=t, streaks=70, seed=18,
          glows=((0.5, (255, 170, 80), 0.55),))
    # a few distant buildings
    blds, wins = skyline_data(121, -60, W + 60, H * 0.66, 60, 190, 60, 130, 0.0)
    draw_skyline(a, blds, (44, 22, 34))
    person_silhouette(a, W * 0.5, H * 0.99, 620, (12, 10, 18))
    # birds
    rng = np.random.default_rng(51)
    for i in range(9):
        x = rng.uniform(0, W); y = rng.uniform(H * 0.10, H * 0.36)
        sp = rng.uniform(20, 45); ph = rng.uniform(0, 6)
        xx = (x + t * sp) % (W + 100) - 50
        w = rng.uniform(8, 15); flap = math.sin(t * 6 + ph) * 0.5 + 0.5
        draw_lines(a, [(xx - w, yy_ := y - w * 0.3 * flap, xx, y), (xx, y, xx + w, yy_)], (20, 12, 22), width=2)
    add_radial(a, W * 0.5, H * 0.52, 1500, 800, (255, 150, 80), 0.10)
    return a


# ---------------------------------------------------------------- shot 22
def s22(t, d, fi):
    """Looking up a glass tower, gold light climbing the mullions."""
    a = np.zeros((H, W, 3), np.float32) + np.array((16, 22, 36), np.float32)
    glass_facade(a, t, W * 0.5, H * 0.24, (34, 50, 84), (255, 196, 118))
    # gold light climbing
    for k in range(5):
        u = ((t * 0.55 + k * 0.2) % 1.0)
        y = lerp(H, H * 0.24, u)
        draw_lines(a, [(0, y, W, y)], (255, 210, 140), width=5, alpha=0.10 * (1 - u * 0.5))
    add_radial(a, W * 0.5, H * 0.24, 460, 320, (255, 226, 170), 0.50, 1.3)
    return a


# ---------------------------------------------------------------- shot 23
def s23(t, d, fi):
    """Twin towers at night."""
    a = vgrad([(0, (5, 7, 18)), (0.6, (14, 18, 40)), (1, (10, 12, 24))])
    draw_stars(a, 8, 180, 560, t)
    base = H * 0.94
    for i, (cx, hh) in enumerate(((W * 0.34, 780), (W * 0.64, 760))):
        bw = 190
        fill_rect(a, cx - bw / 2, base - hh, cx + bw / 2, base, (16, 18, 30))
        fill_rect(a, cx - bw / 2, base - hh, cx - bw / 2 + 10, base, (120, 150, 210), 0.55)
        # window grid
        for r in range(int(hh / 26)):
            for c in range(6):
                if (r + c) % 2 == 0:
                    x = cx - bw / 2 + 22 + c * 28
                    y = base - hh + 20 + r * 26
                    fill_rect(a, x, y, x + 16, y + 14, (255, 206, 140), 0.75 if r % 3 else 0.45)
        # antenna
        fill_rect(a, cx - 3, base - hh - 90, cx + 3, base - hh, (16, 18, 30))
        add_radial(a, cx, base - hh - 92, 20, 20, (255, 70, 70), 0.6 * (0.6 + 0.4 * math.sin(t * 3 + i)), 1.4)
    # plaza base below the towers
    fill_rect(a, 0, H * 0.90, W, H, (20, 22, 34))
    for i in range(22):
        x = W * 0.10 + i * (W * 0.80 / 21)
        add_radial(a, x, H * 0.905, 16, 8, (255, 210, 150), 0.35, 1.3)
    # plaza lights
    for i in range(60):
        rng = np.random.default_rng(200 + i)
        x = rng.uniform(W * 0.10, W * 0.90); y = rng.uniform(H * 0.925, H * 0.985)
        add_radial(a, x, y, 8, 8, (255, 210, 150), 0.35, 1.2)
    add_radial(a, W * 0.5, H * 0.95, 1100, 160, (255, 180, 120), 0.10)
    return a


# ---------------------------------------------------------------- shot 24
def s24(t, d, fi):
    """Panorama from the observation deck."""
    a = vgrad([(0, (10, 14, 34)), (0.40, (40, 34, 72)), (0.62, (150, 74, 80)),
               (0.75, (236, 140, 86)), (1, (250, 190, 130))])
    add_radial(a, W * 0.62, H * 0.60, 900, 360, (255, 170, 90), 0.30)
    blds, wins = skyline_data(131, -60, W + 60, H * 0.66, 160, 460, 60, 140, 0.40)
    draw_skyline(a, blds, (20, 16, 32))
    draw_windows(a, wins, t, 0.8, (255, 200, 130))
    draw_empire(a, W * 0.30, H * 0.66, 520, (20, 16, 32), edge=(255, 210, 140))
    draw_chrysler(a, W * 0.52, H * 0.66, 430, (20, 16, 32), t=t)
    draw_wtc(a, W * 0.86, H * 0.66, 470, (20, 16, 32), edge=(150, 190, 255))
    water(a, int(H * 0.66), top=(60, 40, 70), bot=(18, 14, 30), t=t, streaks=60, seed=20,
          glows=((0.62, (255, 170, 90), 0.30),))
    suspension_bridge(a, W * 0.30, int(H * 0.70), 130, 620, (24, 18, 32), (255, 120, 90), t, trails=False)
    # deck railing foreground
    fill_rect(a, 0, H * 0.86, W, H * 0.875, (12, 14, 22))
    for x in range(-10, W + 20, 86):
        fill_rect(a, x, H * 0.875, x + 14, H, (12, 14, 22))
    add_radial(a, W * 0.5, H * 0.62, 1500, 700, (255, 150, 90), 0.08)
    return a


# ---------------------------------------------------------------- shot 25
def s25(t, d, fi):
    """Two rivers, one red-lit bridge."""
    a = vgrad([(0, (5, 8, 20)), (0.6, (10, 16, 32)), (1, (6, 8, 18))])
    rng = np.random.default_rng(141)
    for i in range(240):
        y = rng.uniform(0, H)
        x = rng.uniform(0, W)
        ln = rng.uniform(20, 150)
        a[int(y):int(y + 1), int(max(0, x)):int(min(W, x + ln))] += np.array((80, 130, 200), np.float32) * rng.uniform(0.05, 0.18)
    # island
    poly = [(150, H + 60), (480, 260), (740, 110), (980, 120), (1200, 330), (1450, 740), (1580, H + 60)]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    mm = np.asarray(m, np.float32)[..., None] / 255.0
    a[:] = a * (1 - mm) + np.array((13, 15, 24), np.float32) * mm
    for i in range(400):
        u = rng.uniform(0, 1)
        x = 200 + u * 1230 + rng.uniform(-110, 110)
        y = 200 + u * 680 + rng.uniform(-80, 80)
        add_radial(a, x, y, 5, 5, (255, 200, 120), rng.uniform(0.25, 0.7), 1.2)
    # red bridge across the river
    suspension_bridge(a, W * 0.30, H * 0.34, 120, 900, (30, 22, 34), (255, 40, 40), t, trails=True,
                      light=(255, 60, 50))
    add_radial(a, W * 0.30, H * 0.30, 700, 220, (255, 40, 40), 0.18)
    # boats
    for i in range(4):
        bx = (i * 470 + t * 50) % W
        by = 900 - (i % 2) * 140
        add_radial(a, bx, by, 46, 16, (255, 220, 160), 0.30, 1.4)
    add_radial(a, W * 0.55, H * 0.5, 1200, 800, (80, 120, 200), 0.10)
    return a


# ---------------------------------------------------------------- shot 26
def s26(t, d, fi):
    """Extreme close-up: the city reflected in an eye."""
    a = vgrad([(0, (30, 20, 22)), (1, (16, 12, 14))])
    blink = 0.0
    if 0.42 < t < 0.62:
        u = (t - 0.42) / 0.20
        blink = math.sin(u * math.pi) ** 0.7
    eye(a, W * 0.5, H * 0.52, 520, t, blink)
    # heartbeat pulse glow
    for bt in (0.0, 0.62):
        u = ((t - bt) % 1.0) / 1.0
        add_radial(a, W * 0.5, H * 0.52, 200 + u * 700, 160 + u * 500, (255, 90, 80), 0.10 * (1 - u), 1.6)
    return a


# ---------------------------------------------------------------- shot 27
def s27(t, d, fi):
    """Drone light show over the skyline: NEW YORK."""
    a = vgrad([(0, (4, 6, 16)), (0.65, (10, 14, 30)), (1, (14, 16, 26))])
    draw_stars(a, 9, 260, 700, t)
    blds, wins = skyline_data(151, -60, W + 60, H * 0.90, 200, 460, 70, 150, 0.35)
    draw_skyline(a, blds, (8, 10, 18))
    draw_windows(a, wins, t, 0.55, (255, 200, 130))
    # drone text
    drone_show(a, "NEW YORK", "impact", 270, W * 0.5, H * 0.32, t, (215, 240, 255), 1.0)
    # drone skyline outline
    pts = [(120, 560), (240, 470), (330, 540), (430, 420), (520, 530), (640, 380),
           (760, 520), (860, 460), (980, 560), (1100, 430), (1230, 540), (1350, 480),
           (1480, 570), (1620, 500), (1760, 580)]
    for i in range(len(pts) - 1):
        for k in range(14):
            u = k / 13
            x = lerp(pts[i][0], pts[i + 1][0], u)
            y = lerp(pts[i][1], pts[i + 1][1], u)
            aa = 0.6 + 0.4 * math.sin(t * 3 + i + k)
            add_radial(a, x, y, 5, 5, (150, 210, 255), 0.55 * aa, 1.3)
    add_radial(a, W * 0.5, H * 0.30, 1000, 400, (80, 140, 255), 0.08)
    return a


# ---------------------------------------------------------------- shot 28
def s28(t, d, fi):
    """Back to the '1' sign — uptown this time."""
    a = vgrad([(0, (10, 14, 22)), (0.6, (26, 32, 46)), (1, (16, 20, 30))])
    tile_wall(a, size=80, line=(26, 30, 42), seed=4)
    pull = 1.0                          # sign is locked; zoom lives in the camera only
    cx = W * 0.5
    cy = H * 0.42
    draw_lines(a, [(cx - 150, 0, cx - 150, cy - 210 * pull), (cx + 150, 0, cx + 150, cy - 210 * pull)],
               (110, 116, 132), width=7)
    add_radial(a, cx, cy, 520 * pull, 520 * pull, (120, 170, 255), 0.12)
    paint_disc(a, cx, cy, 205 * pull, (10, 12, 18), (24, 30, 44))
    ring(a, cx, cy, 188 * pull, 9, (242, 246, 252))
    blend_text(a, "1", "arialbd", 250 * pull, cx, cy + 6 * pull, (255, 255, 255), anchor="cc")
    fill_round(a, cx - 320, cy + 245, cx + 320, cy + 335, 12, (14, 18, 26))
    blend_text(a, "UPTOWN & THE BRONX", "segoeuib", 34, cx, cy + 266, (236, 241, 250),
               anchor="ct", tracking=4)
    fl = 0.80 + 0.20 * math.sin(t * 26) if (t % 2.7) < 0.22 else 1.0
    add_radial(a, W * 0.5, -120, 980, 300, (190, 215, 255), 0.10 * fl)
    return a
