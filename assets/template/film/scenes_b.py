# -*- coding: utf-8 -*-
"""Shots 10-19 of the New York short."""
import math
import numpy as np
from PIL import Image, ImageDraw
from .gfx import (W, H, vgrad, add_radial, paint_disc, fill_rect, fill_round, draw_lines,
                  blend_mask, blend_text, glow_text, text_mask, draw_rain, bokeh_data,
                  draw_bokeh, skyline_data, draw_skyline, draw_windows, smooth, ease_out,
                  lerp, fg_bokeh, fg_blur)
from .cine import atmos, base_glow, sky_clouds, spotlight
from .parts import (taxi, subway_train, suspension_bridge, water, brownstones,
                    billboard_stack, person_silhouette, brooklyn_bridge, ring)


def _steam(a, t, cx, cy, n=7, color=(235, 240, 250), seed=5):
    rng = np.random.default_rng(seed)
    for i in range(n):
        ph = rng.uniform(0, 6)
        sp = rng.uniform(0.25, 0.6)
        u = (t * sp + ph) % 1.0
        x = cx + math.sin(u * 6 + ph) * 40 * u + rng.uniform(-30, 30)
        y = cy - u * 260
        r = 18 + u * 70
        add_radial(a, x, y, r, r * 1.2, color, 0.10 * (1 - u), 1.4)


