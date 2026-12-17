# vibe-film 工程模板（纽约版定稿源码）

60 秒 / 1920×1080 / 30fps / 28 镜城市宣传短片，纯 numpy + Pillow 逐帧渲染，ffmpeg 编码。

## 跑起来

```powershell
pip install -r requirements.txt
# 渲染（音频需先生成，见下）
python -m film.render --out build/video.mp4 --wav build/mix_v3.wav
# 单帧预览
python -m film.render --preview 0,861,1200
# 段渲染（帧号全局，end 不含）
python -m film.render --out build/seg.mp4 --start 837 --end 900
```

## 改编清单

1. `film/timeline.py`：SHOTS 分镜表（fn/t0/t1/en/cn/c0/c1），DURATION 总时长。
2. `film/scenes_a.py / scenes_b.py / scenes_c.py`：每镜一个 `sXX(lt, d, fi)`，返回 RGB 数组。
3. `film/parts.py / landmarks.py`：可复用部件与地标，按新城市替换。
4. `film/gfx.py`：顶部 `FONT_DIR` 字体目录（默认 `C:\Windows\Fonts`，macOS/Linux 必改）。
5. `build/make_audio.py`：配乐/音效合成（120BPM 电子管弦 + 雨/地铁/心跳）。
6. `build/make_audio_v3.py`：FIT 配音对位表（句号、源文件、起点秒、时长上限），输出总混音与三条分轨。
7. `build/fetch_vo.py`：配音下载示例；URL 为本项目示例且会过期，换成自己 text_to_audio_plus 生成的音频地址。

## 注意

- 帧间不得有共享可变状态（多进程渲染）；随机纹理由帧号做种子。
- 相机只允许亚像素仿射极缓推近；不要加整数裁剪、sin 摇摆、往复浮动。
- 单镜返修用段渲染 + ffmpeg trim/concat 替换，音频 `-c:a copy`。
- 更多参数与根因分析见 Skill 的 references/craft.md。
