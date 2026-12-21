# vibe-film 工程模板（纽约版 v7 定稿源码）

60 秒 / 1920×1080 / 30fps / 28 镜城市宣传短片，纯 numpy + Pillow 逐帧渲染，ffmpeg 编码。
v7 = 虚拟无人机运镜 + 切点速度接力（ease in→out 运动交接）+ 单一自然男声（edge-tts + 拟人后期）+ 22 句全唯一旁白（母题换词回扣、首尾呼应不重句）。

## 跑起来

```powershell
pip install -r requirements.txt
# 1) 生成配音（单一固定音色 + 逐句 rate/pitch 情绪分层）
python build\tts_edge.py            # 全部；只重录某句：python build\tts_edge.py 18 20
# 2) 混音出总混音与三条分轨
python build\make_audio_v4.py       # -> build/mix_v4.wav + build/v4_stem_{music,sfx,vo}.wav
# 3) 渲染（音频先出，画面时长服从配音节奏）
python -m film.render --out build/video.mp4 --wav build/mix_v4.wav
# 单帧预览 / 镜头覆盖校验
python -m film.render --preview 0,861,1200
python -m film.camera
# 段渲染（帧号全局，end 不含）
python -m film.render --out build/seg.mp4 --start 837 --end 900
```

## 改编清单

1. `film/timeline.py`：SHOTS 分镜表（fn/t0/t1/en/cn/c0/c1）+ 中英字幕 + 旁白文案。
2. `film/scenes_a.py / scenes_b.py / scenes_c.py`：每镜一个 `sXX(lt, d, fi)`，返回 RGB 数组。
3. `film/parts.py / landmarks.py`：可复用部件与地标，按新城市替换。
4. `film/gfx.py`：顶部 `FONT_DIR` 字体目录（默认 `C:\Windows\Fonts`，macOS/Linux 必改）。
5. `film/camera.py`：每镜一条连续运镜 `CAM["sXX"] = _spec(z0,z1,cx0,cx1,cy0,cy1,r0,r1,ease,blur)`；相邻镜取景中心/zoom 交接、cy 在切点不反向，关键切点用 `ease="in"`→`ease="out"` 做速度接力（v7：s05→s06、s11→s12、s14→s15、s17→s18、s22→s23）；改完先 `python -m film.camera` 校验视窗不越界。
6. `build/tts_edge.py`：LINES 表（编号/文案/rate/pitch），固定 VOICE=`zh-CN-YunjianNeural`；输出 `build/vo_edge/vo_XX.wav`。
7. `build/make_audio_v4.py`：FIT 表（编号、起点秒、时长上限）+ vo_fx 拟人后期 + 呼吸气声 + 环境声/冲击音效，输出总混音与三条分轨。
8. `build/make_audio.py`：配乐/音效合成（120BPM 电子管弦 + 雨/地铁/心跳）。

## 注意

- 帧间不得有共享可变状态（多进程渲染）；随机纹理由帧号做种子。
- 运镜只走 `camera.py`：smootherstep 缓入缓出、亚像素双三次仿射；禁止 sin 摇摆、往复浮动、手持噪声；旋转/平移后视窗必须留在源帧内（`apply_cam` 会断言）。
- 文案：整片旁白每句唯一，母题用换词回扣（不要整句复读）；改文案同步三处：`film/timeline.py`、`build/tts_edge.py` LINES、`build/make_audio_v4.py` FIT；每句自然时长必须 ≤ FIT 上限（atempo 保持 1.00）。
- 字幕在相机变换之后绘制（屏幕空间固定），不会随镜头漂移/缩放。
- 单镜返修用段渲染 + ffmpeg trim/concat 替换，音频 `-c:a copy`。
- 更多参数与根因分析见 Skill 的 references/craft.md。