# ---------------------------------------------------------------- shot 10
def s10(t, d, fi):
    """86 floors up, looking straight down a street canyon."""
    a = vgrad([(0, (5, 7, 18)), (0.42, (12, 16, 34)), (0.72, (26, 26, 44)), (1, (8, 10, 18))])
    cx, vy = W * 0.5, H * 0.50
    sky_clouds(a, seed=9, y0=0, y1=int(H * 0.46), color=(64, 72, 108), alpha=0.07)

    # sky + the glow of the city at the end of the street
    add_radial(a, cx, vy - 40, 620, 300, (255, 150, 84), 0.22)
    add_radial(a, cx, vy, 260, 120, (255, 186, 120), 0.40)

    # ---- side walls, built as depth slices (correct one-point perspective)
    NS = 34
    for side in (-1, 1):
        for i in range(NS):
            u = i / (NS - 1)                     # 0 near .. 1 far
            s = 1.0 / (1.0 + 3.4 * u)
            x_in = cx + side * (W * 0.60) * s
            x_out = cx + side * (W * 0.60) * (1.0 / (1.0 + 3.4 * max(0.0, u - 1.0 / (NS - 1))))
            x0, x1 = (min(x_in, x_out), max(x_in, x_out))
            top = vy - (vy + 90) * s
            bot = vy + (H - vy + 90) * s
            shade = 0.42 + 0.30 * (1.0 - u)        # near walls catch more light
            col = (int(22 * shade + 4), int(26 * shade + 5), int(44 * shade + 8))
            if x1 - x0 > 1.5:
                fill_rect(a, x0, top, x1, bot, col)
            # windows: fixed world size, so they shrink with depth
            rows = max(3, int(13 * s) + 4)
            ncol = max(1, int((x1 - x0) / max(4.0, 30 * s)))
            for j in range(rows):
                v = (j + 0.5) / rows
                yy = lerp(bot, top, v)
                hh = max(2.0, 16 * s)
                ww = max(2.0, 24 * s)
                for c in range(ncol):
                    rng = np.random.default_rng(1000 + i * 37 + j * 11 + c * 5 + (0 if side < 0 else 7))
                    if rng.random() < 0.52:
                        xx = x0 + (c + 0.5) * (x1 - x0) / ncol - ww * 0.5
                        c2 = (255, 196, 128) if rng.random() < 0.8 else (168, 198, 255)
                        fill_rect(a, xx, yy, xx + ww, yy + hh, c2, 0.55 * (1.0 - u * 0.45))
            # edge highlight where the wall meets the sky
            draw_lines(a, [(x_in, top, x_in, bot)], (90, 110, 150), width=1, alpha=0.25)

    # ---- the street, a wedge running to the vanishing point
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([(cx - 300, vy + 26), (cx + 300, vy + 26),
                               (W + 260, H + 40), (-260, H + 40)], fill=255)
    mm = np.asarray(m, np.float32)[..., None] / 255.0
    a[:] = a * (1 - mm) + np.array((14, 16, 25), np.float32) * mm

    # asphalt sheen + warm light spilling from the windows above
    add_radial(a, cx, H * 0.98, 900, 260, (255, 170, 100), 0.13, 1.5)
    add_radial(a, cx, vy + 30, 260, 90, (255, 190, 130), 0.24, 1.4)

    # wet asphalt: mirror the canyon into the street and let it smear
    from PIL import ImageFilter
    y0 = int(H * 0.12)
    ref = Image.fromarray(np.clip(a[y0:int(vy)], 0, 255).astype(np.uint8))
    ref = ref.transpose(Image.FLIP_TOP_BOTTOM).resize((W, H), Image.BILINEAR)
    ref = ref.filter(ImageFilter.GaussianBlur(9))
    ra = np.asarray(ref, np.float32)
    fall = np.linspace(1.0, 0.35, H, dtype=np.float32)[:, None, None]
    a[:] = a * (1 - mm * 0.22 * fall) + ra * (mm * 0.22 * fall)

    # lane markings running to the vanishing point
    for k in range(-2, 3):
        if k == 0:
            continue
        draw_lines(a, [(cx + k * 46, vy + 34, cx + k * 420, H + 20)], (226, 224, 210),
                   width=3, alpha=0.09)
    # crosswalk
    for k in range(9):
        x = cx - 190 + k * 46
        fill_rect(a, x, H * 0.90, x + 26, H * 0.945, (222, 220, 208), 0.16)

    # ---- traffic: cabs crawling away from us, headlights streaming
    rng = np.random.default_rng(33)
    for i in range(16):
        lane = rng.choice([-1, 1])
        u0 = rng.uniform(0, 1)
        u = (u0 + t * rng.uniform(0.10, 0.22)) % 1.0
        s = 0.06 + u * 0.94
        x = cx + lane * (40 + 300 * s) * rng.uniform(0.55, 0.95)
        y = lerp(vy + 40, H * 0.97, s ** 1.4)
        cw2 = 5 + 30 * s
        chh = 4 + 15 * s
        if rng.random() < 0.62:
            fill_rect(a, x, y, x + cw2, y + chh, (255, 186, 22), 0.95)
            add_radial(a, x + cw2 * 0.5, y + chh * 0.5, cw2 * 1.6, chh * 1.8,
                       (255, 210, 140), 0.30 * s + 0.10, 1.4)
        else:
            fill_rect(a, x, y, x + cw2, y + chh, (16, 18, 26), 0.95)
            add_radial(a, x + cw2 * 0.5, y, cw2 * 1.2, chh * 1.3, (255, 240, 200), 0.26 * s, 1.5)

    # ---- observation-deck railing, thrown out of focus
    def rail(L):
        draw_lines(L, [(-40, H * 0.80, W + 40, H * 0.80)], (12, 14, 22), width=26)
        for x in range(-20, W + 60, 96):
            draw_lines(L, [(x, H * 0.80, x + 10, H + 20)], (10, 12, 20), width=22)
    fg_blur(a, rail, radius=9, dark=0.75)
    fg_bokeh(a, t, n=6, rmin=36, rmax=80, color=(255, 190, 130), gain=0.22,
             speed=40, seed=13, ymin=0.62, ymax=0.95)
    atmos(a, y=0.50, height=0.16, color=(60, 62, 92), strength=0.22)
    return a


