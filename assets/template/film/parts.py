# -*- coding: utf-8 -*-
"""Reusable composite drawings (bridges, water, vehicles, city parts)."""
import math
import functools
import numpy as np
from PIL import Image, ImageDraw
from .gfx import (W, H, add_radial, paint_disc, blend_mask, fill_rect, draw_lines,
                  lerp,
                  fill_round, text_mask, catenary_pts, smooth, shade_rect)


def water(arr, y0, top=(16, 34, 58), bot=(4, 10, 20), t=0.0, streaks=90, seed=3,
          glows=((0.35, (255, 150, 60), 0.35), (0.62, (90, 160, 255), 0.22))):
    """Dark water with animated horizontal shimmer streaks + soft light columns."""
    h = H - y0
    ys = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    col = np.array(top, np.float32) * (1 - ys) + np.array(bot, np.float32) * ys
    arr[y0:H] = arr[y0:H] * 0.0 + col
    rng = np.random.default_rng(seed)
    for i in range(streaks):
        yy = y0 + rng.uniform(0, h) ** 1.4 * h
        ln = rng.uniform(30, 260) * (0.5 + yy / H)
        xx = rng.uniform(-100, W)
        a = rng.uniform(0.03, 0.16)
        w = int(max(1, ln))
        y = int(yy)
        if 0 <= y < H:
            arr[y:y + 1, int(max(0, xx)):int(min(W, xx + w))] += np.array((200, 220, 255), np.float32) * a
    for (px, c, s) in glows:
        add_radial(arr, px * W, y0 + h * 0.25, 150, h * 0.9, c, s, 1.6)


def bridge_lights(arr, pts, t, color=(255, 214, 150), gain=1.0, r=2.4):
    col = np.array(color, np.float32)
    for i, (x, y) in enumerate(pts):
        a = gain * (0.55 + 0.45 * math.sin(t * 2.4 + i * 0.9))
        xi = int(x); yi = int(y)
        if 1 <= xi < W - 2 and 1 <= yi < H - 2:
            arr[yi - 1:yi + 2, xi - 1:xi + 2] += col * (a * 0.5)
            arr[yi, xi] = arr[yi, xi] * (1 - a * 0.8) + np.array((255, 250, 235), np.float32) * (a * 0.8)


def brooklyn_bridge(arr, cx, deck_y, tower_h, span, color, t=0.0, cars=True, light=(255, 205, 130)):
    """Brooklyn Bridge silhouette: two gothic towers + main cables + suspenders."""
    col = np.array(color, np.float32)
    tw = 46 * (tower_h / 300.0)
    t1x = cx - span / 2
    t2x = cx + span / 2
    top_y = deck_y - tower_h
    for tx in (t1x, t2x):
        # two legs
        fill_rect(arr, tx - tw, top_y, tx - tw * 0.18, deck_y, color)
        fill_rect(arr, tx + tw * 0.18, top_y, tx + tw, deck_y, color)
        # gothic arches (two stacked)
        for k in range(2):
            ay = top_y + tower_h * (0.16 + 0.34 * k)
            ah = tower_h * 0.30
            m = Image.new("L", (int(tw * 1.7), int(ah)), 0)
            d = ImageDraw.Draw(m)
            d.pieslice([2, 0, tw * 1.7 - 2, ah * 1.55], 180, 360, fill=255)
            mm = np.asarray(m, np.float32)[..., None] / 255.0
            bx = int(tx - tw * 0.85); by = int(ay)
            sub = arr[by:by + mm.shape[0], bx:bx + mm.shape[1]]
            keep = sub * mm
            dark = np.array((8, 12, 22), np.float32)
            sub[:] = sub * (1 - mm * 0.92) + dark * (mm * 0.92)
        # cap beam
        fill_rect(arr, tx - tw * 1.15, top_y - 10, tx + tw * 1.15, top_y + 12, color)
        fill_rect(arr, tx - tw * 0.7, top_y - 26, tx + tw * 0.7, top_y - 8, color)
    # main cables
    segs = []
    sag = span * 0.17
    for (x0, x1) in ((cx - span * 1.55, t1x), (t1x, t2x), (t2x, cx + span * 1.55)):
        pts = catenary_pts(x0, x1, top_y + 6, sag if x1 - x0 > span * 0.8 else sag * 0.35, 40)
        segs += [(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) for i in range(len(pts) - 1)]
    draw_lines(arr, segs, color, width=max(2, int(3 * tower_h / 300)), alpha=1.0)
    # suspenders
    sus = []
    pts = catenary_pts(t1x, t2x, top_y + 6, sag, 26)
    for (x, y) in pts[2:-2]:
        sus.append((x, y, x, deck_y))
    draw_lines(arr, sus, color, width=1, alpha=0.85)
    # deck
    fill_rect(arr, cx - span * 1.7, deck_y, cx + span * 1.7, deck_y + 16 * (tower_h / 300), color)
    # cables lights
    lp = catenary_pts(t1x, t2x, top_y + 6, sag, 22)
    bridge_lights(arr, lp, t, light, 0.9)
    if cars:
        rng = np.random.default_rng(7)
        for i in range(16):
            ph = rng.uniform(0, 1)
            sp = rng.uniform(0.06, 0.13)
            xx = (cx - span * 1.6 + ((ph + sp * t) % 1.0) * span * 3.2)
            red = (rng.random() < 0.5)
            c = (255, 70, 60) if red else (255, 235, 200)
            add_radial(arr, xx, deck_y + 4, 26, 12, c, 0.5, 1.4)
            arr[int(deck_y + 2):int(deck_y + 7), int(xx) - 3:int(xx) + 3] = np.array(c, np.float32)


