# -*- coding: utf-8 -*-
"""v3 soundtrack: natural narration (silence-tightened, gently rate-fitted),
separated music / sfx / vo stems, remixed to build/mix_v3.wav."""
import os
import subprocess
import sys
import wave

import imageio_ffmpeg
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_audio as A

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = A.SR
N = A.N
FF = imageio_ffmpeg.get_ffmpeg_exe()
VODIR = os.path.join(ROOT, "build", "vo_natural")
FITDIR = os.path.join(ROOT, "build", "vo_fit")
os.makedirs(FITDIR, exist_ok=True)

# vid, source file stem, start time, max allowed duration (None = keep natural)
FIT = [
    ("01", "01", 0.35, 1.40), ("02", "02", 2.10, 1.80),
    ("03", "19f", 4.45, 2.00), ("04", "04", 6.95, 1.62),
    ("05", "05", 8.95, 3.50), ("06", "19f", 12.80, 2.30),
    ("07", "07", 15.20, None), ("08", "08", 21.10, 3.90),
    ("09", "09", 25.10, 2.70), ("10", "10", 27.90, 2.10),
    ("11", "11", 30.10, 2.20), ("12", "12", 32.35, 1.95),
    ("13", "13", 34.35, None), ("14", "14", 38.55, None),
    ("15", "15", 42.25, 2.75), ("16", "04", 45.05, 1.55),
    ("17", "17f", 46.75, 1.90), ("18", "18f", 48.55, 2.40),
    ("19", "19f", 51.00, 1.38), ("20", "20f", 52.45, 1.86),
    ("21", "21", 54.40, None), ("22", "22", 58.10, None),
]


def trim_edges(x, th=0.008):
    idx = np.where(np.abs(x) > th)[0]
    if not len(idx):
        return x
    return x[max(0, idx[0] - 300): idx[-1] + 800]


def tighten_silence(x, th=0.008, max_gap=0.28, keep=0.14):
    """Shorten internal pauses longer than max_gap down to keep seconds."""
    above = np.abs(x) > th
    if not above.any():
        return x
    # find silence runs
    runs = []
    i = 0
    n = len(x)
    while i < n:
        if not above[i]:
            j = i
            while j < n and not above[j]:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    out = []
    prev = 0
    for (a, b) in runs:
        dur = (b - a) / SR
        if dur > max_gap and a > 0 and b < n:
            out.append(x[prev:a])
            out.append(x[a:a + int(keep * SR)])
            prev = b
    out.append(x[prev:])
    return np.concatenate(out) if out else x


def write_wav(path, x, ch=1):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    if ch == 2 and x.ndim == 1:
        pcm = np.stack([pcm, pcm], axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def fit_line(src, max_dur, tag):
    x = A.read_wav(os.path.join(VODIR, f"vo_{src}.wav"))
    x = trim_edges(x)
    natural = len(x) / SR
    x = tighten_silence(x)
    tightened = len(x) / SR
    ratio = 1.0
    if max_dur is not None and len(x) / SR > max_dur:
        ratio = (len(x) / SR) / max_dur
        tmp_in = os.path.join(FITDIR, f"_{tag}_in.wav")
        tmp_out = os.path.join(FITDIR, f"_{tag}_out.wav")
        write_wav(tmp_in, x)
        filt = f"atempo={ratio:.4f}" if ratio <= 2.0 else f"atempo=2.0,atempo={ratio/2:.4f}"
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", tmp_in,
                        "-af", filt, "-ac", "1", "-ar", "44100", tmp_out], check=True)
        x = A.read_wav(tmp_out)
        os.remove(tmp_in)
        os.remove(tmp_out)
    print(f"{tag}: src={src} natural={natural:.2f}s tightened={tightened:.2f}s "
          f"atempo={ratio:.2f} final={len(x)/SR:.2f}s")
    return x


def build_vo():
    out = np.zeros(N, np.float32)
    env = np.zeros(N, np.float32)
    for (vid, src, start, max_dur) in FIT:
        x = fit_line(src, max_dur, vid)
        pk = float(np.max(np.abs(x))) or 1.0
        x = x * (0.88 / pk)
        A.place(out, x, start, 1.0)
        A.place(env, np.ones(len(x), np.float32), start, 1.0)
    k = int(SR * 0.12)
    env = np.convolve(env, np.ones(k, np.float32) / k, mode="same")
    return out, np.clip(env, 0, 1)


def main():
    print("building score / sfx ...")
    sc = A.build_score()
    sfx = A.build_sfx()
    print("fitting narration ...")
    vo, venv = build_vo()

    music = (sc["drums"] * 0.46 + sc["bass"] * 0.50 + sc["arp"] * 0.22 +
             sc["pad"] * 0.30 + sc["strings"] * 0.26)
    duck = (1.0 - 0.55 * venv)
    music_d = music * duck
    sfx_d = sfx * 0.50 * duck

    # shared bus gain keeps the old balance, but the stems stay separate
    k = 10 ** (-24.0 / 20) / (float(np.sqrt(np.mean((music_d + sfx_d) ** 2))) + 1e-9)
    t = A.t_arr(N)
    shape = np.clip(np.minimum(1.0, t / 1.2), 0, 1) * np.clip((A.DUR - t) / 2.0, 0, 1) ** 0.7
    music_d = music_d * k * shape
    sfx_d = sfx_d * k * shape

    vo = np.tanh(vo * 2.2) / np.tanh(2.2)
    act = vo[np.abs(vo) > 1e-4]
    vo = vo * (10 ** (-18.0 / 20) / (float(np.sqrt(np.mean(act ** 2))) + 1e-9))

    bed = music_d + sfx_d
    mix = bed + vo
    mix = np.tanh(mix * 1.10) * 0.92
    peak = float(np.max(np.abs(mix))) or 1.0
    mix *= 0.89 / peak

    # stereo: width on the bed only, narration stays dead centre
    d = int(SR * 0.011)
    right = np.concatenate([np.zeros(d, np.float32), bed[:-d]]) * 0.96 + bed * 0.04
    scale = 0.89 / peak
    left = (np.tanh((bed + vo) * 1.10) * 0.92) * scale
    right = (np.tanh((right + vo) * 1.10) * 0.92) * scale
    st = np.stack([left, right], axis=1)
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
    out = os.path.join(ROOT, "build", "mix_v3.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    for name, sig in (("music", music_d), ("sfx", sfx_d), ("vo", vo)):
        p = os.path.join(ROOT, "build", f"v3_stem_{name}.wav")
        write_wav(p, sig, ch=2)
    rms = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
    print("stem rms dB: music %.1f sfx %.1f vo(active) %.1f" % (
        rms(music_d), rms(sfx_d),
        20 * np.log10(np.sqrt(np.mean(vo[np.abs(vo) > 1e-4] ** 2))) + 1e-9))
    print("wrote", out, "peak", round(float(np.max(np.abs(mix))), 3))


if __name__ == "__main__":
    main()
