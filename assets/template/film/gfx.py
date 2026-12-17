# -*- coding: utf-8 -*-
"""Core drawing toolkit for the code-rendered short film.
All scene drawing works on float32 numpy RGB canvases (H, W, 3), 0..255.
"""
import os
import math
import functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
FONT_DIR = r"C:\Windows\Fonts"
FONTS = {
    "impact": "impact.ttf",
    "ariblk": "ariblk.ttf",
    "arialbd": "arialbd.ttf",
    "segoeuib": "segoeuib.ttf",
    "bahn": "bahnschrift.ttf",
    "msyh": "msyh.ttc",
    "msyhbd": "msyhbd.ttc",
    "xingkai": "STXINGKA.TTF",
    "simhei": "simhei.ttf",
    "consolab": "consolab.ttf",
    "segoeui": "segoeui.ttf",
}


@functools.lru_cache(maxsize=512)
def font(key, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, FONTS[key]), int(size))


# ----------------------------------------------------------------------------
# gradients & basic fills
# ----------------------------------------------------------------------------
_GRAD_CACHE = {}


def vgrad(stops, w=W, h=H, copy=True):
    """Vertical multi-stop gradient -> float32 (h,w,3)."""
    key = (tuple((float(p), tuple(int(v) for v in c)) for p, c in stops), w, h)
    if key not in _GRAD_CACHE:
        ys = np.linspace(0.0, 1.0, h, dtype=np.float32)
        col = np.zeros((h, 3), np.float32)
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            m = (ys >= p0) & (ys <= p1)
            f = ((ys[m] - p0) / max(1e-6, p1 - p0))[:, None]
            col[m] = np.array(c0, np.float32) * (1 - f) + np.array(c1, np.float32) * f
        arr = np.repeat(col[:, None, :], w, axis=1).astype(np.float32)
        _GRAD_CACHE[key] = arr
    a = _GRAD_CACHE[key]
    return a.copy() if copy else a


def solid(color):
    a = np.zeros((H, W, 3), np.float32)
    a[:] = np.array(color, np.float32)
    return a


def fill_rect(arr, x0, y0, x1, y1, color, alpha=1.0):
    x0 = int(max(0, round(x0)))
    y0 = int(max(0, round(y0)))
    x1 = int(min(W, round(x1)))
    y1 = int(min(H, round(y1)))
    if x1 <= x0 or y1 <= y0:
        return
    sub = arr[y0:y1, x0:x1]
    col = np.array(color, np.float32)
    if alpha >= 1.0:
        sub[:] = col
    else:
        sub[:] = sub * (1 - alpha) + col * alpha


def add_radial(arr, cx, cy, rx, ry, color, strength=1.0, power=2.0):
    """Additive elliptical glow."""
    if rx <= 0 or ry <= 0 or strength <= 0:
        return
    x0 = int(max(0, math.floor(cx - rx)))
    x1 = int(min(W, math.ceil(cx + rx) + 1))
    y0 = int(max(0, math.floor(cy - ry)))
    y1 = int(min(H, math.ceil(cy + ry) + 1))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    m = np.clip(1 - d, 0, 1).astype(np.float32) ** power * strength
    arr[y0:y1, x0:x1] += m[..., None] * np.array(color, np.float32)


def paint_disc(arr, cx, cy, r, core, edge=None, alpha=1.0, aa=1.5):
    """Antialiased filled disc blended normally (not additive)."""
    if r <= 0:
        return
    x0 = int(max(0, math.floor(cx - r - 2)))
    x1 = int(min(W, math.ceil(cx + r + 2)))
    y0 = int(max(0, math.floor(cy - r - 2)))
    y1 = int(min(H, math.ceil(cy + r + 2)))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    m = np.clip((r - d) / aa, 0, 1) * alpha
    t = np.clip(d / max(1.0, r), 0, 1)[..., None]
    c0 = np.array(core, np.float32)
    if edge is None:
        col = c0
    else:
        col = c0 * (1 - t) + np.array(edge, np.float32) * t
    sub = arr[y0:y1, x0:x1]
    sub[:] = sub * (1 - m[..., None]) + col * m[..., None]


