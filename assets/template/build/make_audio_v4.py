# -*- coding: utf-8 -*-
"""v6 soundtrack:
 - narration: one consistent neural voice (build/vo_edge), per-line EQ / compression /
   plate / breath mastering chain so it stops sounding like a dry TTS readout
 - L-cut / J-cut placement so sentences carry over picture cuts
 - music + richer sound design (whooshes, altitude wind, sub impacts)
Outputs build/mix_v4.wav and three stems (v4_stem_music / sfx / vo).
"""
import os
import sys
import wave

import numpy as np
import scipy.signal as sg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_audio as A

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = A.SR
N = A.N
VODIR = os.path.join(ROOT, "build", "vo_edge")

# vid, start time, max allowed duration (None = keep natural)
FIT = [
    ("01", 0.35, 1.30), ("02", 2.08, 1.55),
    ("03", 4.55, 1.95), ("04", 6.92, 1.80),
    ("05", 8.95, 3.10), ("06", 12.80, 1.75),
    ("07", 15.05, 2.50), ("08", 21.10, 2.55),
    ("09", 25.92, 1.75), ("10", 27.95, 1.95),
    ("11", 30.12, 1.80), ("12", 32.20, 1.75),
    ("13", 34.30, 2.00), ("14", 38.55, 1.30),
    ("15", 42.25, 2.40), ("16", 45.08, 1.45),
    ("17", 46.62, 1.72), ("18", 48.40, 2.08),
    ("19", 50.56, 1.46), ("20", 52.08, 1.78),
    ("21", 54.12, 1.50), ("22", 58.08, 1.30),
]

# subtle breath before these lines (vid -> gain dB rel. to active speech rms)
BREATH_AT = {"05": -25.0, "07": -26.5, "08": -26.0, "14": -24.0, "15": -26.0, "19": -26.0, "22": -27.0}


# --------------------------------------------------------------------- utils
def read_wav(path):
    return A.read_wav(path)


def write_wav(path, x, ch=1):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    if ch == 2 and x.ndim == 1:
        pcm = np.stack([pcm, pcm], axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def bfilt(x, kind, fc, order=2):
    wn = np.atleast_1d(np.asarray(fc, np.float64)) / (SR / 2.0)
    b, a = sg.butter(order, wn if len(wn) > 1 else wn[0], btype=kind, output="ba")
    return sg.lfilter(b, a, x).astype(np.float32)


def trim_edges(x, th=0.006):
    idx = np.where(np.abs(x) > th)[0]
    if not len(idx):
        return x
    a = max(0, idx[0] - int(0.012 * SR))
    b = min(len(x), idx[-1] + int(0.045 * SR))
    y = x[a:b].copy()
    fi = int(0.006 * SR)
    fo = int(0.03 * SR)
    if len(y) > fi + fo:
        y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
        y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    return y


def tighten_silence(x, th=0.008, max_gap=0.34, keep=0.16):
    """Shorten over-long internal pauses (keeps the natural micro-pauses)."""
    above = np.abs(x) > th
    if not above.any():
        return x
    runs = []
    i, n = 0, len(x)
    while i < n:
        if not above[i]:
            j = i
            while j < n and not above[j]:
                j += 1
            runs.append((i, j)); i = j
        else:
            i += 1
    out, prev = [], 0
    for (a, b) in runs:
        if (b - a) / SR > max_gap and a > 0 and b < n:
            out.append(x[prev:a]); out.append(x[a:a + int(keep * SR)]); prev = b
    out.append(x[prev:])
    return np.concatenate(out) if out else x


def atempo(x, ratio):
    """Tempo change without pitch shift, via ffmpeg (same as v3)."""
    if abs(ratio - 1.0) < 0.015:
        return x
    import subprocess
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    fin = os.path.join(ROOT, "build", "vo_fit", "_tmp_in.wav")
    fout = os.path.join(ROOT, "build", "vo_fit", "_tmp_out.wav")
    write_wav(fin, x)
    filt = f"atempo={ratio:.4f}" if ratio <= 2.0 else f"atempo=2.0,atempo={ratio/2:.4f}"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", fin, "-af", filt,
                    "-ac", "1", "-ar", "44100", fout], check=True)
    y = read_wav(fout)
    os.remove(fin); os.remove(fout)
    return y


