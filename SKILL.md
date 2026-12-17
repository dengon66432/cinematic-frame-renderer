---
name: vibe-film
description: 把抖音爆款/参考短片改编成电影感城市宣传短片的纯代码逐帧渲染工作流（不依赖视频生成模型）。当用户要求"仿照这个视频做一个XX版""万物皆可Vibe""分析参考视频特点做自己的视频""用代码渲染短片"，或对此类成片提出"不够电影感/不够高级""镜头太晃""配音太人机""拆分音轨""只改某一镜"等返修时使用。覆盖参考片分析、分镜时间线、电影化后期、自然AI配音与分轨混音、镜头稳定化、单镜重渲与质检交付。
---

# vibe-film：参考片改编 · 纯代码电影感短片

用 numpy + Pillow 逐帧绘制、ffmpeg 编码，把一条参考短片的"风格 DNA"移植到新主题（如重庆→纽约）。
整套方法来自一个已交付的 60 秒 / 1920×1080 / 30fps / 28 镜定稿项目，经多轮"电影感、镜头稳定、配音自然度"返修打磨。

## 何时用 / 不用

- 用：参考片改编、城市/品牌宣传短片、要求画面可控可逐镜返修、用户明确不要视频生成模型。
- 不用：需要真实拍摄素材或真人出镜；用户点名用视频生成模型（走 doubao-creative-video）；简单单图动效。

## 总流程（详细步骤见 references/pipeline.md）

1. **解析参考片**：extract_video 抽帧（1fps），提炼风格 DNA——时长、镜数与快切节奏、字幕版式、色调、首尾回环结构。
2. **写改编脚本**：新主题分镜表 + 中英双语字幕 + 旁白文案（旁白=中文字幕），设计一个首尾呼应的回环符号。
3. **搭工程**：用 scripts/new_project.py 从 assets/template 复制渲染工程，改 timeline.py 与 scenes_*.py。
4. **音频先行**：text_to_audio_plus 生成自然配音 → 下载为 wav → make_audio_v3.py 做对位、三分轨混音。
5. **渲染**：`python -m film.render --out build/video.mp4 --wav build/mix_v3.wav`，多进程逐帧绘制 + 电影化后期。
6. **质检交付**：QC 抽帧拼图 + 稳定度数值检查 + 音画同步验证；交付成片与配音/配乐/音效分轨。

## 快速开始

```powershell
# 1. 复制模板工程到目标目录（目录须不存在或为空）
python scripts/new_project.py D:\workspace\my_city_vibe

# 2. 安装依赖（仅 numpy / pillow / imageio-ffmpeg，ffmpeg 由 imageio-ffmpeg 提供）
pip install -r D:\workspace\my_city_vibe\requirements.txt

# 3. 在工程根目录渲染（全片约 7–8 分钟；单帧约 1.3–1.7s）
cd D:\workspace\my_city_vibe
python -m film.render --out build/video.mp4 --wav build/mix_v3.wav

# 4. 只预览几帧（输出 build/preview/fXXXXX.png）
python -m film.render --preview 0,861,1200
```

## 工程结构（assets/template）

- `film/timeline.py`：SHOTS 分镜表。每镜 `dict(fn, t0, t1, en, cn, c0, c1)`——场景函数、起止秒、英中字幕、字幕起止秒；改片先改这里。
- `film/scenes_a/b/c.py`：每镜一个函数 `sXX(lt, d, fi)`，lt=镜内秒、d=镜长、fi=全局帧号，返回 RGB 数组。
- `film/render.py`：相机、字幕叠加、切镜闪白、后期链、编码。支持 `--start N --end M` 段渲染（帧号全局）。
- `film/cine.py`：电影化后期 bloom → grade → lens，及 atmos/sky_clouds/base_glow/spotlight 氛围件。
- `film/gfx.py / parts.py / landmarks.py`：绘图原语、复用部件、地标；字体路径在 gfx.py 顶部 `FONT_DIR`（默认 Windows，跨平台先改这里）。
- `build/make_audio.py`：numpy 合成配乐与音效；`build/make_audio_v3.py`：配音对位 FIT 表 + 三分轨混音；`build/fetch_vo.py`：配音下载（URL 需换成新项目的）。

## 返修铁律（经验汇总见 references/craft.md）

- **镜头稳定**：相机只允许亚像素仿射的极缓推近（全镜 1.8% 变焦）。禁止整数裁剪放大（1px 步进抖动的主因）、sin 摇摆、往复浮动、整景纵向位移。
- **物体运动**：单向 + 缓入缓出 + 起手微顿/悬停；连接物（如芝士丝）端点必须锚定在运动体上，拉伸时变细并带重力垂坠。
- **电影感**：后期顺序固定 bloom → filmic 调色 → 镜头效果；文字区域防过曝，云层 alpha ≤ 0.07，调色忌过饱和发紫。
- **配音自然**：用 text_to_audio_plus（定稿用"低沉磁性男声"），不用系统 SAPI；剪句内长停顿、atempo 温和变速（≤1.5）、允许 L-cut/J-cut 跨镜。
- **音轨分离**：始终输出 配音 / 配乐 / 音效 三条独立 wav + 总混音；旁白 RMS −18dBFS、配乐 −24dBFS、旁白处 ducking 0.55。
- **单镜返修**：只重渲该镜帧段，再用 ffmpeg trim/concat 替换进成片（音频 `-c:a copy`），不要整片重渲。
- **客观验收**：稳定度用逐帧平均像素差对比（scripts/stability_check.py），不靠肉眼感觉；音画同步相关性应 ≈1。

## 资源

- `scripts/new_project.py`：复制模板工程。
- `scripts/qc_contact_sheet.py`：任意 mp4 抽帧拼 QC 图。
- `scripts/stability_check.py`：逐帧像素差稳定度检查，可两版对比。
- `references/pipeline.md`：六步工作流细节（参考片分析、分镜、配音、混音、渲染、交付）。
- `references/craft.md`：电影感/稳定性/配音/局部重渲的参数与根因分析。
- `assets/template/`：完整可运行的定稿工程源码（纽约版示例，改分镜即可复用）。
