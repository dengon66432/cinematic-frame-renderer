---
name: vibe-film
description: 把抖音爆款/参考短片改编成电影感城市宣传短片的纯代码逐帧渲染工作流（不依赖视频生成模型）。当用户要求"仿照这个视频做一个XX版""万物皆可Vibe""分析参考视频特点做自己的视频""用代码渲染短片"，或对此类成片提出"不够电影感/不够高级""镜头太晃/画面感不够强/加无人机运镜""声音太人机/前后关联""拆分音轨""只改某一镜"等返修时使用。覆盖参考片分析、分镜时间线、虚拟无人机运镜、电影化后期、单一自然配音与分轨混音、单镜重渲与客观质检交付。
---

# vibe-film：参考片改编 · 纯代码电影感短片

用 numpy + Pillow 逐帧绘制、ffmpeg 编码，把一条参考短片的"风格 DNA"移植到新主题（如重庆→纽约）。
整套方法来自一个已交付的 60 秒 / 1920×1080 / 30fps / 28 镜项目，经多轮"电影感、镜头防抖、配音自然度、运镜冲击力"返修打磨，最终版为 **v6（虚拟无人机运镜 + 单一自然男声 + 问答链文案）**。

## 何时用 / 不用

- 用：参考片改编、城市/品牌宣传短片、要求画面可控可逐镜返修、用户明确不要视频生成模型。
- 不用：需要真实拍摄素材或真人出镜；用户点名用视频生成模型（走 doubao-creative-video）；简单单图动效。

## 总流程（详细步骤见 references/pipeline.md）

1. **解析参考片**：extract_video 抽帧（1fps），提炼风格 DNA——时长、镜数与快切节奏、字幕版式、色调、首尾回环结构。
2. **写改编脚本**：新主题分镜表 + 中英双语字幕 + 旁白文案（旁白=中文字幕）。文案要有**前后关联**：问答链（街角见→哪个街角？→纽约的街角）、意象复现（欢迎来到纽约×3、两河心跳）、首尾同句回环，并设计一个回环符号（纽约地铁"1"圆牌）。
3. **搭工程**：用 scripts/new_project.py 从 assets/template 复制渲染工程，改 timeline.py、scenes_*.py、camera.py。
4. **音频先行**：`build/tts_edge.py` 用单一固定音色（zh-CN-YunjianNeural）逐句合成 → `build/make_audio_v4.py` 拟人后期（EQ/压缩/饱和/短 plate/气声）+ L-cut 对位 + 三分轨混音成 `build/mix_v4.wav`。
5. **渲染**：`python -m film.camera` 校验镜头 → `python -m film.render --out build/video.mp4 --wav build/mix_v4.wav`，多进程逐帧绘制 → 相机 → 字幕 → 电影化后期。
6. **质检交付**：`scripts/av_qc.py` 一站式核对（音轨相关性、分轨电平、旁白/字幕对位、逐镜运动曲线）+ `scripts/qc_contact_sheet.py` 拼图逐镜过目；交付成片与配音/配乐/音效分轨。

## 快速开始

```powershell
# 1. 复制模板工程到目标目录（目录须不存在或为空）
python scripts/new_project.py D:\workspace\my_city_vibe

# 2. 安装依赖（numpy / pillow / imageio-ffmpeg / scipy / edge-tts）
pip install -r D:\workspace\my_city_vibe\requirements.txt

# 3. 生成配音 + 混音（模板 LINES/FIT 已按纽约版填好，改文案后同步改两处）
cd D:\workspace\my_city_vibe
python build\tts_edge.py
python build\make_audio_v4.py

# 4. 渲染（全片约 8–20 分钟；单帧约 1.5–5s，取决于运镜模糊采样）
python -m film.render --out build\video.mp4 --wav build\mix_v4.wav

# 5. 只预览几帧 / 校验镜头（输出 build/preview/fXXXXX.png）
python -m film.render --preview 0,861,1200
python -m film.camera
```

## 工程结构（assets/template）

- `film/timeline.py`：SHOTS 分镜表。每镜 `dict(fn, t0, t1, en, cn, c0, c1)`——场景函数、起止秒、英中字幕、字幕起止秒；改片先改这里。
- `film/scenes_a/b/c.py`：每镜一个函数 `sXX(lt, d, fi)`，lt=镜内秒、d=镜长、fi=全局帧号，返回 RGB 数组。
- `film/camera.py`：**虚拟无人机相机**。`CAM["sXX"] = _spec(z0,z1,cx0,cx1,cy0,cy1,r0,r1,ease,blur)`：推近/拉远、升降(tilt)、横移(truck)、环绕(roll+zoom)、急推(ease="out")、高速变焦径向模糊(blur)。smootherstep C2 缓入缓出，PIL AFFINE BICUBIC 亚像素采样；`_margins()`/`validate()` 保证旋转平移后视窗不越出 1920×1080 源帧，越界即断言。
- `film/render.py`：逐帧管线 fn → finish → **相机** → **字幕（屏幕空间固定）** → 切镜闪白+变形宽银幕炫光 `_FLARE` → cine.bloom → grade → lens → 全局淡入淡出。支持 `--start N --end M` 段渲染。
- `film/cine.py`：电影化后期 bloom → grade → lens（v6 加强：bloom 0.33 / halation 0.18 / streak 0.14，contrast 1.17 / sat 1.07 / filmic 0.64，vignette 0.60 / grain 0.92），及 atmos/sky_clouds/base_glow/spotlight 氛围件。
- `film/gfx.py / parts.py / landmarks.py`：绘图原语、复用部件、地标；字体路径在 gfx.py 顶部 `FONT_DIR`（默认 Windows，跨平台先改这里）。
- `build/tts_edge.py`：edge-tts 配音，`VOICE="zh-CN-YunjianNeural"`，LINES 表逐句 rate/pitch；输出 `build/vo_edge/vo_XX.wav`（44.1k mono）。删掉某句文件即可单独重生成：`python build\tts_edge.py 18 20`。
- `build/make_audio_v4.py`：FIT 表（编号, 起点秒, 时长上限）+ `vo_fx()` 拟人链 + `BREATH_AT` 气声 + `extra_sfx()` 转场 whoosh/高空风噪/sub 冲击；输出 `build/mix_v4.wav` 与 `build/v4_stem_{music,sfx,vo}.wav`。
- `build/make_audio.py`：numpy 合成 120BPM 电子管弦配乐与音效。

