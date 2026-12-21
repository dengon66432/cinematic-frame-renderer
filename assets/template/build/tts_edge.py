# -*- coding: utf-8 -*-
"""v7 narration: one consistent deep male voice (edge-tts zh-CN-YunjianNeural),
per-line delivery rate/pitch for a natural storytelling contour, saved to
build/vo_edge/vo_XX.wav (44.1k mono). Every line is unique — no sentence is
repeated — and lines hand off to each other like a single spoken paragraph.
"""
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
    ("01", "街角见。", "-6%", "-2Hz"),
    ("02", "哪个街角？", "-2%", "+2Hz"),
    ("03", "纽约的街角。", "-4%", "+0Hz"),
    ("04", "等夕阳沉进河面。", "-6%", "-1Hz"),
    ("05", "抬头看，楼群把天越推越高。", "+0%", "+2Hz"),
    ("06", "欢迎来到纽约！", "+4%", "+3Hz"),
    ("07", "两条河，守着一颗不睡的心。", "-3%", "-1Hz"),
    ("08", "上了八十六楼，脚下还是街。", "-2%", "+0Hz"),
    ("09", "低音直往脚底钻。", "+0%", "+1Hz"),
    ("10", "芝士拉出长长的丝。", "-2%", "+0Hz"),
    ("11", "雨打湿了袖口。", "-4%", "-1Hz"),
    ("12", "说好只待一会儿。", "-4%", "+0Hz"),
    ("13", "现在却舍不得走了。", "-6%", "-1Hz"),
    ("14", "那就出发！", "+5%", "+3Hz"),
    ("15", "海风迎面，船正靠岸。", "-4%", "+0Hz"),
    ("16", "落日把天染红。", "-4%", "-1Hz"),
    ("17", "楼尖，快够到云了。", "-2%", "+1Hz"),
    ("18", "一栋接一栋，往上长。", "+1%", "+2Hz"),
    ("19", "整座城在脚下。", "+0%", "+0Hz"),
    ("20", "两条河，还在奔流。", "-3%", "+0Hz"),
    ("21", "你听，它还在跳。", "-6%", "-2Hz"),
    ("22", "还是这个街角。", "-6%", "-2Hz"),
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
