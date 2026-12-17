# -*- coding: utf-8 -*-
"""Build the soundtrack: synthesized score + SFX + narration -> build/mix.wav"""
import os
import sys
import wave
import numpy as np

SR = 44100
DUR = 60.0
N = int(SR * DUR)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BPM = 120.0
BEAT = 60.0 / BPM          # 0.5 s
BAR = BEAT * 4             # 2.0 s

rng = np.random.default_rng(2024)


def t_arr(n):
    return np.arange(n, dtype=np.float32) / SR


def midi(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def place(buf, sig, start, gain=1.0):
    i = int(start * SR)
    if i >= len(buf) or i + len(sig) <= 0:
        return
    j = min(len(buf), i + len(sig))
    k = max(0, -i)
    buf[i + k:j] += sig[k:j - i] * gain


def env_ad(n, a, d, curve=3.0):
    t = t_arr(n)
    e = np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-np.maximum(0.0, t - a) * d)
    return (e ** (1.0 / curve)).astype(np.float32)


def saw(f, n, detune=0.0):
    t = t_arr(n)
    ph = (f * (1 + detune) * t) % 1.0
    return (2 * ph - 1).astype(np.float32)


def sine(f, n, phase=0.0):
    return np.sin(2 * np.pi * f * t_arr(n) + phase).astype(np.float32)


def lp(x, a=0.15):
    """one-pole low pass via recursive filter (vectorised with lfilter-free trick)."""
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):     # only used on short signals
        acc = acc + a * (x[i] - acc)
        y[i] = acc
    return y


def noise(n):
    return rng.standard_normal(n).astype(np.float32) * 0.5


# ------------------------------------------------------------------ instruments
def kick(gain=1.0):
    n = int(SR * 0.45)
    t = t_arr(n)
    f = 48 + 110 * np.exp(-t * 34)
    ph = np.cumsum(f) / SR
    body = np.sin(2 * np.pi * ph) * np.exp(-t * 7.5)
    click = noise(n) * np.exp(-t * 220) * 0.35
    return ((body + click) * gain).astype(np.float32)


def snare(gain=1.0):
    n = int(SR * 0.30)
    t = t_arr(n)
    nz = noise(n) * np.exp(-t * 20)
    tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 26) * 0.45
    return ((nz * 0.7 + tone) * gain).astype(np.float32)


def hat(gain=1.0, open_=False):
    n = int(SR * (0.16 if open_ else 0.06))
    t = t_arr(n)
    nz = noise(n) - np.concatenate([[0], noise(n)[:-1]])  # crude high pass
    return (nz * np.exp(-t * (26 if open_ else 70)) * gain).astype(np.float32)


def bass_note(f, dur, gain=1.0):
    n = int(SR * dur)
    t = t_arr(n)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    e = np.minimum(1.0, t / 0.006) * np.exp(-t * 2.2)
    return (s * e * gain).astype(np.float32)


def pad_chord(notes, dur, gain=1.0):
    n = int(SR * dur)
    out = np.zeros(n, np.float32)
    for m in notes:
        f = midi(m)
        for dt in (-0.006, 0.0, 0.006):
            out += saw(f, n, dt) * 0.10
    t = t_arr(n)
    e = np.minimum(1.0, t / 0.55) * np.minimum(1.0, (dur - t) / 0.35)
    return (out * np.clip(e, 0, 1) * gain).astype(np.float32)


def pluck(f, gain=1.0, decay=9.0):
    n = int(SR * 0.5)
    t = t_arr(n)
    s = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t)
    return (s * np.exp(-t * decay) * gain).astype(np.float32)


def string_note(f, dur, gain=1.0):
    n = int(SR * dur)
    t = t_arr(n)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t)
    ph = np.cumsum(f * vib) / SR
    s = np.sin(2 * np.pi * ph) + 0.25 * np.sin(4 * np.pi * ph)
    e = np.minimum(1.0, t / 0.10) * np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.18))
    return (s * e * gain).astype(np.float32)


# ------------------------------------------------------------------ harmony
CH = {
    "Am": dict(notes=[57, 60, 64, 69], root=33),
    "F":  dict(notes=[53, 57, 60, 65], root=29),
    "C":  dict(notes=[55, 60, 64, 67], root=36),
    "G":  dict(notes=[55, 59, 62, 67], root=31),
}
PROG = ["Am", "F", "C", "G"] * 8   # 32 bars available


def section(bar):
    """Return (drums, bass, arp, pad, strings) gains for a bar index."""
    if bar < 3:                    # intro
        return (0.0, 0.0, 0.70, 1.65, 0.0)
    if bar < 11:                   # verse
        return (0.75, 0.85, 0.70, 0.65, 0.0)
    if bar < 17:                   # chorus
        return (1.0, 1.0, 0.85, 0.75, 0.85)
    if bar < 19:                   # breakdown
        return (0.15, 0.35, 0.45, 0.95, 0.55)
    if bar < 27:                   # final chorus
        return (1.0, 1.0, 0.95, 0.80, 1.0)
    return (0.3, 0.5, 0.5, 0.9, 0.7)   # outro