# --------------------------------------------------------------------- voice fx
def plate_ir(dur=0.42, decay=9.0, seed=7):
    n = int(SR * dur)
    rng = np.random.default_rng(seed)
    t = np.arange(n, dtype=np.float32) / SR
    ir = rng.standard_normal(n).astype(np.float32) * np.exp(-t * decay)
    ir = bfilt(ir, "low", 5200.0, 2)
    ir = bfilt(ir, "high", 220.0, 2)
    pre = int(0.014 * SR)
    ir = np.concatenate([np.zeros(pre, np.float32), ir])
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    return ir


_PLATE = None


def vo_fx(x):
    """Studio chain: HPF -> warm low shelf -> de-harsh -> air -> compression ->
    gentle saturation -> short plate -> loudness target."""
    global _PLATE
    x = x - np.mean(x)
    x = bfilt(x, "high", 72.0, 2)
    # warm low shelf (+2 dB @ <150 Hz)
    low = bfilt(x, "low", 150.0, 2)
    x = x + 0.26 * low
    # de-harsh dip around 3.4 kHz
    br = bfilt(x, "band", [2500.0, 4600.0], 2)
    x = x - 0.20 * br
    # air shelf
    hi = bfilt(x, "high", 6500.0, 2)
    x = x + 0.22 * hi

    # ---- soft-knee compressor on 5 ms RMS frames
    hop = int(0.005 * SR)
    win = int(0.020 * SR)
    sq = np.convolve(x ** 2, np.ones(win, np.float32) / win, mode="same")
    lvl = 10 * np.log10(sq + 1e-12)
    thr, ratio = -22.0, 3.2
    over = np.clip(lvl - thr, 0, None)
    gr = -(1.0 - 1.0 / ratio) * over
    k = int(0.035 * SR)
    gr = np.convolve(gr, np.ones(k, np.float32) / k, mode="same")
    x = x * (10 ** (gr / 20.0)).astype(np.float32)

    # makeup + gentle tape-ish saturation
    pk = float(np.max(np.abs(x))) + 1e-9
    x = x / pk
    x = np.tanh(x * 1.6) / np.tanh(1.6)

    # ---- short plate blend (keeps it dry-dominant, adds air around the voice)
    if _PLATE is None:
        _PLATE = plate_ir()
    wet = sg.fftconvolve(x, _PLATE)[:len(x)].astype(np.float32)
    x = x + 0.10 * wet
    x = bfilt(x, "high", 70.0, 2)

    act = x[np.abs(x) > 0.01]
    if len(act):
        rms = float(np.sqrt(np.mean(act ** 2))) + 1e-9
        x = x * (10 ** (-18.0 / 20) / rms)
    pk = float(np.max(np.abs(x))) + 1e-9
    if pk > 0.95:
        x = x * (0.95 / pk)
    return x.astype(np.float32)


def make_breath(seed=1, dur=0.26, peak_gain=1.0):
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    nz = rng.standard_normal(n).astype(np.float32)
    nz = bfilt(nz, "band", [520.0, 3800.0], 2)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.sin(np.minimum(1.0, t / (dur * 0.6)) * np.pi / 2) ** 1.6
    env *= np.cos(np.clip((t - dur * 0.55) / (dur * 0.45), 0, 1) * np.pi / 2) ** 1.5
    z = nz * env
    z /= (np.sqrt(np.mean(z ** 2)) + 1e-9)
    return (z * peak_gain).astype(np.float32)


