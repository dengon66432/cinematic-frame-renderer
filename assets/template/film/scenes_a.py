# -*- coding: utf-8 -*-
"""Shots 01-09 of the New York short."""
import math
import numpy as np
from PIL import Image
from .gfx import (W, H, vgrad, add_radial, paint_disc, fill_rect, fill_round, draw_lines,
                  blend_mask, blend_text, glow_text, text_mask, draw_rain, bokeh_data,
                  draw_bokeh, draw_stars, skyline_data, draw_skyline, draw_windows,
                  smooth, ease_out, lerp, font, fg_bokeh, fg_blur)
from .parts import (taxi, brooklyn_bridge, water, clock_face, ring, tile_wall)
from .cine import atmos, sky_clouds, base_glow


def _birds(a, t, n=6, color=(20, 16, 26), seed=3):
    rng = np.random.default_rng(seed)
    for i in range(n):
        x = rng.uniform(0, W)
        y = rng.uniform(H * 0.12, H * 0.45)
        sp = rng.uniform(18, 40)
        ph = rng.uniform(0, 6)
        xx = (x + t * sp) % (W + 120) - 60
        yy = y + math.sin(t * 1.4 + ph) * 12
        w = rng.uniform(9, 16)
        flap = math.sin(t * 7 + ph) * 0.5 + 0.5
        draw_lines(a, [(xx - w, yy - w * 0.35 * flap, xx, yy),
                       (xx, yy, xx + w, yy - w * 0.35 * flap)], color, width=2, alpha=0.8)


# ---------------------------------------------------------------- shot 01
def s01(t, d, fi):
    """Subway '1' bullet hanging in a tiled station."""
    a = vgrad([(0, (10, 14, 22)), (0.6, (28, 34, 48)), (1, (18, 22, 32))])
    tile_wall(a, size=80, line=(26, 30, 42), seed=4)
    # station light: warm from below, cool from above, haze in the middle
    add_radial(a, W * 0.5, H * 0.10, 1100, 420, (150, 190, 255), 0.10)
    atmos(a, y=0.34, height=0.30, color=(40, 52, 74), strength=0.22)
    push = 1.0                          # sign is locked; zoom lives in the camera only
    cx = W * 0.5
    cy = H * 0.42
    draw_lines(a, [(cx - 150, 0, cx - 150, cy - 210), (cx + 150, 0, cx + 150, cy - 210)],
               (110, 116, 132), width=7)
    add_radial(a, cx, cy, 520 * push, 520 * push, (120, 170, 255), 0.12)
    paint_disc(a, cx, cy, 205 * push, (10, 12, 18), (24, 30, 44))
    ring(a, cx, cy, 188 * push, 9, (242, 246, 252))
    blend_text(a, "1", "arialbd", 250 * push, cx, cy + 6 * push, (255, 255, 255), anchor="cc")
    fill_round(a, cx - 320, cy + 245, cx + 320, cy + 335, 12, (14, 18, 26))
    blend_text(a, "DOWNTOWN & BROOKLYN", "segoeuib", 34, cx, cy + 266, (236, 241, 250),
               anchor="ct", tracking=4)
    fl = 0.80 + 0.20 * math.sin(t * 26) if (t % 2.7) < 0.22 else 1.0
    add_radial(a, W * 0.5, -120, 980, 300, (190, 215, 255), 0.10 * fl)
    add_radial(a, W * 0.18, H * 0.9, 420, 200, (255, 190, 110), 0.06)
    # out-of-focus handrail crossing the near foreground
    fg_blur(a, lambda L: draw_lines(L, [(-40, H * 1.02, W * 0.42, H * 0.80),
                                        (W * 0.30, H * 1.05, W * 0.72, H * 0.84)],
                                    (8, 10, 16), width=54, alpha=0.95), radius=12, dark=0.55)
    return a