def suspension_bridge(arr, cx, deck_y, tower_h, span, color, cable=(255, 60, 50), t=0.0,
                      trails=True, light=(255, 120, 90)):
    """Generic suspension bridge with lit cables and long-exposure traffic trails."""
    col = np.array(color, np.float32)
    t1x = cx - span / 2
    t2x = cx + span / 2
    top_y = deck_y - tower_h
    tw = 26 * (tower_h / 300.0)
    for tx in (t1x, t2x):
        fill_rect(arr, tx - tw, top_y, tx - tw * 0.2, deck_y, color)
        fill_rect(arr, tx + tw * 0.2, top_y, tx + tw, deck_y, color)
        fill_rect(arr, tx - tw * 1.5, top_y - 8, tx + tw * 1.5, top_y + 10, color)
    segs = []
    sag = span * 0.14
    for (x0, x1, s) in ((cx - span * 1.7, t1x, sag * 0.3), (t1x, t2x, sag), (t2x, cx + span * 1.7, sag * 0.3)):
        pts = catenary_pts(x0, x1, top_y + 4, s, 40)
        segs += [(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) for i in range(len(pts) - 1)]
    draw_lines(arr, segs, cable, width=max(2, int(3 * tower_h / 300)), alpha=0.95)
    sus = []
    for (x, y) in catenary_pts(t1x, t2x, top_y + 4, sag, 30)[2:-2]:
        sus.append((x, y, x, deck_y))
    draw_lines(arr, sus, cable, width=1, alpha=0.55)
    fill_rect(arr, cx - span * 1.8, deck_y, cx + span * 1.8, deck_y + 14, (14, 16, 22))
    if trails:
        rng = np.random.default_rng(11)
        for i in range(22):
            y = deck_y + rng.uniform(-6, 8)
            x0 = rng.uniform(cx - span * 1.6, cx + span * 0.2)
            ln = rng.uniform(120, 420)
            red = rng.random() < 0.55
            c = np.array((255, 60, 50) if red else (235, 240, 255), np.float32)
            xx = x0 + (t * rng.uniform(60, 160)) % 500
            x0i = int(max(0, xx - ln)); x1i = int(min(W, xx))
            arr[int(y):int(y + 2), x0i:x1i] = arr[int(y):int(y + 2), x0i:x1i] * 0.5 + c * 0.5
    pts = catenary_pts(t1x, t2x, top_y + 4, sag, 24)
    bridge_lights(arr, pts, t, light, 1.0)


