# -*- coding: utf-8 -*-
"""Download the 22 natural-voice narration lines and normalise to 44.1k mono wav.

NOTE: these URLs are the New York example and may expire. Replace with your own
text_to_audio_plus results for a new project.
"""
import os
import subprocess
import urllib.request
import wave

import imageio_ffmpeg
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build", "vo_natural")
os.makedirs(OUT, exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()

URLS = {
    "01": "https://aka.doubaocdn.com/s/7e2Vj6fNl2",
    "02": "https://aka.doubaocdn.com/s/dCENVg7BEn",
    "03": "https://aka.doubaocdn.com/s/ZUHwRwJZ6n",
    "04": "https://aka.doubaocdn.com/s/RQUXePJcmU",
    "05": "https://aka.doubaocdn.com/s/New7NSFQHJ",
    "06": "https://aka.doubaocdn.com/s/VXweZUG0Bv",
    "07": "https://aka.doubaocdn.com/s/Dtp8Np05ga",
    "08": "https://aka.doubaocdn.com/s/pXRmrgQjeU",
    "09": "https://aka.doubaocdn.com/s/tPbHZv9IX3",
    "10": "https://aka.doubaocdn.com/s/cpOBc6nYlg",
    "11": "https://aka.doubaocdn.com/s/gHL55f2j5P",
    "12": "https://aka.doubaocdn.com/s/8hV57igYz3",
    "13": "https://aka.doubaocdn.com/s/70RdaLNWRj",
    "14": "https://aka.doubaocdn.com/s/7VVh3nFzZF",
    "15": "https://aka.doubaocdn.com/s/KuZvZzuePI",
    "16": "https://aka.doubaocdn.com/s/nGyDKFcOfN",
    "17": "https://aka.doubaocdn.com/s/PxqRoTg1Qb",
    "18": "https://aka.doubaocdn.com/s/k2yEbz6XnG",
    "19": "https://aka.doubaocdn.com/s/OV2Vl1cDOx",
    "20": "https://aka.doubaocdn.com/s/TsfXVUR60O",
    "21": "https://aka.doubaocdn.com/s/BKVYLOsVsW",
    "22": "https://aka.doubaocdn.com/s/XRyf2TU7XU",
}

for vid, url in URLS.items():
    raw = os.path.join(OUT, f"vo_{vid}_dl.bin")
    dst = os.path.join(OUT, f"vo_{vid}.wav")
    if not os.path.exists(dst):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r, open(raw, "wb") as f:
            f.write(r.read())
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", raw,
                        "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", dst], check=True)
        os.remove(raw)
    with wave.open(dst, "rb") as w:
        n = w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float32) / 32768.0
    idx = np.where(np.abs(x) > 0.008)[0]
    speech = (idx[-1] - idx[0]) / 44100 if len(idx) else 0.0
    print(f"{vid}: total={n/44100:4.2f}s speech={speech:4.2f}s peak={float(np.max(np.abs(x))):.2f}")
print("done ->", OUT)