# ---------------------------------------------------------------- shot 02
def s02(t, d, fi):
    """Yellow cab in the rain at night."""
    a = vgrad([(0, (8, 10, 18)), (0.42, (20, 26, 40)), (0.60, (28, 34, 48)), (1, (10, 12, 18))])
    blds, wins = skyline_data(31, -60, W + 60, 660, 200, 520, 90, 190, 0.35)
    draw_skyline(a, blds, (12, 16, 24), rim=(90, 120, 170), rim_side=-1,
                 haze=(30, 40, 60), haze_y=0.62)
    draw_windows(a, wins, t, 0.45, (255, 200, 130))
    draw_bokeh(a, bokeh_data(5, 170, 0, W, 110, 640, 4, 15), t, 0.25, 0.45)
    atmos(a, y=0.60, height=0.22, color=(34, 44, 66), strength=0.30)
    # road
    fill_rect(a, 0, 700, W, H, (13, 15, 21))
    rng = np.random.default_rng(12)
    for i in range(90):
        x = rng.uniform(-60, W); ln = rng.uniform(30, 210); y = rng.uniform(715, H - 4)
        c = (255, 190, 90) if rng.random() < 0.55 else (255, 70, 55)
        a[int(y):int(y + 3), int(max(0, x)):int(min(W, x + ln))] += np.array(c, np.float32) * rng.uniform(0.04, 0.15)
    # wet reflection columns
    for (px, c, s) in ((0.26, (255, 200, 110), 0.30), (0.74, (255, 90, 70), 0.18), (0.5, (120, 170, 255), 0.10)):
        add_radial(a, px * W, 830, 120, 260, c, s, 1.6)
    taxi(a, W * 0.24, 800, 1.35, (118, 90, 34), t)
    # the cab doubles itself in the wet asphalt
    from PIL import ImageFilter
    ref = Image.fromarray(np.clip(a[660:800], 0, 255).astype(np.uint8)).transpose(Image.FLIP_TOP_BOTTOM)
    ref = ref.filter(ImageFilter.GaussianBlur(7))
    ra = np.asarray(ref, np.float32)
    a[800:940] = a[800:940] * 0.80 + ra * 0.20
    draw_rain(a, t, seed=11, n=340, slant=-0.24, color=(185, 210, 255), intensity=1.0)
    add_radial(a, W * 0.5, H - 60, 1100, 220, (60, 90, 140), 0.10)
    # near-lens rain: fat, out of focus, streaking past the camera
    fg_bokeh(a, t, n=10, rmin=30, rmax=70, color=(255, 210, 160), gain=0.30,
             speed=260, seed=31, ymin=0.30, ymax=1.05)
    fg_blur(a, lambda L: draw_rain(L, t * 2.2, seed=77, n=60, slant=-0.30,
                                   color=(200, 220, 255), intensity=1.0), radius=9)
    return a


# ---------------------------------------------------------------- shot 03
def s03(t, d, fi):
    """Title card over a burning sunset skyline."""
    a = vgrad([(0, (8, 10, 30)), (0.34, (32, 24, 68)), (0.60, (150, 62, 72)),
               (0.76, (255, 142, 62)), (1, (255, 206, 130))])
    sky_clouds(a, seed=12, y0=0, y1=H * 0.62, color=(120, 60, 110), alpha=0.30)
    add_radial(a, W * 0.5, H * 0.70, 820, 320, (255, 185, 95), 0.42)
    paint_disc(a, W * 0.5, H * 0.70, 118, (255, 238, 185), (255, 172, 84))
    # sun rays fanning through the haze
    for i in range(9):
        ang = -math.pi * 0.92 + i * (math.pi * 0.84 / 8)
        segs = []
        for k in range(24):
            u0, u1 = k / 24, (k + 1) / 24
            r0, r1 = 120 + u0 * 900, 120 + u1 * 900
            segs.append((W * 0.5 + math.cos(ang) * r0, H * 0.70 + math.sin(ang) * r0,
                         W * 0.5 + math.cos(ang) * r1, H * 0.70 + math.sin(ang) * r1))
        draw_lines(a, segs, (255, 214, 160), width=90, alpha=0.022)
    blds, wins = skyline_data(41, -60, W + 60, H + 40, 220, 540, 70, 150, 0.30)
    draw_skyline(a, blds, (16, 12, 26), rim=(255, 150, 90), rim_side=-1, haze=(120, 60, 90), haze_y=0.80)
    draw_windows(a, wins, t, 0.30, (255, 190, 120))
    _birds(a, t, 7, (24, 14, 26), 9)
    k = smooth(min(1.0, t / 0.85))
    sc = 1.0                            # no title zoom — fade only
    glow_text(a, "WELCOME TO", "ariblk", 92 * sc, W / 2, H * 0.185, (255, 255, 255),
              (255, 120, 60), alpha=k, tracking=30, anchor="ct")
    glow_text(a, "NEW YORK", "impact", 240 * sc, W / 2, H * 0.315, (255, 255, 255),
              (255, 150, 70), alpha=k, tracking=12, anchor="ct")
    glow_text(a, "欢迎来到纽约", "msyhbd", 66 * sc, W / 2, H * 0.545, (255, 246, 236),
              (255, 140, 80), alpha=k, tracking=14, anchor="ct")
    return a