def build_score():
    n = N
    drums = np.zeros(n, np.float32)
    bass = np.zeros(n, np.float32)
    arp = np.zeros(n, np.float32)
    pad = np.zeros(n, np.float32)
    strings = np.zeros(n, np.float32)

    nbars = int(DUR / BAR)
    for b in range(nbars):
        t0 = b * BAR
        g = section(b)
        ch = CH[PROG[b]]
        # pad
        place(pad, pad_chord(ch["notes"], BAR * 1.02, 1.0), t0, g[3])
        # bass: 8th notes
        if g[1] > 0:
            for k in range(8):
                f = midi(ch["root"] + (12 if k % 4 == 3 else 0))
                place(bass, bass_note(f, BEAT * 0.5, 1.0), t0 + k * BEAT * 0.5, g[1])
        # arp: 16ths cycling chord tones
        if g[2] > 0:
            tones = ch["notes"] + [m + 12 for m in ch["notes"][:2]]
            for k in range(16):
                m = tones[k % len(tones)] + 12
                place(arp, pluck(midi(m), 1.0, 11.0), t0 + k * BEAT * 0.25, g[2] * 0.5)
        # drums
        if g[0] > 0:
            for beat in range(4):
                bt = t0 + beat * BEAT
                if beat in (0, 2):
                    place(drums, kick(1.0), bt, g[0])
                if beat in (1, 3):
                    place(drums, snare(0.8), bt, g[0])
                for h in range(2):
                    place(drums, hat(0.30, open_=(beat == 3 and h == 1)), bt + h * BEAT * 0.5, g[0])
        # strings: simple anthemic line on chorus bars
        if g[4] > 0:
            mel = [ch["notes"][0] + 12, ch["notes"][2] + 12, ch["notes"][1] + 12, ch["notes"][3]]
            for k, m in enumerate(mel):
                place(strings, string_note(midi(m), BEAT, 1.0), t0 + k * BEAT, g[4] * 0.42)

    # riser into the first chorus (bar 9 -> 10)
    n_riser = int(SR * 2.0)
    t = t_arr(n_riser)
    nz = noise(n_riser)
    sweep = np.sin(2 * np.pi * (200 + 1400 * (t / 2.0) ** 2) * t) * 0.25
    place(drums, ((nz * 0.5 + sweep) * (t / 2.0) ** 2).astype(np.float32), 18.0, 0.55)

    # impacts on section changes
    for tt in (4.0, 20.0, 38.5, 46.6, 55.6):
        place(drums, kick(1.2 if tt == 38.5 else 1.6), tt, 1.0)
        if tt == 38.5:
            continue
        n_c = int(SR * 1.2)
        tc = t_arr(n_c)
        crash = (noise(n_c) * np.exp(-tc * 3.2)).astype(np.float32)
        place(drums, crash, tt, 0.22)

    # simple reverb (a few taps)
    def verb(x, taps=((0.021, 0.30), (0.037, 0.22), (0.055, 0.14), (0.079, 0.09))):
        y = x.copy()
        for d, g in taps:
            k = int(d * SR)
            y[k:] += x[:-k] * g
        return y

    for name in ("pad", "strings", "arp"):
        pass
    return dict(drums=drums, bass=bass, arp=verb(arp), pad=verb(pad), strings=verb(strings))