def taxi(arr, x, y, s=1.0, body=(255, 186, 22), t=0.0, lights=True, shadow=True):
    """Yellow cab, three-quarter side view; (x,y) = front-bottom-left of body."""
    bw = 450 * s
    bh = 92 * s
    cab_w = 186 * s
    cab_h = 92 * s
    if shadow:
        add_radial(arr, x + bw / 2, y + bh + 8 * s, bw * 0.60, 20 * s, (0, 0, 0), 0.65, 1.4)
    # body
    fill_round(arr, x, y, x + bw, y + bh, 24 * s, body)
    # cabin: tapered roof
    m = Image.new("L", (int(bw + 40), int(cab_h + 40)), 0)
    ImageDraw.Draw(m).polygon([(20 + bw * 0.16, cab_h + 20), (20 + bw * 0.20, 18),
                               (20 + bw * 0.20 + cab_w, 18), (20 + bw * 0.20 + cab_w + bw * 0.05, cab_h + 20)], fill=255)
    mm = np.asarray(m, np.float32)[..., None] / 255.0
    bx = int(x - 20); by = int(y - cab_h - 18)
    x0 = max(0, bx); y0 = max(0, by)
    x1 = min(W, bx + mm.shape[1]); y1 = min(H, by + mm.shape[0])
    if x1 > x0 and y1 > y0:
        sub = mm[y0 - by:y1 - by, x0 - bx:x1 - bx]
        dst = arr[y0:y1, x0:x1]
        dst[:] = dst * (1 - sub) + np.array(body, np.float32) * sub
    # windows (windscreen + side glass)
    fill_round(arr, x + bw * 0.215, y - cab_h + 14 * s, x + bw * 0.215 + cab_w * 0.50, y - 4 * s, 10 * s, (14, 20, 32), 0.93)
    fill_round(arr, x + bw * 0.20 + cab_w * 0.60, y - cab_h + 14 * s, x + bw * 0.20 + cab_w * 0.94, y - 4 * s, 10 * s, (14, 20, 32), 0.93)
    # key light: the body falls off from roof to sill, the cabin keeps a hot top edge
    shade_rect(arr, x, y, x + bw, y + bh, 24 * s, 1.0, 0.18)
    shade_rect(arr, x + bw * 0.20, y - cab_h, x + bw * 0.20 + cab_w + bw * 0.05, y, 10 * s, 1.0, 0.45)
    rim = (255, 206, 152)
    rw = max(2, int(3 * s))
    draw_lines(arr, [(x + 10 * s, y + 2, x + bw * 0.19, y + 2)], rim, width=rw, alpha=0.42)
    draw_lines(arr, [(x + bw * 0.215, y - cab_h + 2, x + bw * 0.215 + cab_w, y - cab_h + 2)],
               rim, width=rw, alpha=0.40)
    # wheels
    for wx in (x + bw * 0.19, x + bw * 0.80):
        paint_disc(arr, wx, y + bh, 32 * s, (12, 12, 14), (30, 30, 34))
        paint_disc(arr, wx, y + bh, 13 * s, (150, 150, 158))
    # checker stripe
    for i in range(int(bw / (16 * s))):
        if i % 2 == 0:
            fill_rect(arr, x + i * 16 * s, y + bh * 0.60, x + (i + 1) * 16 * s, y + bh * 0.76, (20, 20, 24), 0.85)
    # roof light
    fill_round(arr, x + bw * 0.40, y - cab_h - 22 * s, x + bw * 0.40 + 66 * s, y - cab_h - 4 * s, 6 * s, (255, 240, 190))
    blend_mask(arr, text_mask("TAXI", "arialbd", 21 * s, 0, 0), x + bw * 0.40 + 9 * s, y - cab_h - 19 * s, (40, 30, 10), 0.95)
    if lights:
        add_radial(arr, x + 2, y + bh * 0.45, 190 * s, 110 * s, (255, 240, 200), 0.34, 1.8)
        add_radial(arr, x - 60 * s, y + bh * 0.5, 400 * s, 190 * s, (255, 230, 170), 0.09, 2.2)
        paint_disc(arr, x + 4, y + bh * 0.45, 10 * s, (255, 252, 230))
        add_radial(arr, x + bw - 4, y + bh * 0.45, 120 * s, 70 * s, (255, 60, 50), 0.42, 1.8)