# ---------------------------------------------------------------- shot 04
def s04(t, d, fi):
    """Sunset behind the Brooklyn Bridge."""
    a = vgrad([(0, (14, 16, 42)), (0.30, (54, 34, 84)), (0.52, (206, 92, 74)),
               (0.70, (255, 160, 78)), (1, (255, 208, 132))])
    add_radial(a, W * 0.5, H * 0.585, 820, 320, (255, 190, 100), 0.45)
    paint_disc(a, W * 0.5, H * 0.585, 128, (255, 240, 190), (255, 186, 92))
    water(a, 636, top=(52, 30, 58), bot=(12, 8, 22), t=t, streaks=80, seed=8,
          glows=((0.5, (255, 172, 84), 0.55),))
    brooklyn_bridge(a, W * 0.5, 620, 300, 640, (16, 12, 26), t)
    _birds(a, t, 6, (26, 14, 24), 4)
    fill_rect(a, 0, H - 96, W, H, (10, 8, 16))
    for x in range(-20, W + 40, 96):
        fill_rect(a, x, H - 150, x + 12, H - 90, (10, 8, 16))
    add_radial(a, W * 0.5, H * 0.585, 1500, 700, (255, 150, 80), 0.10)
    return a


# ---------------------------------------------------------------- shot 05
def s05(t, d, fi):
    """Night skyline, camera tilting up as the city lights climb."""
    p = smooth(t / d)
    a = vgrad([(0, (5, 7, 18)), (0.45, (15, 20, 44)), (0.78, (38, 36, 74)), (1, (92, 58, 86))])
    sky_clouds(a, seed=21, y0=0, y1=H * 0.7, color=(60, 66, 104), alpha=0.07)
    draw_stars(a, 6, 220, 640, t)
    base = H - 30                       # skyline locked off: no tilt, lights climb instead
    blds, wins = skyline_data(51, -60, W + 60, base, 240, 600, 60, 120, 0.40)
    draw_skyline(a, blds, (11, 13, 23), rim=(120, 150, 210), rim_side=1)
    draw_windows(a, wins, t, 0.95, (255, 200, 120))
    from .landmarks import draw_empire, draw_chrysler, draw_wtc
    draw_empire(a, W * 0.34, base, 720, (12, 14, 24), edge=(255, 210, 140))
    draw_chrysler(a, W * 0.63, base, 580, (12, 14, 24), t=t)
    draw_wtc(a, W * 0.83, base, 660, (12, 14, 24), edge=(150, 190, 255))
    # light pooling at street level
    base_glow(a, base / H, (255, 160, 90), 0.26, 0.22)
    # antenna beacons
    for (bx, by) in ((W * 0.34, base - 726), (W * 0.63, base - 590), (W * 0.83, base - 668)):
        add_radial(a, bx, by, 26, 26, (255, 80, 70), 0.55 * (0.6 + 0.4 * math.sin(t * 3)), 1.4)
    # searchlights
    for i in range(3):
        ang = -math.pi / 2 + math.sin(t * 0.5 + i * 2.1) * 0.55
        x0 = W * (0.30 + 0.2 * i); y0 = base - 120
        x1 = x0 + math.cos(ang) * 1400; y1 = y0 + math.sin(ang) * 1400
        segs = []
        for k in range(30):
            u0 = k / 30; u1 = (k + 1) / 30
            segs.append((x0 + (x1 - x0) * u0, y0 + (y1 - y0) * u0, x0 + (x1 - x0) * u1, y0 + (y1 - y0) * u1))
        draw_lines(a, segs, (150, 190, 255), width=60, alpha=0.035)
    # rising light streaks
    for i in range(26):
        x = (i * 137 + t * 60) % W
        y = H - ((i * 211 + t * 190) % (H + 200))
        add_radial(a, x, y, 8, 46, (255, 210, 150), 0.16, 1.3)
    return a


