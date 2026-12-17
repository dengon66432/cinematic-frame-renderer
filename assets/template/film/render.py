# -*- coding: utf-8 -*-
"""Frame renderer: numpy/PIL drawing -> ffmpeg H.264."""
import os
import sys
import math
import argparse
import subprocess
import multiprocessing as mp
import numpy as np
from PIL import Image

from .gfx import W, H, FPS, finish, fade_black, draw_caption, smooth
from . import cine
from .timeline import SHOTS, DURATION

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:  # pragma: no cover
    FFMPEG = "ffmpeg"


def shot_at(t):
    for s in SHOTS:
        if s["t0"] <= t < s["t1"]:
            return s
    return SHOTS[-1]


def caption_alpha(shot, t):
    if not shot.get("en"):
        return 0.0
    a = smooth((t - shot["c0"]) / 0.18) * smooth((shot["c1"] - t) / 0.18)
    return max(0.0, min(1.0, a))


def camera(img, fi, shot, lt, d):
    """Locked-off camera with an almost imperceptible slow push-in.
    Sub-pixel affine resampling — no integer-crop stepping, no shake, no pan."""
    p = lt / max(d, 1e-6)
    e = smooth(p)
    z = 1.0 + 0.018 * e                 # ~1.8% push over the whole shot
    x0 = (W - W / z) * 0.5              # float crop origin
    y0 = (H - H / z) * 0.5
    coeffs = (1.0 / z, 0.0, x0, 0.0, 1.0 / z, y0)
    return img.transform((W, H), Image.AFFINE, coeffs, resample=Image.BICUBIC)


FLASH_AT = (4.0, 38.5)  # title card / GO! cut


def render_frame(fi):
    t = fi / FPS
    shot = shot_at(t)
    lt = t - shot["t0"]
    d = shot["t1"] - shot["t0"]
    a = shot["fn"](lt, d, fi)
    al = caption_alpha(shot, t)
    if al > 0:
        draw_caption(a, shot["en"], shot["cn"], al)
    img = finish(a, fi, grain=0.0, vignette=False)
    img = camera(img, fi, shot, lt, d)
    # cut flash
    for f0 in FLASH_AT:
        if 0 <= t - f0 < 0.10:
            k = 1.0 - (t - f0) / 0.10
            a2 = np.asarray(img, np.float32) + 90 * k * k
            img = Image.fromarray(np.clip(a2, 0, 255).astype(np.uint8))
    # cinematic finishing: bloom -> filmic grade -> lens
    arr = np.asarray(img, np.float32)
    arr = cine.bloom(arr)
    arr = cine.grade(arr)
    arr = cine.lens(arr, fi)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    # global fades
    if t < 0.45:
        img = fade_black(img, smooth(t / 0.45))
    if t > DURATION - 0.55:
        img = fade_black(img, smooth((DURATION - t) / 0.55))
    return img


def _render_bytes(fi):
    img = render_frame(fi)
    return img.tobytes()


def preview(frames, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for fi in frames:
        img = render_frame(int(fi))
        p = os.path.join(out_dir, f"f{int(fi):05d}.png")
        img.save(p)
        print("wrote", p)


def encode(out_path, wav_path=None, workers=None, crf=18, start=0, end=None):
    n = int(round(DURATION * FPS)) if end is None else int(end)
    cmd = [FFMPEG, "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0"]
    if wav_path:
        cmd += ["-i", wav_path]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if wav_path:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += [out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    workers = workers or max(2, (os.cpu_count() or 4) - 2)
    with mp.Pool(workers) as pool:
        for k, buf in enumerate(pool.imap(_render_bytes, range(start, n), chunksize=6)):
            proc.stdin.write(buf)
            if k % 150 == 0:
                print(f"  frames {k}/{n - start}", flush=True)
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg failed with code {proc.returncode}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", type=str, default="", help="comma separated frame indices")
    ap.add_argument("--out", type=str, default="")
    ap.add_argument("--wav", type=str, default="")
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=0)
    args = ap.parse_args()
    if args.preview:
        preview([float(x) for x in args.preview.split(",")], os.path.join(os.path.dirname(__file__), "..", "build", "preview"))
        return
    out = args.out or os.path.join(os.path.dirname(__file__), "..", "build", "video.mp4")
    encode(out, args.wav or None, args.workers or None, args.crf, args.start, args.end or None)
    print("done", out)


if __name__ == "__main__":
    main()