## 返修铁律（经验汇总见 references/craft.md）

- **镜头**：拒绝整数裁剪放大（1px 步进抖动主因）、sin 摇摆、往复浮动、手持噪声、整景随机位移。想"更稳"→ 只做单向 + smootherstep 缓入缓出 + 亚像素仿射；想"画面感更强/更高级"→ 在 `camera.py` 里给每镜设计连续运镜（推近、升降、横移、环绕、俯冲、急推），而不是加抖动。旋转/横移镜头必须过 `validate()`。
- **速度感**：快镜才加径向动态模糊（`blur` 参数，zoom 速度驱动、只向放大方向采样保证不越界，三帧混合 0.40/0.38/0.22，b≤0.011）；慢推镜 blur=0，避免糊。
- **物体运动**：单向 + 缓入缓出 + 起手微顿/悬停；连接物（如芝士丝）端点必须锚定在运动体上，拉伸时变细并带重力垂坠。
- **电影感**：后期顺序固定 bloom → filmic 调色 → 镜头效果；文字区域防过曝，云层 alpha ≤ 0.07，调色忌过饱和发紫；字幕必须在相机变换之后画，不然会被镜头带着漂移/缩放。
- **配音自然**：用户否决过系统 SAPI（"太人机"）；旧 text_to_audio_plus 逐句生成会**音色漂移 + 语调平**（F0 中位在 70–236Hz 间乱跳、句内 sd 1.6–2.0 st），也被"太人机"。v6 方案：edge-tts **单一固定男声** `zh-CN-YunjianNeural`，逐句 rate(-12%~+2%)/pitch(-2~+2Hz) 做情绪分层（平静低缓 / 上扬兴奋），出声后 F0 中位 102–137Hz、sd 2.2–6.1 st；再经 `vo_fx`（72Hz 高通、<150Hz 低架 +0.26、2.5–4.6k 齿音 -0.20、>6.5k air +0.22、-22dB 3.2:1 压缩、tanh 饱和、0.10 湿 plate、活跃段 RMS -18dB）+ 6 处前导呼吸气声 + L-cut 跨镜衔接。
- **文案前后关联**：旁白不是 22 句独立文案，而是一条链：每句尽量承接上一句（问→答、因→果），关键词在片中复现 2–3 次，最后一句回到第一句；运镜也做首尾镜像（开场推近"1"牌 → 结尾从"1"牌拉远）。
- **音轨分离**：始终输出 配音 / 配乐 / 音效 三条独立 wav + 总混音；旁白活跃段 RMS −18dBFS、bed −24dBFS、旁白处 ducking 0.58、总混音峰值 0.89；配乐立体声加宽只加在 bed 上，旁白居中。
- **单镜返修**：只重渲该镜帧段，再用 ffmpeg trim/concat 替换进成片（音频 `-c:a copy`），不要整片重渲；只改文案某句时删 `vo_edge/vo_XX.*` 后 `tts_edge.py XX` 重生成再跑 `make_audio_v4.py`。
- **客观验收**：`scripts/av_qc.py <video> <mix> --stems build/v4_stem` 一次给出：容器信息、内嵌音轨与 mix 波形相关性（≈1）、分轨 RMS、旁白起音 vs 字幕窗偏差、逐帧像素差曲线。**注意**：v6 有合法运镜后逐帧像素差高于 v5 是正常的，判据改为"镜内曲线平滑钟形（缓入缓出）、无锯齿无突跳"；`scripts/stability_check.py` 仍可用于"两版同为固定推近"时的稳定度对比。

## 资源

- `scripts/new_project.py`：复制模板工程。
- `scripts/qc_contact_sheet.py`：任意 mp4 抽帧拼 QC 图。
- `scripts/av_qc.py`：音画/分轨/对位/运动曲线一站式客观质检。
- `scripts/stability_check.py`：逐帧像素差稳定度检查，可两版对比。
- `references/pipeline.md`：六步工作流细节（参考片分析、分镜、配音、混音、渲染、交付）。
- `references/craft.md`：电影感/运镜/稳定性/配音/局部重渲的参数与根因分析。
- `assets/template/`：完整可运行的 v6 定稿工程源码（纽约版示例，改分镜即可复用）。