# ---------------------------------------------------------------- shot 11
def s11(t, d, fi):
    """Inside a subway car, lights flickering, city streaking past."""
    sway = math.sin(t * 1.6) * 5
    a = vgrad([(0, (30, 32, 38)), (0.30, (52, 54, 60)), (0.62, (40, 42, 50)), (1, (18, 20, 26))])
    # ceiling light strips
    for (x0, x1) in ((W * 0.18, W * 0.46), (W * 0.54, W * 0.82)):
        fl = 0.82 + 0.18 * math.sin(t * 22) if (t % 1.9) < 0.12 else 1.0
        fill_rect(a, x0, 40, x1, 62, (245, 248, 255), 0.95 * fl)
        add_radial(a, (x0 + x1) / 2, 90, 520, 260, (210, 225, 255), 0.30 * fl, 1.5)
    # window band with streaking lights
    fill_rect(a, W * 0.04, H * 0.30, W * 0.96, H * 0.56, (12, 16, 26))
    rng = np.random.default_rng(37)
    for i in range(70):
        y = H * 0.31 + rng.uniform(0, H * 0.24)
        x = rng.uniform(-200, W)
        sp = rng.uniform(600, 1400)
        xx = (x + t * sp) % (W + 400) - 200
        ln = rng.uniform(60, 240)
        c = (255, 200, 120) if rng.random() < 0.6 else (140, 190, 255)
        a[int(y):int(y + 2), int(max(0, xx)):int(min(W, xx + ln))] += np.array(c, np.float32) * rng.uniform(0.15, 0.45)
    # window frame mullions
    for x in (W * 0.04, W * 0.36, W * 0.64, W * 0.96):
        fill_rect(a, x - 8, H * 0.28, x + 8, H * 0.58, (36, 38, 44))
    # seats
    fill_round(a, W * 0.06, H * 0.60, W * 0.94, H * 0.72, 16, (168, 74, 40))
    fill_rect(a, W * 0.06, H * 0.715, W * 0.94, H * 0.735, (120, 52, 30))
    # poles
    for x in (W * 0.22, W * 0.50, W * 0.78):
        fill_rect(a, x - 7, H * 0.10, x + 7, H * 0.62, (176, 180, 188))
        add_radial(a, x, H * 0.35, 40, 260, (220, 230, 255), 0.10, 1.4)
    fill_rect(a, W * 0.04, H * 0.135, W * 0.96, H * 0.155, (176, 180, 188))
    # straps
    for i in range(9):
        x = W * 0.10 + i * W * 0.10
        sw = math.sin(t * 2.2 + i) * 8
        draw_lines(a, [(x, H * 0.155, x + sw, H * 0.255)], (200, 204, 212), width=3)
        fill_round(a, x + sw - 16, H * 0.25, x + sw + 16, H * 0.29, 8, (198, 60, 54))
    # passengers
    for i, (px, ph) in enumerate(((0.18, 1.0), (0.34, 0.92), (0.62, 1.05), (0.84, 0.95))):
        cx = W * px + math.sin(t * 1.6 + i) * 4
        person_silhouette(a, cx, H * 0.74, 250 * ph, (14, 16, 22))
    fill_rect(a, 0, H * 0.74, W, H, (24, 26, 32))
    add_radial(a, W * 0.5, H * 0.9, 1000, 200, (255, 190, 120), 0.05)
    # the car is a dark box with one cold strip of light down the middle
    spotlight(a, W * 0.5, H * 0.42, W * 0.62, H * 0.52, inner=1.0, outer=0.42, power=1.6)
    return a