def fit_line(vid, max_dur):
    x = read_wav(os.path.join(VODIR, f"vo_{vid}.wav"))
    x = trim_edges(x)
    x = tighten_silence(x)
    natural = len(x) / SR
    ratio = 1.0
    if max_dur is not None and natural > max_dur:
        ratio = natural / max_dur
        x = atempo(x, ratio)
    print(f"{vid}: natural={natural:.2f}s atempo={ratio:.2f} final={len(x)/SR:.2f}s")
    return x


def build_vo():
    out = np.zeros(N, np.float32)
    env = np.zeros(N, np.float32)
    for (vid, start, max_dur) in FIT:
        raw = fit_line(vid, max_dur)
        fx = vo_fx(raw)
        fx_dur = len(fx) / SR
        # optional soft inhale right before the phrase
        if vid in BREATH_AT:
            act = fx[np.abs(fx) > 0.01]
            sp_rms = float(np.sqrt(np.mean(act ** 2))) + 1e-9
            g = sp_rms * (10 ** (BREATH_AT[vid] / 20.0))
            br = make_breath(seed=int(vid) + 40, dur=0.27, peak_gain=g)
            b_start = max(0.0, start - 0.30)
            A.place(out, br, b_start, 1.0)
        A.place(out, fx, start, 1.0)
        A.place(env, np.ones(len(fx), np.float32), start, 1.0)
        print(f"   placed {vid} @ {start:.2f} -> {start + fx_dur:.2f}")
    k = int(SR * 0.12)
    env = np.convolve(env, np.ones(k, np.float32) / k, mode="same")
    return out, np.clip(env, 0, 1)


# --------------------------------------------------------------------- extra sfx
def extra_sfx():
    sfx = np.zeros(N, np.float32)
    rng = np.random.default_rng(77)

    def whoosh(dur, f_lo, f_hi, rising=True, seed=0):
        """Filtered noise sweep with a smooth swelled envelope."""
        n = int(SR * dur)
        r = np.random.default_rng(seed)
        nz = r.standard_normal(n).astype(np.float32)
        # simple time-varying band via two fixed bands crossfaded
        lo = bfilt(nz, "band", [f_lo * 0.6, f_lo * 2.2], 2)
        hi = bfilt(nz, "band", [f_hi * 0.6, f_hi * 2.0], 2)
        t = np.linspace(0, 1, n, dtype=np.float32)
        if rising:
            mix = t
            env = t ** 2.2 * np.clip((1 - t) / 0.10, 0, 1)
        else:
            mix = 1 - t
            env = np.clip(t / 0.08, 0, 1) * (1 - t) ** 1.8
        sig = lo * (1 - mix) + hi * mix
        return (sig * env).astype(np.float32)

    def wind_bed(a, b, gain, seed=0):
        n = int(SR * (b - a))
        r = np.random.default_rng(seed)
        nz = r.standard_normal(n).astype(np.float32)
        w = bfilt(nz, "band", [140.0, 1100.0], 2)
        t = np.linspace(0, 1, n, dtype=np.float32)
        env = np.clip(np.minimum(t / 0.25, (1 - t) / 0.25), 0, 1) ** 1.2
        # slow gusting
        gust = 0.72 + 0.28 * np.sin(2 * np.pi * (0.6 * (b - a)) * t + seed)
        A.place(sfx, (w * env * gust).astype(np.float32), a, gain)
        return sfx

    # risers / whooshes into major picture transitions
    A.place(sfx, whoosh(0.75, 180, 1400, True, 1), 3.25, 0.38)     # -> title card 4.0
    A.place(sfx, whoosh(0.55, 220, 1600, True, 2), 12.05, 0.34)    # -> Times Square 12.6
    A.place(sfx, whoosh(0.60, 160, 1200, False, 3), 14.90, 0.38)   # release into aerial 14.9
    A.place(sfx, whoosh(0.75, 150, 1300, True, 4), 37.75, 0.42)    # -> GO! 38.5
    A.place(sfx, whoosh(0.70, 140, 1200, True, 5), 41.50, 0.36)    # -> ferry / final chorus 42.2
    A.place(sfx, whoosh(0.90, 160, 1500, True, 6), 54.70, 0.40)    # -> drone show 55.6
    A.place(sfx, whoosh(1.20, 200, 1500, False, 7), 55.60, 0.30)   # drone show shimmer out

    # altitude wind for the aerial / high-altitude shots (very low in the mix)
    wind_bed(14.95, 17.20, 0.22, 11)     # two rivers aerial
    wind_bed(21.00, 23.80, 0.16, 12)     # street canyon
    wind_bed(46.60, 48.40, 0.16, 13)     # glass tower
    wind_bed(48.40, 50.50, 0.18, 14)     # twin towers
    wind_bed(52.00, 53.80, 0.20, 15)     # two rivers orbit

    # sub impacts on the big cuts
    for tt, g in ((4.0, 0.55), (38.5, 0.75), (42.2, 0.60), (55.6, 0.65)):
        n = int(SR * 0.9)
        t = np.arange(n, dtype=np.float32) / SR
        f = 44 + 36 * np.exp(-t * 18)
        ph = np.cumsum(f) / SR
        sub = (np.sin(2 * np.pi * ph) * np.exp(-t * 3.6)).astype(np.float32)
        A.place(sfx, sub, tt, g)
    return sfx


