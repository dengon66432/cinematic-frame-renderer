# -*- coding: utf-8 -*-
"""Virtual drone camera for the New York short (v6).

Every shot gets one continuous, eased camera move — push-in, crane-up, lateral
truck, tilt, roll or aerial orbit — expressed as a virtual camera with
(zoom, centre-x, centre-y, roll) evaluated over the shot's normalised time.
The transform is applied through sub-pixel bicubic affine sampling on the
finished frame, so there is no integer-crop stepping, no handheld shake and
no oscillation: velocity is smooth in and smooth out.

Coverage rule: the rotated view rectangle must stay inside the 1920x1080 source
frame. `validate()` checks every frame of every shot; `apply_cam()` asserts it.
"""
import math

from PIL import Image

from .gfx import W, H


def _ease(u, mode):
    u = min(1.0, max(0.0, u))
    if mode == "out":            # fast start, long settle (punch-in)
        return 1.0 - (1.0 - u) ** 3
    if mode == "in":
        return u ** 3
    return u * u * u * (u * (6 * u - 15) + 10)   # smootherstep: C2, zero vel at both ends


def _spec(z0, z1, cx0=0.5, cx1=0.5, cy0=0.5, cy1=0.5, r0=0.0, r1=0.0, ease="io", blur=0.0):
    return dict(z0=z0, z1=z1, cx0=cx0, cx1=cx1, cy0=cy0, cy1=cy1, r0=r0, r1=r1, ease=ease, blur=blur)


# Shot -> camera move.  Units: zoom factor, normalised view centre, roll degrees.
CAM = {
    # opening: push in and rise toward the "1" bullet
    "s01": _spec(1.00, 1.16, cy0=0.500, cy1=0.470, blur=2.0),
    # cab: lateral truck past the taxi in the rain
    "s02": _spec(1.075, 1.105, cx0=0.468, cx1=0.532, cy0=0.500, cy1=0.498),
    # title card: fly-in over the burning skyline
    "s03": _spec(1.05, 1.15, cy0=0.510, cy1=0.475, blur=4.0),
    # bridge sunset: slow push + rise
    "s04": _spec(1.045, 1.12, cy0=0.515, cy1=0.480),
    # "Up, up": crane up the skyline (camera climbs, skyline sinks, sky opens)
    "s05": _spec(1.08, 1.19, cy0=0.530, cy1=0.450, blur=3.0),
    # Times Square: fly-through push with a slight drone bank/roll
    "s06": _spec(1.05, 1.20, cy0=0.515, cy1=0.468, r0=0.0, r1=-1.2, blur=5.0),
    # aerial Manhattan: orbit (roll + zoom over the island)
    "s07": _spec(1.20, 1.28, r0=0.0, r1=-5.5),
    # Grand Central clock: push-in
    "s08": _spec(1.05, 1.13, cy0=0.515, cy1=0.475),
    # subway tunnel: FPV fly-through with a whisper of bank
    "s09": _spec(1.00, 1.18, cy0=0.500, cy1=0.470, r0=0.0, r1=1.2, blur=6.0),
    # 86 floors: drone descends down the street canyon
    "s10": _spec(1.06, 1.17, cy0=0.480, cy1=0.520),
    # subway car: truck sideways through the car
    "s11": _spec(1.105, 1.105, cx0=0.456, cx1=0.544),
    # 7 train: pan right following the train
    "s12": _spec(1.11, 1.13, cx0=0.455, cx1=0.545, cy0=0.500, cy1=0.495),
    # pizza: slow push following the lifted slice upward
    "s13": _spec(1.06, 1.14, cy0=0.525, cy1=0.475),
    # rain window: push toward the glass
    "s14": _spec(1.045, 1.11, cy0=0.515, cy1=0.480),
    # bodega: walk-in push
    "s15": _spec(1.045, 1.13, cy0=0.515, cy1=0.495),
    # Brooklyn street: dolly forward toward the bridge
    "s16": _spec(1.07, 1.17, cy0=0.530, cy1=0.480, blur=3.0),
    # neon 纽约: push + subtle tilt/roll
    "s17": _spec(1.00, 1.12, cy0=0.500, cy1=0.492, r0=0.0, r1=-1.5),
    # GO!: ease-out punch-in
    "s18": _spec(1.05, 1.18, cy0=0.520, cy1=0.470, ease="out", blur=8.0),
    # bridge light trails: slow aerial orbit
    "s19": _spec(1.12, 1.22, cy0=0.490, cy1=0.500, r0=2.2, r1=-2.2),
    # ferry: pan right following the boat
    "s20": _spec(1.11, 1.14, cx0=0.455, cx1=0.545, cy0=0.500, cy1=0.495),
    # silhouette at sunset: crane up past the figure
    "s21": _spec(1.07, 1.15, cy0=0.525, cy1=0.465),
    # glass tower: tilt up the facade
    "s22": _spec(1.08, 1.18, cy0=0.530, cy1=0.440, blur=3.0),
    # twin towers: drone rises
    "s23": _spec(1.08, 1.18, cy0=0.530, cy1=0.435, blur=3.0),
    # observation deck panorama: pan right
    "s24": _spec(1.11, 1.13, cx0=0.455, cx1=0.545, cy0=0.500, cy1=0.495),
    # two rivers: aerial orbit the other way
    "s25": _spec(1.14, 1.24, cy0=0.482, cy1=0.500, r0=0.0, r1=4.5),
    # the eye: macro push-in
    "s26": _spec(1.00, 1.16, cy0=0.500, cy1=0.515),
    # drone show: rise to the lettering
    "s27": _spec(1.08, 1.16, cy0=0.530, cy1=0.455, blur=3.0),
    # closing: slow pull-back from the "1" sign, mirror of the opening push
    "s28": _spec(1.18, 1.00, cy0=0.440, cy1=0.500, blur=2.0),
}