def subway_train(arr, x, y, s=1.0, t=0.0, body=(196, 202, 212), stripe=(30, 90, 180)):
    """Side view of an NYC subway car; (x,y)=front-bottom-left."""
    lw = 520 * s
    lh = 150 * s
    fill_round(arr, x, y, x + lw, y + lh, 18 * s, body)
    fill_rect(arr, x + 8 * s, y + lh * 0.30, x + lw - 8 * s, y + lh * 0.52, (18, 24, 34), 0.95)
    for i in range(4):
        fill_round(arr, x + 40 * s + i * 118 * s, y + lh * 0.34, x + 120 * s + i * 118 * s, y + lh * 0.50, 6 * s, (12, 18, 28), 0.95)
    fill_rect(arr, x + 6 * s, y + lh * 0.74, x + lw - 6 * s, y + lh * 0.86, stripe)
    fill_rect(arr, x + 6 * s, y + lh * 0.86, x + lw - 6 * s, y + lh * 0.90, (240, 240, 245), 0.6)
    for wx in (x + 110 * s, x + lw - 110 * s):
        paint_disc(arr, wx, y + lh + 6 * s, 22 * s, (14, 14, 18))
    add_radial(arr, x + 10 * s, y + lh * 0.55, 160 * s, 90 * s, (255, 240, 200), 0.35, 1.8)


def sky_scraper_row(arr, seed, base_y, hmin, hmax, color, t=0.0, win=(255, 200, 120),
                     gain=0.85, x0=-60, x1=W + 60, wmin=60, wmax=130, win_p=0.45):
    from .gfx import skyline_data, draw_skyline, draw_windows
    blds, wins = skyline_data(seed, x0, x1, base_y, hmin, hmax, wmin, wmax, win_p)
    draw_skyline(arr, blds, color)
    draw_windows(arr, wins, t, gain, win)
    return blds, wins


def billboard_stack(arr, t, x0, x1, y0, y1, seed=5, density=0.55, glow=(1.0, 0.75, 0.45)):
    """Times-Square-ish stack of glowing ad panels."""
    rng = np.random.default_rng(seed)
    palette = [(255, 132, 44), (255, 44, 78), (34, 166, 214), (255, 224, 176),
               (168, 52, 190), (0, 128, 152)]
    y = y0
    while y < y1:
        h = rng.uniform(60, 150)
        x = x0 + rng.uniform(0, 60)
        while x < x1 - 40:
            w = min(rng.uniform(110, 300), x1 - x)
            c = palette[int(rng.integers(0, len(palette)))]
            k = rng.uniform(0.55, 1.0) * (0.82 + 0.18 * math.sin(t * rng.uniform(0.5, 3.0) + rng.uniform(0, 6)))
            bx0 = int(x); by0 = int(y); bx1 = int(x + w); by1 = int(y + h)
            if bx1 > bx0 and by1 > by0:
                ph = by1 - by0
                grad = np.linspace(0.55, 1.0, ph, dtype=np.float32)[:, None, None]
                arr[by0:by1, bx0:bx1] = arr[by0:by1, bx0:bx1] * 0.10 + np.array(c, np.float32) * (0.46 * k) * grad
                # fake content: bars / type
                nb = int(rng.integers(2, 5))
                for i in range(nb):
                    hh = rng.uniform(5, 16)
                    yy = by0 + rng.uniform(6, max(7, ph - hh - 4))
                    xx = bx0 + rng.uniform(4, max(5, (bx1 - bx0) * 0.4))
                    ww = rng.uniform(0.2, 0.6) * (bx1 - bx0)
                    arr[int(yy):int(yy + hh), int(xx):int(min(bx1 - 2, xx + ww))] = np.array((255, 255, 255), np.float32) * rng.uniform(0.35, 0.9)
            # bloom around the panel
            add_radial(arr, (bx0 + bx1) / 2, (by0 + by1) / 2, (bx1 - bx0) * 0.85, (by1 - by0) * 1.25, c, 0.26 * k, 1.35)
            x += w + rng.uniform(6, 20)
        y += h + rng.uniform(8, 22)
    return