def main():
    print("building score / sfx ...")
    sc = A.build_score()
    sfx = A.build_sfx()
    extra = extra_sfx()
    print("fitting narration ...")
    vo, venv = build_vo()

    music = (sc["drums"] * 0.46 + sc["bass"] * 0.50 + sc["arp"] * 0.22 +
             sc["pad"] * 0.30 + sc["strings"] * 0.26)
    duck = (1.0 - 0.58 * venv)
    music_d = music * duck
    sfx_all = sfx + extra * 1.35
    sfx_d = sfx_all * 0.46 * duck

    # balance bed to -24 dBFS RMS (same bus gain as v3)
    k = 10 ** (-24.0 / 20) / (float(np.sqrt(np.mean((music_d + sfx_d) ** 2))) + 1e-9)
    t = A.t_arr(N)
    shape = np.clip(np.minimum(1.0, t / 1.2), 0, 1) * np.clip((A.DUR - t) / 2.0, 0, 1) ** 0.7
    music_d = music_d * k * shape
    sfx_d = sfx_d * k * shape

    vo = np.tanh(vo * 1.25) / np.tanh(1.25)
    act = vo[np.abs(vo) > 1e-4]
    vo = vo * (10 ** (-18.0 / 20) / (float(np.sqrt(np.mean(act ** 2))) + 1e-9))

    bed = music_d + sfx_d
    mix = bed + vo
    mix_t = np.tanh(mix * 1.10) * 0.92
    peak = float(np.max(np.abs(mix_t))) or 1.0
    mix_t *= 0.89 / peak

    # stereo: width on the bed only, narration stays dead centre
    d = int(SR * 0.011)
    right = np.concatenate([np.zeros(d, np.float32), bed[:-d]]) * 0.96 + bed * 0.04
    scale = 0.89 / peak
    left = (np.tanh((bed + vo) * 1.10) * 0.92) * scale
    right = (np.tanh((right + vo) * 1.10) * 0.92) * scale
    st = np.stack([left, right], axis=1)
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
    out = os.path.join(ROOT, "build", "mix_v4.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    for name, sig in (("music", music_d), ("sfx", sfx_d), ("vo", vo)):
        write_wav(os.path.join(ROOT, "build", f"v4_stem_{name}.wav"), sig, ch=2)
    rms = lambda q: 20 * np.log10(np.sqrt(np.mean(q ** 2)) + 1e-9)
    va = vo[np.abs(vo) > 1e-4]
    print("stem rms dB: music %.1f sfx %.1f vo(active) %.1f" % (rms(music_d), rms(sfx_d), rms(va)))
    print("wrote", out, "peak", round(float(np.max(np.abs(mix_t))), 3), "vo peak", round(float(np.max(np.abs(vo))), 3))


if __name__ == "__main__":
    main()