# ---------------------------------------------------------------- shot 12
def s12(t, d, fi):
    """The 7 train on its elevated curve — bass through the feet."""
    a = vgrad([(0, (18, 22, 44)), (0.55, (60, 44, 76)), (1, (22, 20, 34))])
    draw_bokeh(a, bokeh_data(15, 120, 0, W, 300, 900, 6, 26), t, 0.3, 0.5)
    # distant skyline
    blds, wins = skyline_data(61, -60, W + 60, 900, 140, 380, 60, 130, 0.35)
    draw_skyline(a, blds, (18, 18, 32))
    draw_windows(a, wins, t, 0.55, (255, 200, 130))
    # elevated structure: deck + riveted columns + cross braces
    fill_rect(a, 0, H * 0.655, W, H * 0.70, (26, 26, 38))
    fill_rect(a, 0, H * 0.655, W, H * 0.668, (48, 48, 64))
    for x in range(-20, W + 40, 150):
        fill_rect(a, x, H * 0.70, x + 26, H, (20, 20, 30))
        fill_rect(a, x + 60, H * 0.70, x + 76, H * 0.92, (26, 26, 38))
        # cross brace
        draw_lines(a, [(x + 26, H * 0.72, x + 76, H * 0.90), (x + 76, H * 0.72, x + 26, H * 0.90)],
                   (34, 34, 48), width=6, alpha=0.9)
        # rivets
        for k in range(6):
            add_radial(a, x + 13, H * 0.70 + k * 40, 4, 4, (70, 70, 90), 0.5, 1.2)
    # street lamps under the el
    for x in range(60, W + 40, 220):
        add_radial(a, x, H * 0.94, 60, 26, (255, 200, 130), 0.30, 1.4)
    # train crossing
    subway_train(a, W * 0.08 + t * 10, H * 0.42, 1.5, t)   # steady one-way pass
    # motion streaks
    for i in range(24):
        y = H * 0.48 + (i % 5) * 22
        x = (i * 173 + t * 700) % (W + 300) - 150
        draw_lines(a, [(x, y, x + 260, y)], (220, 235, 255), width=3, alpha=0.07)
    # bass rings rising from the street
    for k in range(5):
        u = ((t * 0.9 + k * 0.2) % 1.0)
        r = 120 + u * 720
        ring(a, W * 0.5, H * 0.98, r, 6, (255, 120, 90), alpha=0.30 * (1 - u))
    add_radial(a, W * 0.5, H * 0.98, 700, 200, (255, 90, 70), 0.16)
    return a


