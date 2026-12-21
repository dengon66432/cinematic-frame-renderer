# -*- coding: utf-8 -*-
"""v6 narration: one consistent deep male voice (edge-tts zh-CN-YunjianNeural),
per-line delivery rate for emotional contour, saved to build/vo_edge/vo_XX.wav (44.1k mono)."""
import asyncio
import os
import subprocess
import sys

import edge_tts
import imageio_ffmpeg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build", "vo_edge")
os.makedirs(OUT, exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()

VOICE = "zh-CN-YunjianNeural"

# id, text, rate, pitch
LINES = [
    ("01", "街角见。", "-10%", "-2Hz"),
    ("02", "哪个街角？", "-6%", "-1Hz"),
    ("03", "纽约的街角。", "-8%", "-1Hz"),
    ("04", "等太阳落下。", "-6%", "-1Hz"),
    ("05", "向上，向上，这座城市往上升。", "-2%", "+0Hz"),
    ("06", "欢迎来到纽约！", "+2%", "+2Hz"),
    ("07", "两河之间，同一个心跳。", "-6%", "-1Hz"),
    ("08", "上了八十六楼，脚下还是街。", "-4%", "+0Hz"),
    ("09", "低音震着脚底。", "-2%", "+1Hz"),
    ("10", "唇边还沾着芝士。", "-4%", "+0Hz"),
    ("11", "雨打湿了衣袖。", "-4%", "+0Hz"),
    ("12", "说好只待一会儿。", "-5%", "+0Hz"),
    ("13", "现在却舍不得走了。", "-8%", "-1Hz"),
    ("14", "那就出发！", "+2%", "+2Hz"),
    ("15", "欢迎来到纽约！", "+2%", "+2Hz"),
    ("16", "太阳落下。", "-4%", "+0Hz"),
    ("17", "整座城往上升。", "-2%", "+1Hz"),
    ("18", "向上，整座城往上升。", "+0%", "+1Hz"),
    ("19", "欢迎来到纽约！", "+2%", "+2Hz"),
    ("20", "两河之间，一个心跳。", "-5%", "-1Hz"),
    ("21", "扑通，扑通。", "-8%", "-2Hz"),
    ("22", "街角见。", "-12%", "-2Hz"),
]


async def synth_one(vid, text, rate, pitch):
    mp3 = os.path.join(OUT, f"vo_{vid}.mp3")
    wav = os.path.join(OUT, f"vo_{vid}.wav")
    if not os.path.exists(mp3):
        com = edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch)
        await com.save(mp3)
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", mp3,
                    "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", wav], check=True)


async def main():
    only = sys.argv[1:]
    for vid, text, rate, pitch in LINES:
        if only and vid not in only:
            continue
        await synth_one(vid, text, rate, pitch)
        print("ok", vid, text)


if __name__ == "__main__":
    asyncio.run(main())
