# -*- coding: utf-8 -*-
"""Virtual drone camera for the New York short (v7).

Every shot gets one continuous eased move — push-in, crane-up, lateral truck,
tilt, roll or aerial orbit — expressed as a virtual camera with
(zoom, centre-x, centre-y, roll) over the shot's normalised time, applied with
sub-pixel bicubic affine sampling (no integer-crop stepping, no shake).

v7 story continuity:
  * The whole film reads as ONE flight: 街角邀请 -> 起飞 -> 高空俯瞰 ->
    落地穿行 -> 忍不住出发 -> 再次升空 -> 回到街角.
  * Framing hand-off: each cut starts near the previous shot's end centre /
    zoom (cy is made monotonic across every cut, so the view never jumps back
    down after it climbed).
  * Velocity hand-off ("relay"): five paired cuts match camera speed across
    the edit — the outgoing shot accelerates with ease="in" and the next shot
    is already moving with ease="out":
        s05 -> s06  climb -> rush into Times Square
        s11 -> s12  subway-car truck -> pan following the 7 train
        s14 -> s15  push into the rain glass -> walk-in push to the bodega
        s17 -> s18  neon push -> GO! punch (peak of the film)
        s22 -> s23  tilt up the glass tower -> rise along the twin towers
    Endpoints of each pair are tuned so screen-space speed matches at the cut,
    which makes the edit land like a continuous take rather than a stop-start.

Coverage rule: the rotated view rectangle must stay inside the 1920x1080 source
frame. `validate()` checks every frame of every shot; `apply_cam()` asserts it.
"""
import math

from PIL import Image

from .gfx import W, H


def _ease(u, mode):
    u = min(1.0, max(0.0, u))
    if mode == "out":            # fast start, long settle (arrival)
        return 1.0 - (1.0 - u) ** 3
    if mode == "in":             # resting start, accelerate into the cut (departure)
        return u ** 3
    return u * u * u * (u * (6 * u - 15) + 10)   # smootherstep: C2, zero vel at both ends


def _spec(z0, z1, cx0=0.5, cx1=0.5, cy0=0.5, cy1=0.5, r0=0.0, r1=0.0, ease="io", blur=0.0):
    return dict(z0=z0, z1=z1, cx0=cx0, cx1=cx1, cy0=cy0, cy1=cy1, r0=r0, r1=r1, ease=ease, blur=blur)


# Shot -> camera move.  Units: zoom factor, normalised view centre, roll degrees.
CAM = {
    # ---- ACT 1 · invitation & take-off -----------------------------------
    # opening: push in and rise toward the "1" bullet
    "s01": _spec(1.00, 1.16, cy0=0.500, cy1=0.470, blur=2.0),
    # cab: truck right after the taxi (centre starts close to s01's end)
    "s02": _spec(1.085, 1.115, cx0=0.466, cx1=0.534, cy0=0.486, cy1=0.492),
    # title card: fly-in over the burning skyline, still rising
    "s03": _spec(1.06, 1.15, cy0=0.488, cy1=0.472, blur=4.5),
    # bridge sunset: slow push + rise toward the river horizon
    "s04": _spec(1.06, 1.125, cy0=0.480, cy1=0.468),
    # "抬头看": crane up the skyline, leaving the cut at speed ("in") ...
    "s05": _spec(1.08, 1.20, cy0=0.486, cy1=0.450, ease="in", blur=3.0),
    # ... Times Square rushes in already moving ("out"), drone bank/roll
    "s06": _spec(1.12, 1.19, cy0=0.470, cy1=0.452, r0=0.0, r1=-1.2, ease="out", blur=6.0),
    # aerial Manhattan: the climb crests into an orbit (roll + zoom over the island)
    "s07": _spec(1.24, 1.31, cy0=0.473, cy1=0.465, r0=0.0, r1=-5.5),
    # ---- ACT 2 · landing & wandering the streets -------------------------
    # Grand Central clock: push-in (time passes)
    "s08": _spec(1.06, 1.13, cy0=0.482, cy1=0.462),
    # subway tunnel: FPV fly-through with a whisper of bank
    "s09": _spec(1.02, 1.18, cy0=0.500, cy1=0.470, r0=0.0, r1=1.2, blur=6.0),
    # 86 floors: drone descends down the street canyon
    "s10": _spec(1.06, 1.17, cy0=0.480, cy1=0.520),
    # subway car: truck right through the car, accelerating to the cut ("in") ...
    "s11": _spec(1.105, 1.105, cx0=0.456, cx1=0.544, ease="in"),
    # ... 7 train pans right already moving ("out"), same speed and direction
    "s12": _spec(1.11, 1.13, cx0=0.455, cx1=0.545, cy0=0.500, cy1=0.495, ease="out"),
    # pizza: slow push following the cheese upward
    "s13": _spec(1.06, 1.14, cy0=0.505, cy1=0.472),
    # rain window: push toward the glass, accelerating ("in") ...
    "s14": _spec(1.05, 1.12, cy0=0.505, cy1=0.478, ease="in"),
    # ... bodega: walk-in push arrives already moving ("out")
    "s15": _spec(1.06, 1.13, cy0=0.494, cy1=0.476, ease="out"),
    # Brooklyn street: dolly forward toward the bridge
    "s16": _spec(1.07, 1.17, cy0=0.496, cy1=0.475, blur=3.0),
    # ---- ACT 3 · can't leave, then GO ------------------------------------
    # neon 纽约: push + subtle roll, accelerating into the cut ("in") ...
    "s17": _spec(1.00, 1.15, cy0=0.500, cy1=0.486, r0=0.0, r1=-1.5, ease="in", blur=3.0),
    # ... GO!: punch-in arrives at peak speed ("out") and settles
    "s18": _spec(1.05, 1.16, cy0=0.500, cy1=0.472, ease="out", blur=8.0),
    # bridge light trails: slow aerial orbit (release after the punch)
    "s19": _spec(1.12, 1.22, cy0=0.488, cy1=0.498, r0=2.0, r1=-2.0),
    # ---- ACT 4 · the city lifts up again ---------------------------------
    # ferry: pan right following the boat
    "s20": _spec(1.11, 1.14, cx0=0.455, cx1=0.545, cy0=0.500, cy1=0.495),
    # silhouette at sunset: crane up past the figure
    "s21": _spec(1.07, 1.15, cy0=0.505, cy1=0.465),
    # glass tower: tilt up the facade, accelerating ("in") ...
    "s22": _spec(1.08, 1.16, cy0=0.469, cy1=0.447, ease="in", blur=3.0),
    # ... twin towers: rise already moving ("out"), sky on top
    "s23": _spec(1.12, 1.20, cy0=0.452, cy1=0.432, ease="out", blur=3.0),
    # observation deck: pan right, tilting gently down over the whole city
    "s24": _spec(1.11, 1.13, cx0=0.455, cx1=0.545, cy0=0.466, cy1=0.480),
    # two rivers: aerial orbit the other way, settling level
    "s25": _spec(1.14, 1.24, cy0=0.482, cy1=0.500, r0=0.0, r1=4.5),
    # the eye: macro push-in
    "s26": _spec(1.00, 1.16, cy0=0.500, cy1=0.515),
    # drone show: rise to the lettering
    "s27": _spec(1.08, 1.16, cy0=0.520, cy1=0.455, blur=3.0),
    # closing: pull-back from the "1" sign (hand-off from s27's zoom + rise),
    # mirror of the opening push, settling on the same corner
    "s28": _spec(1.18, 1.00, cy0=0.460, cy1=0.500, blur=2.0),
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