def build_sfx():
    """Rain, subway rumble, heartbeat, city hum."""
    sfx = np.zeros(N, np.float32)

    # rain beds (shots 2, 15, 16)
    for (a, b, g) in ((1.8, 4.2, 0.16), (30.0, 36.6, 0.13)):
        n = int(SR * (b - a))
        nz = noise(n)
        # band-ish shaping: difference twice for hiss
        hi = nz - np.concatenate([[0], nz[:-1]])
        hi = hi - np.concatenate([[0], hi[:-1]])
        e = np.minimum(1.0, t_arr(n) / 0.4) * np.minimum(1.0, (b - a - t_arr(n)) / 0.5)
        place(sfx, (hi * 0.5 * np.clip(e, 0, 1)).astype(np.float32), a, g)

    # subway rumble + screech (shots 9, 11, 12)
    for (a, b, g) in ((19.2, 21.0, 0.30), (23.8, 25.9, 0.22), (25.9, 27.9, 0.34)):
        n = int(SR * (b - a))
        t = t_arr(n)
        rumble = np.sin(2 * np.pi * 42 * t) * 0.5 + np.sin(2 * np.pi * 57 * t) * 0.25
        rumble += noise(n) * 0.22
        e = np.minimum(1.0, t / 0.3) * np.minimum(1.0, (b - a - t) / 0.3)
        place(sfx, (rumble * np.clip(e, 0, 1)).astype(np.float32), a, g)

    # heartbeat (shot 26)
    for bt in (54.05, 54.35, 54.75, 55.05, 55.45):
        place(sfx, kick(1.4), bt, 0.55)

    # ferry horn (shot 20)
    n_h = int(SR * 1.6)
    th = t_arr(n_h)
    horn = (np.sin(2 * np.pi * 146 * th) + 0.5 * np.sin(2 * np.pi * 220 * th)) * 0.25
    e = np.minimum(1.0, th / 0.15) * np.minimum(1.0, (1.6 - th) / 0.5)
    place(sfx, (horn * np.clip(e, 0, 1)).astype(np.float32), 42.4, 0.30)

    # crowd murmur in Times Square (shot 6)
    n_m = int(SR * 2.2)
    mur = noise(n_m) * 0.5
    mur = np.convolve(mur, np.ones(180, np.float32) / 180, mode="same")
    e = np.minimum(1.0, t_arr(n_m) / 0.5) * np.minimum(1.0, (2.2 - t_arr(n_m)) / 0.5)
    place(sfx, (mur * np.clip(e, 0, 1)).astype(np.float32), 12.6, 0.35)
    return sfx


# ------------------------------------------------------------------ narration
def read_wav(path):
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        sw = w.getsampwidth()
        fr = w.getframerate()
        raw = w.readframes(w.getnframes())
    assert sw == 2
    a = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    if fr != SR:
        n = int(len(a) * SR / fr)
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    return a


def build_vo():
    sys.path.insert(0, ROOT)
    from film.timeline import VO
    out = np.zeros(N, np.float32)
    env = np.zeros(N, np.float32)
    for (vid, start, rate) in VO:
        p = os.path.join(ROOT, "build", "vo_raw", f"vo_{vid}_r{rate}.wav")
        if not os.path.exists(p):
            print("missing", p)
            continue
        a = read_wav(p)
        # trim silence
        idx = np.where(np.abs(a) > 0.02)[0]
        if len(idx):
            a = a[max(0, idx[0] - 200): idx[-1] + 400]
        # loudness-normalise each line so every sentence reads equally
        pk = float(np.max(np.abs(a))) or 1.0
        a = a * (0.88 / pk)
        place(out, a, start, 1.0)
        place(env, np.ones(len(a), np.float32), start, 1.0)
    # smooth envelope for ducking
    k = int(SR * 0.12)
    env = np.convolve(env, np.ones(k, np.float32) / k, mode="same")
    return out, np.clip(env, 0, 1)


def main():
    print("building score...")
    sc = build_score()
    print("building sfx...")
    sfx = build_sfx()
    print("loading narration...")
    vo, venv = build_vo()

    music = (sc["drums"] * 0.46 + sc["bass"] * 0.50 + sc["arp"] * 0.22 +
             sc["pad"] * 0.30 + sc["strings"] * 0.26)
    music += sfx * 0.50
    # duck music under narration
    music *= (1.0 - 0.55 * venv)

    # ---- loudness targets: narration -18 dBFS RMS, bed -24 dBFS RMS
    vo = np.tanh(vo * 2.2) / np.tanh(2.2)
    act = vo[np.abs(vo) > 1e-4]
    vo = vo * (10 ** (-18.0 / 20) / (float(np.sqrt(np.mean(act ** 2))) + 1e-9))
    music = music * (10 ** (-24.0 / 20) / (float(np.sqrt(np.mean(music ** 2))) + 1e-9))

    # global shape
    t = t_arr(N)
    music *= np.clip(np.minimum(1.0, t / 1.2), 0, 1)
    music *= np.clip((DUR - t) / 2.0, 0, 1) ** 0.7

    mix = music + vo
    # gentle bus compression + soft clip
    mix = np.tanh(mix * 1.10) * 0.92
    peak = float(np.max(np.abs(mix))) or 1.0
    mix *= 0.89 / peak

    # stereo: slight width via short delay on one side
    d = int(SR * 0.011)
    left = mix
    right = np.concatenate([np.zeros(d, np.float32), mix[:-d]]) * 0.96 + mix * 0.04
    st = np.stack([left, right], axis=1)
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")

    out = os.path.join(ROOT, "build", "mix.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    # stems for QC
    for name, sig in (("music", music), ("vo", vo)):
        s = np.stack([sig, sig], axis=1)
        p = (np.clip(s, -1, 1) * 32767).astype("<i2")
        with wave.open(os.path.join(ROOT, "build", f"stem_{name}.wav"), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(p.tobytes())
    print("wrote", out, f"{DUR}s", "peak", round(float(np.max(np.abs(mix))), 3))


if __name__ == "__main__":
    main()