# ---------------------------------------------------------------- shot 13
def s13(t, d, fi):
    """Pizza cheese pull — physically coherent hand-lift choreography."""
    a = vgrad([(0, (26, 16, 14)), (0.6, (44, 26, 20)), (1, (20, 12, 12))])
    add_radial(a, W * 0.5, H * 0.42, 760, 520, (255, 170, 90), 0.28)
    # table
    fill_rect(a, 0, H * 0.78, W, H, (34, 20, 16))
    # pizza on the plate
    cx, cy = W * 0.5, H * 0.80
    paint_disc(a, cx, cy, 330, (238, 232, 222), (200, 190, 178))
    paint_disc(a, cx, cy, 300, (206, 140, 62), (150, 92, 40))
    rng = np.random.default_rng(41)
    for i in range(90):
        ang = rng.uniform(0, math.tau); rr = rng.uniform(0, 260)
        x = cx + math.cos(ang) * rr; y = cy + math.sin(ang) * rr * 0.42
        paint_disc(a, x, y, rng.uniform(6, 16), (196, 60, 48), (140, 40, 34))
    for i in range(26):
        ang = rng.uniform(0, math.tau); rr = rng.uniform(0, 240)
        paint_disc(a, cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 0.42, rng.uniform(5, 10), (60, 120, 50))

    # ---- lift choreography: anticipate -> ease in/out -> hover creep (no oscillation)
    u = min(1.0, max(0.0, (t - 0.30) / 1.25))
    e = smooth(u)
    anticipate = -6.0 * math.sin(min(1.0, t / 0.30) * math.pi) if t < 0.30 else 0.0
    hover = min(10.0, max(0.0, t - 1.55) * 7.0)          # keeps rising almost imperceptibly
    lift_px = e * 300.0 + hover + anticipate
    tip_y = (cy - 40) - lift_px
    tip_x = cx + e * 26.0                                 # one-direction hand drift only
    rot = math.radians(-4.0) * e                          # slice tips slightly as it leaves
    sc = 1.0 + 0.05 * e                                   # comes a little toward the lens

    top_w = 300 * sc
    lx0, ly0 = cx - top_w / 2, tip_y - 250 * sc
    rx0, ry0 = cx + top_w / 2, tip_y - 250 * sc
    # rotate the two crust corners about the tip
    def rotp(px, py):
        dx, dy = px - tip_x, py - tip_y
        return (tip_x + dx * math.cos(rot) - dy * math.sin(rot),
                tip_y + dx * math.sin(rot) + dy * math.cos(rot))
    L = rotp(lx0 + (tip_x - cx), ly0)
    R = rotp(rx0 + (tip_x - cx), ry0)
    T = (tip_x, tip_y)

    # slice body
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([L, R, T], fill=255)
    mm = np.asarray(m, np.float32)[..., None] / 255.0
    a[:] = a * (1 - mm) + np.array((226, 158, 74), np.float32) * mm
    # crust: thick rounded bar between the two corners + a lighter top edge
    draw_lines(a, [(L[0], L[1], R[0], R[1])], (182, 116, 52), width=int(46 * sc))
    draw_lines(a, [(L[0], L[1] - 14 * sc, R[0], R[1] - 14 * sc)], (214, 152, 84), width=int(10 * sc), alpha=0.8)
    # toppings: barycentric between tip and crust edge so they ride the rotation
    for i in range(7):
        f = 0.12 + 0.76 * (i / 6)
        ex = L[0] + (R[0] - L[0]) * f
        ey = L[1] + (R[1] - L[1]) * f
        wtip = 0.42 + 0.10 * math.sin(i * 1.7)
        px = ex + (T[0] - ex) * wtip
        py = ey + (T[1] - ey) * wtip
        paint_disc(a, px, py, 24 * sc, (196, 60, 46))

    # ---- cheese strands: tops anchored along the two cut edges of the slice,
    #      bottoms fanned out on the pie. Stretch thins them, gravity bows them.
    stretch = min(1.0, lift_px / 310.0)
    for i in range(14):
        g = 0.12 + 0.76 * ((i // 2) / 6)
        corner = L if (i % 2) else R
        tx = T[0] + (corner[0] - T[0]) * g
        ty = T[1] + (corner[1] - T[1]) * g + 4
        f = i / 13
        # bottom: fixed on the pizza surface, wider fan than the slice
        bx = cx - 240 + f * 480
        by = cy - 60 + math.sin(f * 6) * 20
        # quadratic bezier with a gravity sag proportional to strand length
        ln = math.hypot(bx - tx, by - ty)
        sag = 6 + ln * 0.055
        mx = (tx + bx) * 0.5
        my = (ty + by) * 0.5 + sag
        pts = []
        for k in range(15):
            v = k / 14
            x = (1 - v) ** 2 * tx + 2 * (1 - v) * v * mx + v * v * bx
            y = (1 - v) ** 2 * ty + 2 * (1 - v) * v * my + v * v * by
            pts.append((x, y))
        segs = [(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1]) for k in range(14)]
        wdt = max(1.6, 5.0 * (1.0 - 0.55 * stretch))
        draw_lines(a, segs, (255, 236, 178), width=int(round(wdt)), alpha=0.74)
        draw_lines(a, segs, (255, 206, 120), width=int(round(wdt * 1.9)), alpha=0.20)

    _steam(a, t, cx, tip_y - 240, 10, (245, 240, 235), 8)
    add_radial(a, cx, tip_y - 140, 480, 300, (255, 210, 150), 0.16)
    # one practical lamp over the pie, everything else falls into shadow
    spotlight(a, cx, H * 0.62, W * 0.46, H * 0.52, inner=1.0, outer=0.16, power=1.35)
    return a


# ---------------------------------------------------------------- shot 14
def s14(t, d, fi):
    """Rain on the window, city bokeh behind the glass."""
    a = vgrad([(0, (10, 16, 30)), (1, (18, 24, 40))])
    draw_bokeh(a, bokeh_data(19, 90, -60, W + 60, -40, H + 40, 40, 150), t, 0.25, 0.9)
    add_radial(a, W * 0.30, H * 0.40, 520, 400, (255, 170, 80), 0.26)
    add_radial(a, W * 0.72, H * 0.62, 460, 360, (90, 150, 255), 0.22)
    # droplets
    rng = np.random.default_rng(43)
    for i in range(120):
        x = rng.uniform(0, W); y = rng.uniform(0, H)
        r = rng.uniform(5, 30)
        run = rng.uniform(0, 1)
        if run < 0.20:
            yy = (y + t * rng.uniform(140, 360)) % (H + 100) - 50
            draw_lines(a, [(x, y, x, yy)], (200, 220, 255), width=max(2, int(r * 0.55)), alpha=0.12)
            draw_lines(a, [(x, y, x, yy)], (255, 230, 190), width=max(1, int(r * 0.2)), alpha=0.10)
        paint_disc(a, x, y, r, (70, 100, 150), (30, 50, 90), alpha=0.45)
        paint_disc(a, x - r * 0.3, y - r * 0.3, r * 0.35, (235, 245, 255), alpha=0.50)
        add_radial(a, x, y + r * 0.6, r * 1.4, r * 0.6, (255, 220, 170), 0.10, 1.3)
    # cool glass tint
    a[:] = a * np.array((0.86, 0.92, 1.06), np.float32) + np.array((4, 8, 18), np.float32)
    return a


# ---------------------------------------------------------------- shot 15
def s15(t, d, fi):
    """Rain-night bodega on the corner."""
    a = vgrad([(0, (8, 10, 18)), (0.55, (16, 20, 32)), (1, (10, 12, 20))])
    # buildings
    fill_rect(a, 0, 0, W, H * 0.62, (14, 16, 26))
    blds, wins = skyline_data(71, -60, W + 60, H * 0.62, 180, 420, 90, 180, 0.30)
    draw_skyline(a, blds, (12, 14, 22))
    draw_windows(a, wins, t, 0.4, (255, 200, 130))
    # shop body
    sx0, sx1 = W * 0.18, W * 0.82
    fill_rect(a, sx0, H * 0.34, sx1, H * 0.80, (30, 26, 30))
    # warm windows
    for i in range(4):
        wx = sx0 + 40 + i * (sx1 - sx0 - 80) / 4
        ww = (sx1 - sx0 - 80) / 4 - 30
        y0w, y1w = int(H * 0.42), int(H * 0.70)
        sub = a[y0w:y1w, int(wx):int(wx + ww)]
        grad = np.linspace(0.92, 1.0, sub.shape[0], dtype=np.float32)[:, None, None]
        sub[:] = sub * 0.12 + np.array((255, 200, 128), np.float32) * grad
        add_radial(a, wx + ww / 2, H * 0.56, 300, 220, (255, 190, 110), 0.32, 1.4)
    # shelves silhouettes
    for i in range(3):
        fill_rect(a, sx0 + 60, H * 0.47 + i * 60, sx1 - 60, H * 0.485 + i * 60, (74, 44, 28), 0.60)
    # door
    fill_rect(a, W * 0.44, H * 0.46, W * 0.56, H * 0.715, (36, 28, 26), 0.95)
    fill_rect(a, W * 0.445, H * 0.47, W * 0.555, H * 0.60, (255, 214, 160), 0.55)
    draw_lines(a, [(W * 0.5, H * 0.47, W * 0.5, H * 0.715)], (20, 16, 16), width=4, alpha=0.9)
    # awning
    for i in range(12):
        c = (190, 40, 46) if i % 2 == 0 else (232, 228, 220)
        fill_rect(a, sx0 - 30 + i * (sx1 - sx0 + 60) / 12, H * 0.335,
                  sx0 - 30 + (i + 1) * (sx1 - sx0 + 60) / 12, H * 0.40, c)
    fill_rect(a, sx0 - 40, H * 0.40, sx1 + 40, H * 0.415, (24, 20, 22))
    # neon sign
    glow_text(a, "OPEN 24H", "ariblk", 74, W * 0.5, H * 0.245, (255, 90, 80),
              (255, 40, 40), alpha=0.85 + 0.15 * math.sin(t * 3), tracking=6, anchor="ct")
    glow_text(a, "DELI · GROCERY", "segoeuib", 34, W * 0.5, H * 0.30, (140, 220, 255),
              (40, 140, 255), alpha=0.9, tracking=6, anchor="ct")
    # sidewalk + puddles
    fill_rect(a, 0, H * 0.80, W, H, (16, 18, 26))
    for (px, c, s) in ((0.36, (255, 180, 110), 0.30), (0.66, (255, 60, 50), 0.16)):
        add_radial(a, px * W, H * 0.90, 300, 60, c, s, 1.5)
    # cat
    catx, caty = W * 0.86, H * 0.80
    paint_disc(a, catx, caty - 26, 20, (10, 10, 14))
    fill_round(a, catx - 40, caty - 34, catx + 26, caty, 18, (10, 10, 14))
    for s in (-1, 1):
        m = Image.new("L", (40, 40), 0)
        ImageDraw.Draw(m).polygon([(20 + s * 12, 6), (20 + s * 4, 30), (20 + s * 20, 30)], fill=255)
    draw_rain(a, t, seed=13, n=320, slant=-0.20, color=(180, 205, 255), intensity=1.0)
    add_radial(a, W * 0.5, H * 0.86, 900, 160, (255, 180, 120), 0.08)
    return a


# ---------------------------------------------------------------- shot 16
def s16(t, d, fi):
    """Brownstone block in Brooklyn, walking toward the bridge."""
    a = vgrad([(0, (30, 22, 58)), (0.35, (110, 52, 84)), (0.55, (222, 110, 72)), (1, (60, 34, 44))])
    add_radial(a, W * 0.5, H * 0.50, 700, 240, (255, 170, 90), 0.30)
    # far bridge
    brooklyn_bridge(a, W * 0.5, H * 0.50, 150, 520, (28, 20, 34), t)
    # street in perspective
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([(W * 0.5 - 110, H * 0.52), (W * 0.5 + 110, H * 0.52),
                               (W + 200, H), (-200, H)], fill=255)
    mm = np.asarray(m, np.float32)[..., None] / 255.0
    a[:] = a * (1 - mm) + np.array((44, 34, 40), np.float32) * mm
    # cobblestones
    for k in range(16):
        u = k / 15
        y = lerp(H * 0.54, H, u ** 1.7)
        half = lerp(120, W * 0.75, u ** 1.7)
        draw_lines(a, [(W * 0.5 - half, y, W * 0.5 + half, y)], (70, 56, 62), width=max(1, int(4 * u)), alpha=0.5)
    # brownstones on both sides
    for side in (-1, 1):
        for k in range(4):
            u = k / 3.0
            x_out = W * 0.5 + side * lerp(150, 1100, u)
            wdt = lerp(120, 620, u)
            hgt = lerp(300, 780, u)
            top = H * 0.52 - hgt * 0.55
            col = (int(58 + 20 * u), int(40 + 14 * u), int(34 + 10 * u))
            x0 = min(x_out, x_out + side * wdt); x1 = max(x_out, x_out + side * wdt)
            fill_rect(a, x0, top, x1, H * 0.56, col)
            rng = np.random.default_rng(81 + k * 3 + side)
            for i in range(int(30 * (0.4 + u))):
                wx = rng.uniform(x0 + 10, max(x0 + 12, x1 - 30))
                wy = rng.uniform(top + 30, H * 0.50)
                lit = rng.random() < 0.5
                fill_rect(a, wx, wy, wx + lerp(10, 40, u), wy + lerp(14, 52, u),
                          (255, 200, 130) if lit else (24, 22, 30), 0.9)
            # stoop
            fill_rect(a, x0 + 10, H * 0.50, x0 + 10 + lerp(40, 200, u), H * 0.56, (48, 36, 34))
    # string lights overhead
    for j in range(2):
        y0 = H * (0.10 + 0.06 * j)
        pts = []
        for k in range(30):
            u = k / 29
            pts.append((u * W, y0 + math.sin(u * math.pi) * 90))
        draw_lines(a, [(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1]) for k in range(29)],
                   (30, 24, 30), width=2)
        for k in range(0, 30, 2):
            x, y = pts[k]
            add_radial(a, x, y + 6, 16, 16, (255, 210, 140), 0.55, 1.3)
    add_radial(a, W * 0.5, H * 0.60, 1100, 400, (255, 160, 90), 0.10)
    return a


