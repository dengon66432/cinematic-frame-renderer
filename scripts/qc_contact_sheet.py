# -*- coding: utf-8 -*-
"""QC contact sheets from an arbitrary mp4.

Usage:
  python qc_contact_sheet.py <video.mp4> <out_dir> [t1 t2 ...]
Default sample times cover a 60s / 28-shot short. Writes sheet0.png / sheet1.png
(4 columns, 480x270 tiles) plus the individual frames.
"""
import os
import subprocess
import sys

import imageio_ffmpeg
from PIL import Image

DEFAULT_TIMES = [1, 3, 5.5, 7.8, 10, 13, 16, 18, 20, 22, 24.5, 27, 29, 31,
                 33, 35, 37, 39, 41, 43, 45, 47.5, 49, 51, 52.8, 54.6, 56.5, 59]


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    times = [float(x) for x in sys.argv[3:]] or DEFAULT_TIMES
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    os.makedirs(out, exist_ok=True)
    imgs = []
    for i, tt in enumerate(times):
        p = os.path.join(out, f"f_{i:02d}_{tt:g}s.png")
        subprocess.run([ff, "-y", "-loglevel", "error", "-ss", f"{tt:.2f}",
                        "-i", src, "-frames:v", "1", p], check=True)
        imgs.append(Image.open(p).convert("RGB"))
    tw, th, cols, per = 480, 270, 4, 14
    for s in range((len(imgs) + per - 1) // per):
        part = imgs[s * per:(s + 1) * per]
        rows = (len(part) + cols - 1) // cols
        canvas = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
        for i, im in enumerate(part):
            canvas.paste(im.resize((tw, th), Image.LANCZOS),
                         ((i % cols) * tw, (i // cols) * th))
        cp = os.path.join(out, f"sheet{s}.png")
        canvas.save(cp)
        print("wrote", cp)


if __name__ == "__main__":
    main()
