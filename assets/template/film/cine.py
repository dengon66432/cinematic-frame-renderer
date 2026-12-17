# -*- coding: utf-8 -*-
"""Cinematic finishing pipeline: bloom, halation, filmic grade, lens, grain.

Everything here runs on the finished float canvas and is deliberately cheap:
all heavy blurs happen at reduced resolution.
"""
import functools
import math

import numpy as np
from PIL import Image, ImageFilter

from .gfx import W, H

# --------------------------------------------------------------------- helpers
def _to_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _to_arr(im):
    return np.asarray(im, dtype=np.float32)


def _blur_rgb(arr, radius, scale=4):
    """Gaussian blur of an RGB float array, done at 1/scale resolution."""
    h, w = arr.shape[:2]
    small = _to_img(arr).resize((max(1, w // scale), max(1, h // scale)), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(radius))
    return _to_arr(small.resize((w, h), Image.BILINEAR))


@functools.lru_cache(maxsize=8)
def _radial(w=W, h=H, sx=0.62, sy=0.62, power=2.0):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w * sx)) ** 2 + ((yy - h / 2) / (h * sy)) ** 2)
    return np.clip(d, 0, 1.0)[..., None] ** power


@functools.lru_cache(maxsize=8)
def _grain(seed, w=W, h=H):
    rng = np.random.default_rng(seed)
    g = rng.normal(0, 1, (h, w)).astype(np.float32)
    # slight chroma decorrelation
    return np.stack([g, np.roll(g, 1, axis=0), np.roll(g, 1, axis=1)], axis=2)


# --------------------------------------------------------------------- bloom
def bloom(arr, thresh=0.80, strength=0.30, halation=0.16, streak=0.10,
          tint=(1.0, 0.94, 0.86), streak_tint=(0.55, 0.75, 1.0)):
    """Soft glow around highlights + red halation + faint anamorphic streak.

    Everything is accumulated at 1/4 resolution and upscaled once.
    """
    lum = arr.max(axis=2)
    knee = np.clip((lum - 255 * thresh) / (255 * (1 - thresh)), 0, 1)
    knee *= knee                      # cheap ^2
    bright = arr * knee[..., None]

    small = _to_img(bright).resize((W // 4, H // 4), Image.BILINEAR)
    g_tight = small.filter(ImageFilter.GaussianBlur(2.0))
    g_wide = small.filter(ImageFilter.GaussianBlur(6.0))
    red = _to_img(np.asarray(small, np.float32) * np.array((1.0, 0.5, 0.28), np.float32))
    g_red = red.filter(ImageFilter.GaussianBlur(7.0))

    acc = (_to_arr(g_wide) * (strength * 0.80) +
           _to_arr(g_tight) * (strength * 0.50) +
           _to_arr(g_red) * (halation * 0.55))
    up = _to_arr(_to_img(acc).resize((W, H), Image.BILINEAR))
    out = arr + up * np.array(tint, np.float32)

    if streak > 0:
        im = small.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.2))
        st = _to_arr(im)
        st = np.clip(st - 40, 0, None)
        out += st * (streak * 0.9) * np.array(streak_tint, np.float32)
    return out


# --------------------------------------------------------------------- grade
def _aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    y = (x * (a * x + b)) / (x * (c * x + d) + e)
    return y * (1.0 / 0.803)


def grade(arr, contrast=1.12, sat=1.02, shadow=(0.92, 0.99, 1.10),
          high=(1.08, 1.01, 0.93), pivot=0.38, filmic=0.62):
    """Filmic tone curve + teal shadows / amber highlights + gentle S-curve."""
    x = arr * (1.0 / 255.0)
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    tone = (x * (a * x + b)) / (x * (c * x + d) + e) * (1.0 / 0.803)
    x = x + (tone - x) * filmic

    lum = (x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722)[..., None]
    w = np.clip((lum - pivot) / 0.58, 0, 1)
    w = w * w * (3 - 2 * w)
    x *= np.array(shadow, np.float32) * (1 - w) + np.array(high, np.float32) * w

    x = lum + (x - lum) * sat                       # saturation, luma preserved
    x = pivot + (x - pivot) * contrast               # contrast
    return np.clip(x, 0, 1) * 255.0


# --------------------------------------------------------------------- lens
def lens(arr, frame_idx=0, ca=0.55, vignette=0.55, grain=0.85):
    """Chromatic aberration at the edges, elliptical vignette, film grain."""
    if ca > 0:
        m = (_radial(power=2.4)[..., 0]) * ca
        r = arr[..., 0]
        b = arr[..., 2]
        arr[..., 0] = r * (1 - m) + np.roll(r, 2, axis=1) * m
        arr[..., 2] = b * (1 - m) + np.roll(b, -2, axis=1) * m

    if vignette > 0:
        arr *= 1.0 - vignette * _radial(sx=0.70, sy=0.62, power=2.2)

    if grain > 0:
        g = _grain(frame_idx % 3)
        g = np.roll(g, (frame_idx * 7) % 37, axis=0)
        g = np.roll(g, (frame_idx * 11) % 53, axis=1)
        arr += g * (grain * 3.4)
    return arr


# --------------------------------------------------------------------- sky fx
@functools.lru_cache(maxsize=6)
def _cloud(seed, w=W, h=H):
    """Soft wispy noise, generated small and blurred twice."""
    rng = np.random.default_rng(seed)
    small = rng.random((max(3, h // 70), max(3, w // 70))).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    im = im.filter(ImageFilter.GaussianBlur(26)).filter(ImageFilter.GaussianBlur(18))
    a = np.asarray(im, np.float32) / 255.0
    return np.clip((a - 0.5) * 2.0 + 0.5, 0, 1)


def sky_clouds(arr, seed=3, y0=0, y1=H, color=(70, 82, 120), alpha=0.20, yfac=1.6):
    """Soft mottled cloud layer over the sky (also doubles as light pollution)."""
    c = _cloud(seed)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    band = np.clip((yy - y0 / H) / max(1e-3, (y1 - y0) / H), 0, 1)
    band = np.clip(np.sin(band * math.pi), 0, 1) ** yfac
    arr += (c[..., None] - 0.5) * np.array(color, np.float32) * (alpha * 2.0) * band[..., None]
    return arr


def spotlight(arr, cx, cy, rx, ry, inner=1.0, outer=0.22, power=1.5):
    """Multiply the frame by an elliptical falloff — one practical light pool."""
    ys = ((np.arange(H, dtype=np.float32)[:, None] - cy) / max(1e-3, ry)) ** 2
    xs = ((np.arange(W, dtype=np.float32)[None, :] - cx) / max(1e-3, rx)) ** 2
    r = np.sqrt(xs + ys)
    f = inner + (outer - inner) * np.clip(r, 0, 1) ** power
    arr *= f[..., None]
    return arr


def atmos(arr, y=0.62, height=0.28, color=(90, 110, 160), strength=0.28):
    """Atmospheric haze band (depth cue) centred at y*H."""
    yy = np.arange(H, dtype=np.float32)[:, None, None] / H
    d = np.clip(1.0 - np.abs(yy - y) / height, 0, 1) ** 1.5
    arr[:] = arr * (1 - d * strength) + np.array(color, np.float32) * (d * strength)
    return arr


def base_glow(arr, y, color=(255, 170, 90), strength=0.30, spread=0.30):
    """Warm pool of light where the city meets the ground."""
    yy = np.arange(H, dtype=np.float32)[:, None, None] / H
    d = np.clip(1.0 - np.abs(yy - y) / spread, 0, 1) ** 2.0
    arr += np.array(color, np.float32) * (d * strength)
    return arr