# ---------------------------------------------------------------- shot 17
def s17(t, d, fi):
    """Red neon: 纽约."""
    a = vgrad([(0, (10, 8, 14)), (1, (24, 12, 18))])
    # brick wall
    rng = np.random.default_rng(91)
    for row in range(0, H, 42):
        for col in range(-60, W, 130):
            off = 65 if (row // 42) % 2 else 0
            k = rng.uniform(0.75, 1.05)
            fill_rect(a, col + off, row, col + off + 120, row + 34, (int(52 * k), int(30 * k), int(32 * k)), 0.55)
    add_radial(a, W * 0.5, H * 0.46, 900, 600, (255, 40, 40), 0.10)
    fl = 0.55 if (t % 2.4) < 0.10 else 1.0
    glow_text(a, "纽约", "msyhbd", 300, W * 0.5, H * 0.42, (255, 226, 226), (255, 30, 40),
              alpha=0.95 * fl, tracking=40, blur_radii=(48, 16), glow_gain=(0.55, 0.85), anchor="cc")
    glow_text(a, "N E W   Y O R K", "bahn", 52, W * 0.5, H * 0.66, (255, 190, 190), (255, 40, 50),
              alpha=0.85, tracking=8, anchor="ct")
    # hanging wires
    draw_lines(a, [(0, H * 0.10, W * 0.30, H * 0.16), (W, H * 0.08, W * 0.70, H * 0.15)], (20, 16, 20), width=3, alpha=0.8)
    return a


# ---------------------------------------------------------------- shot 18
def s18(t, d, fi):
    """"GO! 出发!" over the night bridge skyline."""
    a = vgrad([(0, (8, 10, 24)), (0.55, (26, 22, 50)), (1, (14, 12, 22))])
    blds, wins = skyline_data(101, -60, W + 60, H * 0.72, 200, 520, 70, 150, 0.35)
    draw_skyline(a, blds, (12, 14, 24))
    draw_windows(a, wins, t, 0.8, (255, 200, 130))
    suspension_bridge(a, W * 0.5, H * 0.78, 260, 760, (14, 14, 22), (255, 70, 60), t, trails=True)
    water(a, int(H * 0.80), top=(28, 22, 40), bot=(8, 8, 16), t=t, streaks=50, seed=12,
          glows=((0.5, (255, 90, 70), 0.25),))
    add_radial(a, W * 0.5, H * 0.40, 900, 500, (255, 120, 70), 0.14)
    k = smooth(min(1.0, t / 0.5))
    glow_text(a, "GO!", "impact", 400, W * 0.5, H * 0.32, (255, 255, 255), (255, 110, 50),
              alpha=k, tracking=10, blur_radii=(40, 14), glow_gain=(0.5, 0.8), anchor="cc")
    glow_text(a, "出发!", "xingkai", 210, W * 0.5, H * 0.605, (255, 236, 220), (255, 90, 40),
              alpha=k, tracking=10, blur_radii=(34, 12), anchor="cc")
    # speed streaks
    for i in range(30):
        y = (i * 61 + t * 300) % H
        x = (i * 233 + t * 500) % (W + 300) - 150
        draw_lines(a, [(x, y, x + 220, y)], (255, 210, 170), width=3, alpha=0.06)
    return a


# ---------------------------------------------------------------- shot 19
def s19(t, d, fi):
    """Long exposure on the bridge: red cables, white and red light trails."""
    a = vgrad([(0, (6, 8, 20)), (0.6, (18, 16, 36)), (1, (10, 10, 18))])
    add_radial(a, W * 0.5, H * 0.55, 1100, 380, (255, 90, 70), 0.16)
    suspension_bridge(a, W * 0.5, H * 0.56, 320, 900, (16, 14, 22), (255, 60, 50), t, trails=True)
    water(a, int(H * 0.60), top=(30, 18, 30), bot=(6, 6, 14), t=t, streaks=60, seed=14,
          glows=((0.5, (255, 70, 60), 0.30), (0.35, (255, 180, 120), 0.12)))
    # red glow on cables
    add_radial(a, W * 0.5, H * 0.35, 800, 300, (255, 40, 40), 0.10)
    return a
