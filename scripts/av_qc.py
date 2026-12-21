# -*- coding: utf-8 -*-
"""Objective A/V + motion QC for a rendered short.

Usage:
  python av_qc.py <video.mp4> <mix.wav> [--stems build/v4_stem] [--root <project_root>]

Checks:
  1. container info (duration / fps / audio stream)
  2. audio embedded in mp4 vs the mix wav (waveform correlation should be ~1)
  3. stem levels: music / sfx / vo(active) RMS, mix peak
  4. narration onset vs caption window (mean |offset|)
  5. motion profile: per-frame mean abs pixel diff per shot. With an eased
     virtual camera the curve should be a smooth bell (no sawtooth / spikes);
     'accent' = mean |second difference| tells how jerky the motion is.
"""
import argparse
import os
import subprocess
import sys
import wave

import imageio_ffmpeg
import numpy as np

SR = 44100


def load(p):
    with wave.open(p, "rb") as w:
        n = w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    return a.reshape(-1, n).mean(axis=1)


def db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("mix")
    ap.add_argument("--stems", default="")
    ap.add_argument("--root", default="")
    args = ap.parse_args()
    video, mixp = os.path.abspath(args.video), os.path.abspath(args.mix)
    root = os.path.abspath(args.root) if args.root else os.path.dirname(os.path.dirname(video))
    ff = imageio_ffmpeg.get_ffmpeg_exe()

    out = subprocess.run([ff, "-i", video], capture_output=True, text=True).stderr
    for line in out.splitlines():
        if "Duration" in line or "Video:" in line or "Audio:" in line:
            print(line.strip())

    tmp = video + ".probe.wav"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", video, "-vn", "-ac", "1",
                    "-ar", str(SR), tmp], check=True)
    a, b = load(tmp), load(mixp)
    os.remove(tmp)
    n = min(len(a), len(b))
    print("mp4 audio %.3fs | mix %.3fs | waveform corr %.4f" % (
        len(a) / SR, len(b) / SR, float(np.corrcoef(a[:n], b[:n])[0, 1])))
    print("peak mix %.3f" % float(np.max(np.abs(b))))

    shots = None
    try:
        sys.path.insert(0, root)
        from film.timeline import SHOTS
        shots = SHOTS
    except Exception as e:  # timeline is optional
        print("timeline check skipped:", e)

    if args.stems:
        vo = load(args.stems + "_vo.wav")
        mu = load(args.stems + "_music.wav")
        sf = load(args.stems + "_sfx.wav")
        act = vo[np.abs(vo) > 1e-4]
        print("stem rms: music %.1f dB | sfx %.1f dB | vo(active) %.1f dB | vo peak %.3f" % (
            db(mu), db(sf), db(act), float(np.max(np.abs(vo)))))
        if shots:
            blk = int(0.02 * SR)
            nblk = len(vo) // blk
            env = np.array([np.sqrt(np.mean(vo[i * blk:(i + 1) * blk] ** 2)) for i in range(nblk)])
            actv, runs, s = env > 0.012, [], None
            for i, v in enumerate(actv):
                if v and s is None:
                    s = i
                if not v and s is not None:
                    runs.append([s * 0.02, i * 0.02]); s = None
            if s is not None:
                runs.append([s * 0.02, nblk * 0.02])
            merged = []
            for r in runs:
                if merged and r[0] - merged[-1][1] < 0.30:
                    merged[-1][1] = r[1]
                else:
                    merged.append(r)
            caps = [(sh["c0"], sh["c1"], sh["cn"]) for sh in shots if sh.get("en")]
            offs = []
            for pa, pb in merged:
                best = min(caps, key=lambda c: abs(c[0] - pa))
                offs.append(abs(pa - best[0]))
                print("  vo %6.2f-%6.2f | cap %6.2f-%6.2f | onset off %+5.2f | %s" % (
                    pa, pb, best[0], best[1], pa - best[0], best[2]))
            print("phrases %d / captions %d | mean |onset off| %.2fs" % (
                len(merged), len(caps), np.mean(offs)))

    cmd = [ff, "-loglevel", "error", "-i", video, "-vf", "scale=320:180",
           "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(-1, 180, 320).astype(np.float32)
    d = np.abs(np.diff(arr, axis=0)).mean(axis=(1, 2))
    print("frames %d | frame diff mean %.3f median %.3f max %.3f @%d" % (
        len(arr), d.mean(), np.median(d), d.max(), int(np.argmax(d))))
    if shots:
        total = shots[-1]["t1"]
        fps = len(arr) / total
        for sh in shots:
            i0, i1 = int(sh["t0"] * fps) + 1, int(sh["t1"] * fps) - 1
            seg = d[i0:i1]
            if len(seg) < 10:
                continue
            print("  %-4s t=%5.1f-%5.1f mean %6.3f min %6.3f max %6.3f accent %6.4f" % (
                sh["fn"].__name__, sh["t0"], sh["t1"], seg.mean(), seg.min(), seg.max(),
                np.abs(np.diff(seg)).mean()))


if __name__ == "__main__":
    main()