def blend_rgba(arr, layer_rgba, x=0, y=0):
    """Composite a PIL RGBA layer (any size) onto the numpy canvas."""
    la = np.asarray(layer_rgba, dtype=np.float32) / 255.0
    h, w = la.shape[:2]
    x0 = int(max(0, x)); y0 = int(max(0, y))
    x1 = int(min(W, x + w)); y1 = int(min(H, y + h))
    if x1 <= x0 or y1 <= y0:
        return
    sub = la[y0 - y:y1 - y, x0 - x:x1 - x]
    a = sub[..., 3:4]
    rgb = sub[..., :3] * 255.0
    dst = arr[y0:y1, x0:x1]
    dst[:] = dst * (1 - a) + rgb * a


# ----------------------------------------------------------------------------
# text masks
# ----------------------------------------------------------------------------
@functools.lru_cache(maxsize=512)
def text_mask(text, fkey, size, tracking=0, stroke=0):
    """Returns float32 alpha mask (h,w) 0..1, tight-cropped around the text."""
    f = font(fkey, size)
    if tracking == 0:
        bbox = f.getbbox(text, stroke_width=stroke)
        w = max(1, bbox[2] - bbox[0] + 4)
        h = max(1, bbox[3] - bbox[1] + 4)
        im = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(im)
        d.text((2 - bbox[0], 2 - bbox[1]), text, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
    else:
        # letter-spaced rendering (character by character)
        widths = [f.getlength(ch) for ch in text]
        total = sum(widths) + tracking * max(0, len(text) - 1)
        asc, desc = f.getmetrics()
        w = int(math.ceil(total)) + 8
        h = asc + desc + 8
        im = Image.new("L", (max(1, w), max(1, h)), 0)
        d = ImageDraw.Draw(im)
        xcur = 4.0
        for ch, cw in zip(text, widths):
            d.text((xcur, 4), ch, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
            xcur += cw + tracking
    return np.asarray(im, dtype=np.float32) / 255.0


def blend_mask(arr, m, x, y, color, alpha=1.0, add=False):
    """Blend a float mask (h,w) with solid color at top-left (x,y)."""
    if alpha <= 0:
        return
    h, w = m.shape
    x = int(round(x)); y = int(round(y))
    x0 = max(0, x); y0 = max(0, y)
    x1 = min(W, x + w); y1 = min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    mm = m[y0 - y:y1 - y, x0 - x:x1 - x, None]
    mm = mm * alpha
    sub = arr[y0:y1, x0:x1]
    col = np.array(color, np.float32)
    if add:
        sub += mm * col
    else:
        sub[:] = sub * (1 - mm) + col * mm


def blend_text(arr, text, fkey, size, x, y, color, alpha=1.0, anchor="lt", tracking=0, stroke=0,
               add=False, shadow=None):
    """Draw text. anchor in {'lt','ct','cb','cc'}; (x,y) is the anchor point.
    shadow: None or (dx, dy, alpha, blur?) - a simple offset dark shadow.
    """
    m = text_mask(text, fkey, size, tracking, stroke)
    h, w = m.shape
    if anchor == "ct":
        px = x - w / 2
    elif anchor == "cb":
        px = x - w / 2
        y = y - h
    elif anchor == "cc":
        px = x - w / 2
        y = y - h / 2
    elif anchor == "rt":
        px = x - w
    else:
        px = x
    if shadow is not None:
        dx, dy, sa = shadow
        blend_mask(arr, m, px + dx, y + dy, (0, 0, 0), alpha * sa)
    blend_mask(arr, m, px, y, color, alpha, add=add)
    return (px, y, w, h)


def glow_text(arr, text, fkey, size, cx, cy, color, glow_color, alpha=1.0, tracking=0, stroke=0,
              blur_radii=(26, 10), glow_gain=(0.55, 0.75), anchor="cc"):
    """Text with soft outer glow rendered via PIL blur. Returns bbox."""
    m = text_mask(text, fkey, size, tracking, stroke)
    h, w = m.shape
    if anchor == "cc":
        px = int(cx - w / 2); py = int(cy - h / 2)
    elif anchor == "ct":
        px = int(cx - w / 2); py = int(cy)
    else:
        px = int(cx); py = int(cy)
    # glow via PIL on padded canvas
    pad = 90
    cav = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    cav.paste(Image.fromarray((m * 255).astype(np.uint8)), (pad, pad))
    for rad, gain in zip(blur_radii, glow_gain):
        bl = np.asarray(cav.filter(ImageFilter.GaussianBlur(rad)), dtype=np.float32) / 255.0
        gx = px - pad; gy = py - pad
        hh, ww = bl.shape
        x0 = max(0, gx); y0 = max(0, gy); x1 = min(W, gx + ww); y1 = min(H, gy + hh)
        if x1 > x0 and y1 > y0:
            mm = bl[y0 - gy:y1 - gy, x0 - gx:x1 - gx, None] * gain * alpha
            arr[y0:y1, x0:x1] += mm * np.array(glow_color, np.float32)
    blend_mask(arr, m, px, py, color, alpha)
    return px, py, w, h


# ----------------------------------------------------------------------------
# camera / finishing
# ----------------------------------------------------------------------------
def apply_camera(img, zoom=1.0, cx=0.5, cy=0.5, angle=0.0, shake=(0.0, 0.0)):
    """img: PIL RGB. zoom>=1 crops into frame. angle in degrees."""
    if angle:
        img = img.rotate(angle, resample=Image.BICUBIC, center=(W / 2, H / 2))
    if zoom > 1.0001 or abs(cx - 0.5) > 1e-4 or abs(cy - 0.5) > 1e-4 or abs(shake[0]) > 1e-3 or abs(shake[1]) > 1e-3:
        w = W / zoom
        h = H / zoom
        fx = cx * W + shake[0]
        fy = cy * H + shake[1]
        x0 = min(max(0.0, fx - w / 2), W - w)
        y0 = min(max(0.0, fy - h / 2), H - h)
        img = img.crop((int(round(x0)), int(round(y0)), int(round(x0 + w)), int(round(y0 + h))))
        if img.size != (W, H):
            img = img.resize((W, H), Image.BICUBIC)
    return img


_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_d = np.sqrt(((_xx - W / 2) / (W * 0.66)) ** 2 + ((_yy - H / 2) / (H * 0.66)) ** 2)
_VIG = np.clip(1.0 - 0.40 * np.clip(_d, 0, 1.0) ** 2.1, 0, 1).astype(np.float32)[..., None]
_GRAIN = [np.random.default_rng(100 + i).normal(0.0, 3.0, (H, W, 1)).astype(np.float32) for i in range(4)]


def finish(arr, frame_idx=0, grain=1.0, vignette=True):
    """float canvas -> PIL RGB with vignette + film grain."""
    a = arr * _VIG if vignette else arr
    a = a + _GRAIN[frame_idx % 4] * grain
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def fade_black(img, a):
    """a in 0..1 (0 = black)."""
    if a >= 0.999:
        return img
    arr = np.asarray(img, dtype=np.float32) * a
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = min(1.0, max(0.0, x))
    return x ** 3


def lerp(a, b, x):
    return a + (b - a) * x


# ----------------------------------------------------------------------------
# captions (bilingual, bottom-centre like the reference)
# ----------------------------------------------------------------------------
def draw_caption(arr, en, cn, alpha):
    """Bilingual caption: bold white EN on top, smaller CN below, soft shadow."""
    if alpha <= 0:
        return
    # subtle bottom scrim so captions always read
    band = arr[H - 190:, :, :]
    grad = (np.linspace(0.0, 1.0, 190, dtype=np.float32) ** 1.6 * 0.42 * alpha)[:, None, None]
    band *= (1 - grad)
    en_size = 44
    cn_size = 32
    m_en = text_mask(en, "segoeuib", en_size, 1, 0)
    m_cn = text_mask(cn, "msyhbd", cn_size, 3, 0)
    he, we = m_en.shape
    hc, wc = m_cn.shape
    gap = 11
    y_cn = H - 60 - hc + 4
    y_en = y_cn - gap - he
    x_en = (W - we) / 2
    x_cn = (W - wc) / 2
    # soft shadow layers
    for dx, dy, sa in ((0, 4, 0.42), (2, 0, 0.22)):
        blend_mask(arr, m_en, x_en + dx, y_en + dy, (0, 0, 0), alpha * sa)
        blend_mask(arr, m_cn, x_cn + dx, y_cn + dy, (0, 0, 0), alpha * sa)
    blend_mask(arr, m_en, x_en, y_en, (255, 255, 255), alpha)
    blend_mask(arr, m_cn, x_cn, y_cn, (255, 255, 255), alpha)


# ----------------------------------------------------------------------------
# shared animated elements
# ----------------------------------------------------------------------------
@functools.lru_cache(maxsize=128)
def rain_data(seed, n):
    rng = np.random.default_rng(seed)
    return dict(
        x=rng.uniform(-80, W + 80, n).astype(np.float32),
        phase=rng.uniform(0, 1, n).astype(np.float32),
        speed=rng.uniform(1300, 2500, n).astype(np.float32),
        length=rng.uniform(26, 80, n).astype(np.float32),
        alpha=rng.uniform(0.10, 0.40, n).astype(np.float32),
    )


def draw_rain(arr, t, seed=1, n=300, slant=-0.18, color=(185, 210, 255), intensity=1.0, layer_alpha=1.0):
    """Draw slanted rain streaks onto the numpy canvas."""
    data = rain_data(seed, n)
    mask_im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask_im)
    xs = data["x"]
    ys = (data["phase"] * (H + 260) + data["speed"] * t) % (H + 260) - 130
    ln = data["length"]
    dxs = ln * slant
    dys = ln * math.sqrt(max(0.01, 1 - slant * slant))
    al = data["alpha"]
    for i in range(n):
        x = float(xs[i]); y = float(ys[i])
        d.line((x, y, x + float(dxs[i]), y + float(dys[i])), fill=int(min(255, 255 * al[i] * intensity * layer_alpha)), width=1)
    m = np.asarray(mask_im, dtype=np.float32) / 255.0
    arr[:] = arr * (1 - m[..., None] * 0.85) + np.array(color, np.float32) * (m[..., None] * 0.85)


@functools.lru_cache(maxsize=64)
def bokeh_data(seed, n, x0, x1, y0, y1, rmin, rmax):
    rng = np.random.default_rng(seed)
    cols = [(255, 170, 60), (255, 82, 70), (80, 200, 255), (255, 220, 140), (140, 120, 255), (255, 120, 170)]
    out = []
    for i in range(n):
        out.append((
            float(rng.uniform(x0, x1)), float(rng.uniform(y0, y1)),
            float(rng.uniform(rmin, rmax)),
            cols[int(rng.integers(0, len(cols)))],
            float(rng.uniform(0.06, 0.22)),
            float(rng.uniform(0, 6.28)),
        ))
    return out


def draw_bokeh(arr, data, t=0.0, flicker=0.15, gain=1.0):
    for (x, y, r, col, a, ph) in data:
        aa = a * gain * (1 - flicker + flicker * math.sin(t * 1.8 + ph))
        add_radial(arr, x, y, r, r, col, strength=aa, power=1.35)


@functools.lru_cache(maxsize=64)
def star_data(seed, n, ymax):
    rng = np.random.default_rng(seed)
    return dict(
        x=rng.uniform(0, W, n).astype(np.float32),
        y=rng.uniform(0, ymax, n).astype(np.float32),
        r=rng.uniform(0.7, 2.2, n).astype(np.float32),
        a=rng.uniform(0.25, 0.85, n).astype(np.float32),
        ph=rng.uniform(0, 6.28, n).astype(np.float32),
    )


def draw_stars(arr, seed, n=220, ymax=500, t=0.0):
    sd = star_data(seed, n, ymax)
    for i in range(n):
        y = int(sd["y"][i]); x = int(sd["x"][i])
        if 0 <= y < ymax and 0 <= x < W:
            a = sd["a"][i] * (0.65 + 0.35 * math.sin(t * 2.0 + sd["ph"][i]))
            r = sd["r"][i]
            sy = slice(max(0, y - int(r)), min(H, y + int(r) + 1))
            sx = slice(max(0, x - int(r)), min(W, x + int(r) + 1))
            arr[sy, sx] += a * 255.0 * 0.7 * np.array((1.0, 0.96, 0.86), np.float32)


@functools.lru_cache(maxsize=64)
def skyline_data(seed, x0, x1, base_y, hmin, hmax, wmin=46, wmax=110, win_p=0.42, gapmax=10):
    """Random block skyline -> list of buildings + windows.
    building: (x, top, w, h, lit)   lit = per-building brightness multiplier
    windows: list of (x, y, w, h, brightness, phase)
    """
    rng = np.random.default_rng(seed)
    blds = []
    wins = []
    x = x0
    while x < x1:
        w = int(rng.integers(wmin, wmax + 1))
        h = int(rng.integers(hmin, hmax + 1))
        top = int(base_y - h)
        # some buildings blaze, some are almost dark -> real city texture
        lit = float(rng.choice([0.18, 0.35, 0.6, 0.85, 1.0], p=[0.18, 0.22, 0.25, 0.22, 0.13]))
        blds.append((int(x), top, w, int(h), lit))
        # window grid (small + dense reads as distance)
        cw, ch, gx, gy = 4, 6, 4, 5
        cols = max(0, (w - 6) // (cw + gx))
        rows = max(0, (h - 8) // (ch + gy))
        ox = x + (w - (cols * (cw + gx) - gx)) // 2
        oy = top + 6
        for r in range(rows):
            for c in range(cols):
                if rng.random() < win_p:
                    wins.append((ox + c * (cw + gx), oy + r * (ch + gy), cw, ch,
                                 float(rng.uniform(0.25, 1.0)) * lit, float(rng.uniform(0, 6.28))))
        x += w + int(rng.integers(0, gapmax + 1))
    return tuple(blds), tuple(wins)


def draw_skyline(arr, blds, color, alpha=1.0, bottom=H, rim=None, rim_side=1,
                  haze=None, haze_y=0.55):
    """Fill buildings; optional rim light on one edge and atmospheric fade."""
    col = np.array(color, np.float32)
    rc = np.array(rim, np.float32) if rim else None
    for b in blds:
        x, top, w, h = b[0], b[1], b[2], b[3]
        x0 = max(0, x); x1 = min(W, x + w)
        y0 = max(0, top); y1 = min(H, bottom)
        if x1 <= x0 or y1 <= y0:
            continue
        if alpha >= 1.0:
            arr[y0:y1, x0:x1] = col
        else:
            arr[y0:y1, x0:x1] = arr[y0:y1, x0:x1] * (1 - alpha) + col * alpha
        # rim light along one vertical edge
        if rc is not None:
            ex0 = x1 - 3 if rim_side > 0 else x0
            ex1 = x1 if rim_side > 0 else x0 + 3
            ey0 = max(0, top); ey1 = min(H, bottom)
            if ey1 > ey0:
                sub = arr[ey0:ey1, max(0, ex0):min(W, ex1)]
                sub[:] = sub * 0.35 + rc * 0.65
        # atmospheric fade: distant tops blend into the haze colour
    if haze is not None:
        hc = np.array(haze, np.float32)
        yy = np.arange(H, dtype=np.float32)[:, None, None] / H
        d = np.clip(1.0 - np.abs(yy - haze_y) / 0.30, 0, 1) ** 1.6
        arr[:] = arr * (1 - d * 0.22) + hc * (d * 0.22)


def draw_windows(arr, wins, t=0.0, gain=1.0, color=(255, 205, 120)):
    col = np.array(color, np.float32)
    for (x, y, w, h, br, ph) in wins:
        if x < 0 or y < 0 or x + w > W or y + h > H:
            continue
        a = min(1.0, br * gain * (0.78 + 0.22 * math.sin(t * 2.1 + ph)))
        sub = arr[y:y + h, x:x + w]
        sub[:] = sub * (1 - a) + col * a


def lightning_bulbs(arr, pts, t, color=(255, 220, 150), r=3.0, phase=0.0, gain=1.0):
    """Tiny glowing dots along a list of (x,y) points."""
    col = np.array(color, np.float32)
    for i, (x, y) in enumerate(pts):
        a = gain * (0.6 + 0.4 * math.sin(t * 3.0 + i * 0.7 + phase))
        xi = int(x); yi = int(y)
        if 1 <= xi < W - 1 and 1 <= yi < H - 1:
            arr[yi - 1:yi + 2, xi - 1:xi + 2] += col * (a * 0.55)
            arr[yi, xi] = arr[yi, xi] * (1 - min(1, a)) + np.array((255, 250, 235), np.float32) * min(1, a)


def wavy_line_points(x0, x1, y_func, step=14):
    pts = []
    x = x0
    while x <= x1:
        pts.append((x, y_func(x)))
        x += step
    return pts


def fill_round(arr, x0, y0, x1, y1, r, color, alpha=1.0):
    w = int(round(x1 - x0))
    h = int(round(y1 - y0))
    if w <= 2 or h <= 2:
        return
    x0 = int(round(x0)); y0 = int(round(y0))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=min(r, h // 2, w // 2), fill=255)
    mm = np.asarray(m, dtype=np.float32)[..., None] / 255.0
    bx0 = max(0, x0); by0 = max(0, y0)
    bx1 = min(W, x0 + w); by1 = min(H, y0 + h)
    if bx1 <= bx0 or by1 <= by0:
        return
    sub = mm[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0]
    dst = arr[by0:by1, bx0:bx1]
    col = np.array(color, np.float32)
    k = sub * alpha
    dst[:] = dst * (1 - k) + col * k


def shade_rect(arr, x0, y0, x1, y1, r, top=1.0, bottom=0.55, tint=None, tint_a=0.0):
    """Multiply a rounded-rect region by a vertical light falloff (fake key light)."""
    w = int(round(x1 - x0)); h = int(round(y1 - y0))
    if w <= 2 or h <= 2:
        return
    x0i, y0i = int(round(x0)), int(round(y0))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=min(r, h // 2, w // 2), fill=255)
    mm = np.asarray(m, dtype=np.float32)[..., None] / 255.0
    g = np.linspace(top, bottom, h, dtype=np.float32)[:, None, None]
    bx0 = max(0, x0i); by0 = max(0, y0i)
    bx1 = min(W, x0i + w); by1 = min(H, y0i + h)
    if bx1 <= bx0 or by1 <= by0:
        return
    sub = mm[by0 - y0i:by1 - y0i, bx0 - x0i:bx1 - x0i]
    dst = arr[by0:by1, bx0:bx1]
    dst *= (1 - sub) + sub * g
    if tint is not None and tint_a > 0:
        dst[:] = dst * (1 - sub * tint_a) + np.array(tint, np.float32) * (sub * tint_a)


def draw_lines(arr, segs, color, width=2, alpha=1.0, add=False):
    """segs: list of (x0,y0,x1,y1). Rendered via one mask."""
    if not segs:
        return
    xs = [s[0] for s in segs] + [s[2] for s in segs]
    ys = [s[1] for s in segs] + [s[3] for s in segs]
    x0 = int(max(0, min(xs) - width)); x1 = int(min(W, max(xs) + width + 1))
    y0 = int(max(0, min(ys) - width)); y1 = int(min(H, max(ys) + width + 1))
    if x1 <= x0 or y1 <= y0:
        return
    m = Image.new("L", (x1 - x0, y1 - y0), 0)
    d = ImageDraw.Draw(m)
    for (sx, sy, ex, ey) in segs:
        d.line((sx - x0, sy - y0, ex - x0, ey - y0), fill=255, width=int(width))
    mm = np.asarray(m, dtype=np.float32)[..., None] / 255.0
    mm = mm * alpha
    sub = arr[y0:y1, x0:x1]
    col = np.array(color, np.float32)
    if add:
        sub += mm * col
    else:
        sub[:] = sub * (1 - mm) + col * mm


def blur_rgb(arr, radius, scale=2):
    """Gaussian blur of a float RGB canvas, done at reduced resolution."""
    h, w = arr.shape[:2]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    im = im.resize((max(1, w // scale), max(1, h // scale)), Image.BILINEAR)
    im = im.filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im.resize((w, h), Image.BILINEAR), dtype=np.float32)


def fg_bokeh(arr, t, n=16, rmin=46, rmax=120, color=(255, 186, 120), gain=0.40,
             speed=70, seed=7, ymin=0.45, ymax=1.02, drift=0.0):
    """Big soft out-of-focus highlights drifting in the near foreground."""
    rng = np.random.default_rng(seed)
    layer = np.zeros_like(arr)
    for i in range(n):
        sp = speed * rng.uniform(0.5, 1.4)
        x = (rng.uniform(0, W) + t * sp) % (W + 500) - 250
        y = rng.uniform(ymin, ymax) * H + math.sin(t * 0.6 + i) * drift
        r = rng.uniform(rmin, rmax)
        g = gain * rng.uniform(0.35, 1.0)
        add_radial(layer, x, y, r, r, color, g * 0.55, 1.15)
        add_radial(layer, x, y, r * 0.90, r * 0.90, color, g * 0.16, 1.0)
        add_radial(layer, x, y, r * 0.74, r * 0.74, color, g * 0.10, 1.0)
    arr += layer
    return arr


def fg_blur(arr, painter, radius=14, gain=1.0, dark=0.0):
    """Paint a foreground element, throw it out of focus, composite on top."""
    layer = np.zeros_like(arr)
    painter(layer)
    layer = blur_rgb(layer, radius, 2) * gain
    if dark > 0:
        arr *= (1.0 - dark * np.clip(layer.max(axis=2, keepdims=True) / 255.0, 0, 1))
    arr += layer
    return arr


def grade(arr, lift=(6, 8, 14), gain=(1.02, 1.0, 0.98)):
    """Simple film grade: cool lifted shadows, warm highlights."""
    a = arr * np.array(gain, np.float32) + np.array(lift, np.float32)
    return a


def catenary_pts(x0, x1, y, sag, n=48):
    pts = []
    for i in range(n + 1):
        u = i / n
        pts.append((x0 + (x1 - x0) * u, y + sag * 4 * u * (1 - u)))
    return pts