# ---------------------------------------------------------------- shot 06
def s06(t, d, fi):
    """Times Square: stacked billboards, crowd, light beams."""
    z = 1.0 + 0.05 * smooth(t / d)
    a = vgrad([(0, (5, 5, 12)), (1, (22, 16, 30))])
    fill_rect(a, 0, 0, 250, H, (7, 7, 13))
    fill_rect(a, W - 250, 0, W, H, (7, 7, 13))
    for x in range(30, 250, 60):
        fill_rect(a, x, 0, x + 26, H, (12, 12, 20))
        for x2 in range(W - 240, W - 30, 60):
            fill_rect(a, x2, 0, x2 + 26, H, (12, 12, 20))
    from .parts import billboard_stack
    billboard_stack(a, t, 250, W - 250, 40, H - 150, seed=5)
    # dark mullions between the billboard blocks
    for x in (250 + 470, 250 + 940):
        fill_rect(a, x - 10, 30, x + 10, H - 140, (8, 8, 14), 0.9)
    fill_rect(a, 240, 30, W - 240, 44, (8, 8, 14), 0.9)
    add_radial(a, W * 0.5, H - 120, 980, 240, (255, 180, 120), 0.30)
    # crowd
    rng = np.random.default_rng(17)
    for i in range(210):
        x = rng.uniform(-40, W + 40)
        y = H - rng.uniform(4, 96)
        r = rng.uniform(7, 16)
        paint_disc(a, x, y, r, (8, 8, 14), (16, 16, 26))
        if rng.random() < 0.30:
            fill_round(a, x - r * 1.2, y - r * 2.6, x + r * 1.2, y - r * 0.9, r, (10, 10, 18))
    # light beams
    for i in range(4):
        ang = -math.pi / 2 + (i - 1.5) * 0.35
        x0 = W * 0.5; y0 = H - 200
        segs = [(x0, y0, x0 + math.cos(ang) * 1500, y0 + math.sin(ang) * 1500)]
        draw_lines(a, segs, (255, 230, 190), width=120, alpha=0.035)
    add_radial(a, W * 0.5, H * 0.45, 1100, 700, (255, 140, 160), 0.10)
    from .cine import spotlight
    spotlight(a, W * 0.5, H * 0.46, W * 0.56, H * 0.62, inner=1.0, outer=0.22, power=1.5)
    return a


# ---------------------------------------------------------------- shot 07
def s07(t, d, fi):
    """Aerial: Manhattan between two rivers."""
    a = vgrad([(0, (8, 14, 30)), (0.55, (12, 20, 40)), (1, (8, 12, 24))])
    rng = np.random.default_rng(23)
    from PIL import Image, ImageDraw
    # ---- water everywhere (two rivers) with shimmer
    for i in range(420):
        y = rng.uniform(0, H)
        x = rng.uniform(0, W)
        ln = rng.uniform(20, 170)
        a[int(y):int(y + 1), int(max(0, x)):int(min(W, x + ln))] += np.array((110, 165, 235), np.float32) * rng.uniform(0.06, 0.22)
    # ---- Manhattan: a long island running diagonally through frame
    spine = [(-120, 980), (300, 830), (620, 690), (860, 520), (1060, 330), (1300, 160), (1560, -60)]
    half = [70, 130, 175, 185, 170, 130, 70]
    up, lo = [], []
    for i, (x, y) in enumerate(spine):
        up.append((x, y - half[i]))
        lo.append((x, y + half[i]))
    poly = up + lo[::-1]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    mm = np.asarray(m, np.float32)[..., None] / 255.0
    a[:] = a * (1 - mm) + np.array((26, 30, 44), np.float32) * mm
    # ---- dense street grid of lights on the island
    for i in range(1100):
        u = rng.uniform(0, 1)
        idx = min(len(spine) - 2, int(u * (len(spine) - 1)))
        f = u * (len(spine) - 1) - idx
        cx = lerp(spine[idx][0], spine[idx + 1][0], f)
        cy = lerp(spine[idx][1], spine[idx + 1][1], f)
        hw = lerp(half[idx], half[idx + 1], f)
        off = rng.uniform(-1, 1) * hw * 0.92
        # offset perpendicular to the spine
        dx = spine[idx + 1][0] - spine[idx][0]
        dy = spine[idx + 1][1] - spine[idx][1]
        L = math.hypot(dx, dy) or 1
        x = cx - dy / L * off
        y = cy + dx / L * off
        c = (255, 198, 120) if rng.random() < 0.72 else (170, 205, 255)
        add_radial(a, x, y, 5, 5, c, rng.uniform(0.25, 0.85), 1.2)
    # ---- bright shoreline edge
    for i in range(len(spine) - 1):
        for side in (-1, 1):
            for k in range(26):
                f = k / 25
                x = lerp(spine[i][0], spine[i + 1][0], f)
                y = lerp(spine[i][1], spine[i + 1][1], f) + side * lerp(half[i], half[i + 1], f)
                add_radial(a, x, y, 7, 5, (255, 205, 140), 0.16, 1.3)
    # ---- bridges crossing both rivers
    for (x0, y0, x1, y1) in ((60, 950, 700, 690), (120, 300, 760, 560), (880, 250, 1500, 60), (1180, 900, 1750, 640)):
        draw_lines(a, [(x0, y0, x1, y1)], (62, 66, 84), width=8, alpha=0.95)
        for k in range(18):
            u = k / 17
            add_radial(a, lerp(x0, x1, u), lerp(y0, y1, u), 7, 7, (255, 210, 150), 0.65, 1.2)
    # ---- boats with light trails
    for i in range(6):
        bx = (i * 380 + t * 45) % W
        by = 940 - (i % 3) * 100
        add_radial(a, bx, by, 52, 16, (255, 220, 160), 0.40, 1.4)
        draw_lines(a, [(bx - 60, by + 6, bx - 260, by + 16)], (255, 225, 180), width=4, alpha=0.10)
    add_radial(a, W * 0.5, H * 0.5, 1300, 850, (90, 130, 210), 0.12)
    return a


