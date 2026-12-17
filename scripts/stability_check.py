# -*- coding: utf-8 -*-
"""Objective camera-stability check: mean abs diff between consecutive frames.

Usage:
  python stability_check.py <video.mp4> [--other <old.mp4>] [--times 0.4,9.2,42.6]
Lower is steadier. Compare a fixed cut against the previous version at the same
time points; a shot whose diff does not drop still has scene-level motion.
"""
import argparse
import subprocess

import imageio_ffmpeg
import numpy as np


def diffs(ff, path, start, n=12):
    cmd = [ff, "-loglevel", "error", "-ss", str(start), "-i", path,
           "-frames:v", str(n), "-vf", "scale=320:180",
           "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(n, 180, 320).astype(np.float32)
    return np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--other", default="")
    ap.add_argument("--times", default="0.4,9.2,21.5,28.5,42.6,58.5")
    args = ap.parse_args()
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    for tt in [float(x) for x in args.times.split(",")]:
        cur = diffs(ff, args.video, tt)
        line = f"t={tt:6.2f}s  mean diff={cur.mean():.3f}  peak={cur.max():.3f}"
        if args.other:
            old = diffs(ff, args.other, tt)
            line += f"   (previous: mean={old.mean():.3f} peak={old.max():.3f})"
        print(line)


if __name__ == "__main__":
    main()