DEFAULT = _spec(1.0, 1.018)


def _lerp(a, b, t):
    return a + (b - a) * t


def eval_cam(name, u):
    """Return (zoom, cx, cy, rot_deg) at normalised shot time u in [0,1]."""
    sp = CAM.get(name, DEFAULT)
    t = _ease(u, sp["ease"])
    return (_lerp(sp["z0"], sp["z1"], t), _lerp(sp["cx0"], sp["cx1"], t),
            _lerp(sp["cy0"], sp["cy1"], t), _lerp(sp["r0"], sp["r1"], t))


def _margins(z, cx, cy, rot):
    """Slack (px) on the tightest side; positive means the view stays inside the source."""
    th = math.radians(rot)
    c, s = abs(math.cos(th)), abs(math.sin(th))
    hw, hh = W / (2 * z), H / (2 * z)
    dx = hw * c + hh * s
    dy = hw * s + hh * c
    return min(cx * W - dx, W - (cx * W + dx)), min(cy * H - dy, H - (cy * H + dy))


def _affine(z, cx, cy, rot):
    th = math.radians(rot)
    c, s = math.cos(th), math.sin(th)
    a, b = c / z, s / z
    d, e = -s / z, c / z
    c0 = cx * W - a * W / 2 - b * H / 2
    f0 = cy * H - d * W / 2 - e * H / 2
    return (a, b, c0, d, e, f0)


def apply_cam(img, name, u):
    z, cx, cy, rot = eval_cam(name, u)
    mx, my = _margins(z, cx, cy, rot)
    if min(mx, my) < -1e-6:
        raise ValueError(f"camera out of frame: {name} u={u:.3f} slack=({mx:.1f},{my:.1f})")
    if abs(rot) < 1e-4 and abs(z - 1.0) < 1e-6 and abs(cx - 0.5) < 1e-6 and abs(cy - 0.5) < 1e-6:
        return img
    # radial zoom-motion blur on fast fly-ins: blend three zoom-in-biased samples
    # (sampling only zoomed-in keeps every sample safely inside the source frame)
    blur = (CAM.get(name, DEFAULT).get("blur", 0.0) or 0.0)
    if blur > 0 and 0.002 < u < 0.998:
        za = eval_cam(name, max(0.0, u - 0.004))[0]
        zb = eval_cam(name, min(1.0, u + 0.004))[0]
        dz_step = abs(zb - za) / 2.0                     # zoom change per 0.004 shot time
        b = min(0.011, blur * dz_step)
        if b > 2e-4:
            i0 = img.transform((W, H), Image.AFFINE, _affine(z, cx, cy, rot), resample=Image.BICUBIC)
            i1 = img.transform((W, H), Image.AFFINE, _affine(z * (1 + b), cx, cy, rot), resample=Image.BICUBIC)
            i2 = img.transform((W, H), Image.AFFINE, _affine(z * (1 + 2 * b), cx, cy, rot), resample=Image.BICUBIC)
            import numpy as np
            out = (np.asarray(i2, np.float32) * 0.22 + np.asarray(i1, np.float32) * 0.38 +
                   np.asarray(i0, np.float32) * 0.40)
            return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    return img.transform((W, H), Image.AFFINE, _affine(z, cx, cy, rot), resample=Image.BICUBIC)


def validate():
    ok = True
    for name in CAM:
        worst = 1e9
        for i in range(101):
            z, cx, cy, rot = eval_cam(name, i / 100)
            mx, my = _margins(z, cx, cy, rot)
            worst = min(worst, mx, my)
        flag = "OK " if worst >= 0 else "BAD"
        if worst < 0:
            ok = False
        print(f"{flag} {name}: min slack {worst:6.1f}px")
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if validate() else 1)