# ---------------------------------------------------------------- shot 08
def s08(t, d, fi):
    """Grand Central's opal clock."""
    a = vgrad([(0, (12, 30, 30)), (0.55, (8, 20, 22)), (1, (5, 12, 14))])
    # celestial ceiling glow
    add_radial(a, W * 0.5, H * 0.30, 1100, 520, (70, 130, 170), 0.22)
    for i in range(90):
        rng = np.random.default_rng(100 + i)
        add_radial(a, rng.uniform(100, W - 100), rng.uniform(40, 420), 3, 3, (200, 230, 255), 0.35, 1.2)
    # side faces in perspective
    from PIL import Image, ImageDraw
    for sx, flip in ((-1, 1), (1, -1)):
        m = Image.new("L", (W, H), 0)
        d2 = ImageDraw.Draw(m)
        x_out = W * 0.5 + flip * 470
        d2.polygon([(W * 0.5 + flip * 300, 300), (x_out, 360), (x_out, 760), (W * 0.5 + flip * 300, 800)], fill=255)
        mm = np.asarray(m, np.float32)[..., None] / 255.0
        a[:] = a * (1 - mm * 0.85) + np.array((22, 30, 30), np.float32) * (mm * 0.85)
    clock_face(a, W * 0.5, H * 0.5, 300, t)
    add_radial(a, W * 0.5, H * 0.5, 700, 600, (255, 226, 160), 0.14)
    # brass arch frame
    for x in range(-40, W + 40, 8):
        pass
    draw_lines(a, [(W * 0.5 - 420, 250, W * 0.5 - 420, 830), (W * 0.5 + 420, 250, W * 0.5 + 420, 830)],
               (150, 112, 56), width=10, alpha=0.55)
    return a


# ---------------------------------------------------------------- shot 09
def s09(t, d, fi):
    """Subway tunnel POV, lights strobing toward the exit."""
    a = np.zeros((H, W, 3), np.float32) + np.array((6, 6, 10), np.float32)
    vpx, vpy = W * 0.5, H * 0.46
    # tunnel mouth
    add_radial(a, vpx, vpy, 520, 380, (255, 226, 180), 0.26, 1.5)
    paint_disc(a, vpx, vpy, 92, (255, 240, 205), (255, 208, 148))
    add_radial(a, vpx, vpy, 150, 150, (255, 248, 220), 0.30, 1.2)
    # rails
    draw_lines(a, [(vpx - 14, vpy, W * 0.06, H), (vpx + 14, vpy, W * 0.94, H)], (150, 150, 165), width=6)
    draw_lines(a, [(vpx - 60, vpy, W * 0.16, H), (vpx + 60, vpy, W * 0.84, H)], (70, 70, 84), width=4)
    # sleepers + ceiling lights rushing at the camera
    sp = 1.6
    for k in range(16):
        u = ((k + (t * sp) % 1.0) / 16.0)
        yy = vpy + (H - vpy) * (u ** 2.3)
        half = 60 + (W * 0.44) * (u ** 2.3)
        c = 30 + 70 * (u ** 1.5)
        draw_lines(a, [(vpx - half, yy, vpx + half, yy)], (c, c, c + 8), width=max(2, int(10 * u)))
        # ceiling light
        if k % 2 == 0:
            ly = vpy - (vpy * 0.9) * (u ** 2.3)
            add_radial(a, vpx, ly, 20 + 130 * u, 10 + 40 * u, (210, 230, 255), 0.30 * (1 - u * 0.4), 1.3)
    # speed streaks
    rng = np.random.default_rng(29)
    for i in range(40):
        ang = rng.uniform(0, math.tau)
        r0 = rng.uniform(60, 300); r1 = r0 + rng.uniform(80, 420)
        x0 = vpx + math.cos(ang) * r0; y0 = vpy + math.sin(ang) * r0 * 0.7
        x1 = vpx + math.cos(ang) * r1; y1 = vpy + math.sin(ang) * r1 * 0.7
        draw_lines(a, [(x0, y0, x1, y1)], (150, 170, 210), width=2, alpha=0.10)
    return a
