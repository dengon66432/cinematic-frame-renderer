# -*- coding: utf-8 -*-
"""Shared NYC landmark silhouettes drawn directly on numpy canvases."""
import numpy as np
from PIL import Image, ImageDraw
from .gfx import W, H, blend_rgba, add_radial


def draw_empire(arr, cx, base_y, height, color, edge=None):
    """Stepped Empire State Building silhouette. height = full height in px."""
    cx = float(cx); base_y = float(base_y)
    u = height / 610.0
    tiers = [(150, 300), (118, 62), (90, 52), (66, 48), (46, 42), (30, 38), (16, 50), (6, 70)]
    y = base_y
    col = np.array(color, np.float32)
    for w, h in tiers:
        ww = int(w * u); hh = int(h * u)
        x0 = int(cx - ww / 2); x1 = x0 + ww
        y0 = int(max(0, y - hh)); y1 = int(min(H, y))
        if x1 > x0 and y1 > y0:
            arr[y0:y1, x0:x1] = col
            if edge is not None and ww > 4:
                ec = np.array(edge, np.float32)
                ex = min(x1, x0 + max(1, ww // 12))
                arr[y0:y1, x0:ex] = arr[y0:y1, x0:ex] * 0.4 + ec * 0.6
        y -= hh


def draw_wtc(arr, cx, base_y, height, color, edge=None):
    """One World Trade Center silhouette: tapered glass tower + spire."""
    cx = float(cx); base_y = float(base_y)
    col = np.array(color, np.float32)
    bw = height / 4.4
    tw = bw * 0.72
    top_y = base_y - height * 0.80
    ly = base_y - height * 0.90
    # main tapered body
    poly = [(cx - bw / 2, base_y), (cx + bw / 2, base_y), (cx + tw / 2, top_y), (cx - tw / 2, top_y)]
    _fill_poly(arr, poly, col)
    # parapet + spire
    arr[int(top_y - height * 0.10):int(top_y), int(cx - tw * 0.5):int(cx + tw * 0.5)] = col
    sx = int(cx - max(1, height * 0.012))
    arr[int(max(0, top_y - height * 0.28)):int(top_y), sx:sx + 4] = col
    if edge is not None:
        ec = np.array(edge, np.float32)
        x0 = int(cx - bw / 2)
        arr[int(ly):int(base_y), x0:x0 + max(2, int(bw * 0.06))] = ec


def _fill_poly(arr, poly, color):
    """Fill polygon (list of (x,y) floats) on numpy canvas via PIL mask."""
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    x0 = max(0, int(min(xs)) - 1); x1 = min(W, int(max(xs)) + 2)
    y0 = max(0, int(min(ys)) - 1); y1 = min(H, int(max(ys)) + 2)
    if x1 <= x0 or y1 <= y0:
        return
    m = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(m).polygon([(p[0] - x0, p[1] - y0) for p in poly], fill=255)
    mm = np.asarray(m, dtype=np.float32)[..., None] / 255.0
    sub = arr[y0:y1, x0:x1]
    sub[:] = sub * (1 - mm) + np.array(color, np.float32) * mm


def draw_chrysler(arr, cx, base_y, height, color, lit=(255, 190, 90), t=0.0):
    """Chrysler-style art deco crown silhouette with glowing sunburst arcs."""
    col = np.array(color, np.float32)
    u = height / 520.0
    shaft_w = 120 * u
    # shaft
    arr[int(base_y - 330 * u):int(base_y), int(cx - shaft_w / 2):int(cx + shaft_w / 2)] = col
    # tiered crown (triangular-ish stack)
    crown_h = 190 * u
    base_c = base_y - 330 * u
    for i in range(6):
        f = i / 6.0
        w = shaft_w * (1 - f) ** 1.25
        y1 = base_c - crown_h * f
        y0 = base_c - crown_h * (f + 1 / 6.0)
        arr[int(max(0, y0)):int(y1), int(cx - w / 2):int(cx + w / 2)] = col
    # spire
    arr[int(max(0, base_c - crown_h - 60 * u)):int(base_c - crown_h + 4),
        int(cx - 2):int(cx + 3)] = col
    # glowing arc windows
    for i in range(6):
        f = (i + 0.45) / 6.0
        w = shaft_w * (1 - f) ** 1.25 * 0.66
        yc = base_c - crown_h * f - crown_h / 20.0
        a = 0.55 + 0.35 * np.sin(t * 2.0 + i * 0.9)
        add_radial(arr, cx, yc, max(14 * u, w * 0.85), max(6 * u, 18 * u), lit, 0.35 * a, 1.6)
        arr[int(yc - 3 * u):int(yc + 3 * u), int(cx - w / 2):int(cx + w / 2)] = (
            arr[int(yc - 3 * u):int(yc + 3 * u), int(cx - w / 2):int(cx + w / 2)] * 0.3
            + np.array(lit, np.float32) * 0.7)
    # vertical glowing ribs on shaft
    for k in range(-2, 3):
        x = int(cx + k * shaft_w * 0.16)
        arr[int(base_y - 320 * u):int(base_y - 40 * u), x:x + max(1, int(2 * u))] = np.array((255, 208, 120), np.float32) * 0.55 + arr[
            int(base_y - 320 * u):int(base_y - 40 * u), x:x + max(1, int(2 * u))] * 0.45