def brownstones(arr, t, y_base, scale=1.0, x0=-40, x1=W + 40, warm=(255, 190, 120)):
    """Row of brownstone facades with stoops, windows and fire escapes."""
    rng = np.random.default_rng(21)
    x = x0
    while x < x1:
        w = rng.uniform(180, 260) * scale
        h = rng.uniform(300, 420) * scale
        top = y_base - h
        c = np.array((int(rng.integers(70, 105)), int(rng.integers(48, 66)), int(rng.integers(40, 54))), np.float32)
        arr[int(top):int(y_base), int(max(0, x)):int(min(W, x + w))] = c
        # cornice
        fill_rect(arr, x, top, x + w, top + 12 * scale, (44, 32, 28))
        # windows grid
        cols = max(2, int(w // (70 * scale)))
        rows = max(2, int(h // (95 * scale)))
        for r in range(rows):
            for cc in range(cols):
                wx = x + 22 * scale + cc * (w - 40 * scale) / cols
                wy = top + 50 * scale + r * (h - 70 * scale) / rows
                lit = rng.random() < 0.55
                wc = (255, 208, 130) if lit else (26, 30, 42)
                fill_rect(arr, wx, wy, wx + 34 * scale, wy + 52 * scale, wc, 0.92 if lit else 0.95)
                if lit:
                    add_radial(arr, wx + 17 * scale, wy + 26 * scale, 40 * scale, 34 * scale, warm, 0.16, 1.6)
        # stoop
        sx = x + w * 0.42
        for i in range(6):
            fill_rect(arr, sx + i * 10 * scale, y_base - (6 - i) * 14 * scale, sx + w * 0.30 + i * 10 * scale, y_base, (58, 44, 40))
        # fire escape
        fx = x + w * 0.10
        segs = []
        for lvl in range(3):
            yy = top + 90 * scale + lvl * 110 * scale
            segs.append((fx, yy, fx + w * 0.34, yy))
            for k in range(5):
                xx = fx + k * w * 0.075
                segs.append((xx, yy, xx, yy + 26 * scale))
        draw_lines(arr, segs, (24, 22, 24), width=max(1, int(2 * scale)), alpha=0.85)
        x += w + rng.uniform(6, 20)


def clock_face(arr, cx, cy, r, t=0.0, brass=(198, 150, 74), face=(240, 234, 214)):
    """Grand-Central style opal glass clock face with brass bezel."""
    paint_disc(arr, cx, cy, r * 1.12, (40, 30, 18), (18, 14, 10))
    paint_disc(arr, cx, cy, r * 1.06, brass, (120, 86, 40))
    paint_disc(arr, cx, cy, r, face, (226, 216, 190))
    # minute ticks
    for i in range(60):
        a = i / 60 * math.tau
        r0 = r * (0.90 if i % 5 else 0.84)
        r1 = r * 0.96
        x0 = cx + math.cos(a) * r0; y0 = cy + math.sin(a) * r0
        x1 = cx + math.cos(a) * r1; y1 = cy + math.sin(a) * r1
        w = 2 if i % 5 else 4
        draw_lines(arr, [(x0, y0, x1, y1)], (30, 26, 20), width=w)
    # numerals
    for i in range(12):
        a = -math.pi / 2 + i / 12 * math.tau
        rr = r * 0.72
        blend_mask(arr, text_mask(str(i if i else 12), "arialbd", r * 0.16, 0, 0),
                   cx + math.cos(a) * rr - r * 0.06, cy + math.sin(a) * rr - r * 0.09, (28, 24, 18), 0.95)
    # hands ~ 7:10
    ah = r * 0.48
    am = r * 0.72
    ang_h = -math.pi / 2 + (7 + 10 / 60) / 12 * math.tau
    ang_m = -math.pi / 2 + 10 / 60 * math.tau
    draw_lines(arr, [(cx, cy, cx + math.cos(ang_h) * ah, cy + math.sin(ang_h) * ah)], (20, 18, 14), width=8)
    draw_lines(arr, [(cx, cy, cx + math.cos(ang_m) * am, cy + math.sin(ang_m) * am)], (20, 18, 14), width=5)
    paint_disc(arr, cx, cy, r * 0.05, (60, 44, 24))
    add_radial(arr, cx, cy, r * 1.3, r * 1.3, (255, 226, 160), 0.22, 1.5)


def eye(arr, cx, cy, rx, t=0.0, blink=0.0, skin=(214, 160, 138), iris=(88, 146, 168)):
    """Extreme close-up of an eye with the city reflected in the iris.
    blink: 0 = open, 1 = closed.
    """
    arr[:] = np.array(skin, np.float32) * 0.62
    # soft skin modelling
    for i in range(12):
        a = i / 12 * math.tau
        add_radial(arr, cx + math.cos(a) * rx * 0.95, cy + math.sin(a) * rx * 0.55,
                   rx * 0.55, rx * 0.45, (255, 214, 190), 0.055, 1.3)
    add_radial(arr, cx, cy - rx * 0.55, rx * 1.4, rx * 0.55, (60, 30, 26), 0.16, 1.4)
    add_radial(arr, cx, cy + rx * 0.62, rx * 1.5, rx * 0.55, (40, 20, 20), 0.22, 1.4)

    ry = rx * 0.50 * (1 - 0.97 * blink)
    n = 64
    up, lo = [], []
    for i in range(n + 1):
        u = i / n
        s = math.sin(math.pi * u)
        x = cx - rx + 2 * rx * u
        up.append((x, cy - ry * (s ** 0.75) * 1.05))
        lo.append((x, cy + ry * (s ** 0.95) * 0.80))
    poly = up + lo[::-1]
    m = Image.new("L", (int(rx * 2.4), int(ry * 4 + 40)), 0)
    ox = int(rx * 0.2); oy = int(ry * 1.6 + 20)
    ImageDraw.Draw(m).polygon([(p[0] - (cx - ox), p[1] - (cy - oy)) for p in poly], fill=255)
    mm = np.asarray(m, dtype=np.float32)[..., None] / 255.0
    bx = int(cx - ox); by = int(cy - oy)
    x0 = max(0, bx); y0 = max(0, by)
    x1 = min(W, bx + mm.shape[1]); y1 = min(H, by + mm.shape[0])
    if x1 > x0 and y1 > y0:
        sub = mm[y0 - by:y1 - by, x0 - bx:x1 - bx]
        dst = arr[y0:y1, x0:x1]
        dst[:] = dst * (1 - sub) + np.array((238, 234, 232), np.float32) * sub

    if ry > 6:
        ir = min(rx * 0.60, ry * 1.55)
        # iris
        paint_disc(arr, cx, cy, ir, iris, (26, 46, 58))
        # radial fibres
        for i in range(64):
            a = i / 64 * math.tau
            r0 = ir * 0.30; r1 = ir * 0.99
            c = (168, 214, 224) if i % 3 else (44, 96, 128)
            draw_lines(arr, [(cx + math.cos(a) * r0, cy + math.sin(a) * r0 * 0.95,
                             cx + math.cos(a) * r1, cy + math.sin(a) * r1 * 0.95)],
                       c, width=2, alpha=0.30, add=True)
        # limbal ring
        ring(arr, cx, cy, ir * 0.97, 4, (18, 34, 46), 0.85)
        # reflected skyline inside the iris
        rng = np.random.default_rng(9)
        for i in range(16):
            bw = ir * 0.105
            bh = ir * rng.uniform(0.14, 0.44)
            xx = cx - ir * 0.72 + i * bw * 1.02
            fill_rect(arr, xx, cy + ir * 0.62 - bh, xx + bw * 0.92, cy + ir * 0.66, (10, 16, 24), 0.92)
        for i in range(60):
            a = rng.uniform(0.10, 0.90) * math.pi
            rr = ir * rng.uniform(0.20, 0.92)
            x = cx + math.cos(a) * rr
            y = cy + math.sin(a) * rr * 0.92
            c = (255, 198, 120) if rng.random() < 0.7 else (150, 205, 255)
            add_radial(arr, x, y, 6, 6, c, rng.uniform(0.5, 0.95), 1.25)
        # pupil + catchlights
        paint_disc(arr, cx, cy, ir * 0.40, (6, 8, 12))
        add_radial(arr, cx - ir * 0.30, cy - ir * 0.34, ir * 0.42, ir * 0.42, (255, 255, 255), 0.50, 1.2)
        paint_disc(arr, cx - ir * 0.34, cy - ir * 0.40, ir * 0.14, (255, 255, 255), alpha=0.92)
        paint_disc(arr, cx + ir * 0.22, cy + ir * 0.30, ir * 0.06, (255, 255, 255), alpha=0.45)

    # upper lid shadow + lashes
    segs = []
    for i in range(46):
        u = i / 45.0
        s = math.sin(math.pi * u)
        x = cx - rx + 2 * rx * u
        ytop = cy - ry * (s ** 0.75) * 1.05
        segs.append((x, ytop + 8, x + 6, ytop - 34 * (0.35 + 0.65 * s) * (1 - 0.9 * blink)))
    draw_lines(arr, segs, (26, 18, 18), width=5, alpha=0.95)
    draw_lines(arr, [(p[0], p[1], p[0], p[1] + 16) for p in up[2:-2]], (46, 28, 26), width=4, alpha=0.5)
    # lower lid + lashes
    segs = []
    for i in range(40):
        u = i / 39.0
        s = math.sin(math.pi * u)
        x = cx - rx * 0.96 + 2 * rx * 0.96 * u
        yb = cy + ry * (s ** 0.95) * 0.80
        segs.append((x, yb - 3, x + 8, yb + 10 * (0.3 + 0.7 * s)))
    draw_lines(arr, segs, (120, 74, 62), width=4, alpha=0.55)
    add_radial(arr, cx, cy + ry * 0.9, rx * 0.8, ry * 0.5, (255, 200, 180), 0.10, 1.4)


@functools.lru_cache(maxsize=8)
def drone_points(text, fkey, size, n_max=520):
    m = text_mask(text, fkey, size, 0, 0)
    h, w = m.shape
    ys, xs = np.where(m > 0.5)
    if len(xs) > n_max:
        idx = np.random.default_rng(3).choice(len(xs), n_max, replace=False)
        xs = xs[idx]; ys = ys[idx]
    return xs.astype(np.float32), ys.astype(np.float32), w, h


def drone_show(arr, text, fkey, size, cx, cy, t, color=(200, 235, 255), alpha=1.0, jitter=1.2):
    xs, ys, w, h = drone_points(text, fkey, size)
    ox = cx - w / 2
    oy = cy - h / 2
    for i in range(len(xs)):
        jx = math.sin(t * 2.3 + i * 0.7) * jitter
        jy = math.cos(t * 1.9 + i * 1.1) * jitter
        x = ox + xs[i] + jx
        y = oy + ys[i] + jy
        a = alpha * (0.65 + 0.35 * math.sin(t * 4.0 + i * 0.9))
        add_radial(arr, x, y, 5, 5, color, 0.75 * a, 1.3)
        xi = int(x); yi = int(y)
        if 0 <= xi < W and 0 <= yi < H:
            arr[yi, xi] = arr[yi, xi] * (1 - a) + np.array(color, np.float32) * a


def person_silhouette(arr, cx, base_y, h, color=(10, 12, 18)):
    """Back view head+shoulders."""
    u = h / 420.0
    paint_disc(arr, cx, base_y - h * 0.80, 62 * u, color)
    fill_round(arr, cx - 190 * u, base_y - h * 0.62, cx + 190 * u, base_y, 90 * u, color)
    fill_rect(arr, cx - 44 * u, base_y - h * 0.70, cx + 44 * u, base_y - h * 0.55, color)


def glass_facade(arr, t, vp_x=W * 0.5, vp_y=H * 0.30, base=(40, 60, 92), gold=(255, 200, 120)):
    """Low-angle looking up a glass tower: converging mullions + gold reflections."""
    ys = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    g = np.array(base, np.float32) * (1 - ys) + np.array(gold, np.float32) * (ys ** 2.6) * 0.42
    arr[:] = arr * 0.25 + g * 0.75
    # gold sun reflection on the glass
    add_radial(arr, vp_x, vp_y, 420, 300, (255, 232, 180), 0.30, 1.3)
    # vertical mullions converging upward
    segs_v = []
    for i in range(-22, 23):
        x = vp_x + i * 240
        segs_v.append((x, H + 60, vp_x + (x - vp_x) * 0.06, vp_y + (H - vp_y) * 0.02))
    draw_lines(arr, segs_v, (12, 16, 26), width=5, alpha=0.85)
    # horizontal floor lines
    segs_h = []
    for k in range(26):
        u = (k / 25.0) ** 1.9
        yy = H + 40 - (H + 40 - vp_y) * u
        segs_h.append((0, yy, W, yy))
    draw_lines(arr, segs_h, (16, 20, 32), width=4, alpha=0.7)
    # lit floor bands climbing the tower
    for k in range(9):
        u = ((t * 0.16 + k * 0.11) % 1.0)
        yy = lerp(H, vp_y, u)
        draw_lines(arr, [(0, yy, W, yy)], (255, 214, 150), width=3, alpha=0.20 * (1 - u * 0.55))


def ferry(arr, x, y, s=1.0, t=0.0):
    bw = 520 * s
    bh = 120 * s
    col = (232, 120, 40)
    fill_round(arr, x, y, x + bw, y + bh, 14 * s, (222, 226, 232))
    fill_rect(arr, x, y + bh * 0.55, x + bw, y + bh, col)
    fill_round(arr, x + bw * 0.18, y - 70 * s, x + bw * 0.82, y + 8 * s, 10 * s, (226, 230, 236))
    fill_rect(arr, x + bw * 0.18, y - 30 * s, x + bw * 0.82, y - 4 * s, (60, 120, 190))
    for i in range(9):
        wx = x + bw * 0.06 + i * bw * 0.10
        fill_rect(arr, wx, y + bh * 0.12, wx + bw * 0.055, y + bh * 0.42, (255, 226, 160))
        add_radial(arr, wx + bw * 0.028, y + bh * 0.27, 26 * s, 20 * s, (255, 210, 140), 0.35, 1.5)
    fill_rect(arr, x + bw * 0.46, y - 120 * s, x + bw * 0.54, y - 66 * s, (200, 206, 214))
    add_radial(arr, x + bw * 0.5, y - 124 * s, 26 * s, 20 * s, (255, 240, 200), 0.8, 1.4)
    add_radial(arr, x + bw / 2, y + bh + 20 * s, bw * 0.55, 26 * s, (0, 0, 0), 0.5, 1.4)


def ring(arr, cx, cy, r, width, color, alpha=1.0):
    r = max(2.0, r)
    w = int(r * 2 + width * 2 + 4)
    m = Image.new("L", (w, w), 0)
    ImageDraw.Draw(m).ellipse([width + 2, width + 2, width + 2 + r * 2, width + 2 + r * 2],
                              outline=255, width=max(1, int(width)))
    mm = np.asarray(m, np.float32)[..., None] / 255.0 * alpha
    bx = int(cx - w / 2); by = int(cy - w / 2)
    x0 = max(0, bx); y0 = max(0, by)
    x1 = min(W, bx + w); y1 = min(H, by + w)
    if x1 <= x0 or y1 <= y0:
        return
    sub = mm[y0 - by:y1 - by, x0 - bx:x1 - bx]
    dst = arr[y0:y1, x0:x1]
    dst[:] = dst * (1 - sub) + np.array(color, np.float32) * sub


def tile_wall(arr, size=76, base=(44, 50, 64), line=(24, 28, 38), seed=4, gain=1.0):
    ny = H // size + 2
    nx = W // size + 2
    shade = np.random.default_rng(seed).uniform(0.82, 1.10, (ny, nx)).astype(np.float32)
    for iy in range(ny):
        for ix in range(nx):
            x0 = ix * size; y0 = iy * size
            k = shade[iy, ix] * gain
            sub = arr[y0:y0 + size, x0:x0 + size]
            sub *= (0.55 + 0.45 * k)
    segs = []
    for iy in range(ny + 1):
        segs.append((0, iy * size, W, iy * size))
    for ix in range(nx + 1):
        segs.append((ix * size, 0, ix * size, H))
    draw_lines(arr, segs, line, width=2, alpha=0.75)
