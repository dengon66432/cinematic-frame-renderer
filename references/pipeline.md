# 工作流：从参考片到定稿

六步。每步给出"做什么、用什么工具、产出什么"。遇到返修，回到对应步骤即可，不必全流程重跑。

## 1. 解析参考片

- 用 extract_video 对参考链接抽帧：`fps=1`，`max_frame_num` 取整片秒数，`thumbnail_size="medium"`。
- 抽帧 URL 是签名短链，会过期；需要回看时重新抽取，不要存 URL 当长期资料。
- 从抽帧 + 元信息（时长、分辨率）提炼"风格 DNA"，逐条写下来：
  - **结构**：总时长、镜数、平均镜长（参考片 61.6s，快切为主）。
  - **回环**：首尾是否同一句子/同一符号（参考片"我们一楼见"首尾呼应）。改编时设计等价物，纽约版用地铁圆形"1"标志（开场 DOWNTOWN & BROOKLYN → 结尾 UPTOWN & THE BRONX）。
  - **字幕**：中英双语、出现位置与节奏。
  - **色调**：如橙蓝对比、夜景色温。
  - **文案语气**：短句、口语、有钩子（"我们街角见。/ 哪个街角？"）。

## 2. 写改编脚本

- 分镜表直接落成 `film/timeline.py` 的 SHOTS：每镜 `fn/t0/t1/en/cn/c0/c1`。
  - `t0/t1` 镜起止秒；`en/cn` 字幕（无字幕镜给 None）；`c0/c1` 字幕淡入淡出秒。
  - 28 镜 / 60s 是验证过的节奏：平均 2.1s 一镜，标题镜和"出发！"镜给切镜闪白（render.py 的 FLASH_AT）。
- 旁白文案 = 各镜中文字幕，按镜编号（01…22），无字幕镜不配音。
- 关键视觉符号（出租车、天际线、食物特写、雨、地铁）优先在参考片里找到对应镜头再改编，保持"神似"。

## 3. 搭工程

```powershell
python scripts/new_project.py <目标目录>
pip install -r <目标目录>/requirements.txt
```

- 场景函数约定：`sXX(lt, d, fi)` 返回 H×W×3 的 uint8 RGB 数组（1920×1080）。
  - `lt` 镜内时间秒、`d` 镜长、`fi` 全局帧号。需要随机纹理时用 `fi` 做种子，保证逐帧可复现、可多进程。
- 每镜先画"能看"版本，用 `python -m film.render --preview <帧号>` 出单帧确认构图，再铺全片。
- 多进程渲染，帧与帧之间不得有共享可变状态；缓存用 functools.lru_cache 装饰纯函数。

## 4. 音频先行

先出音频再渲画面，让画面时长服从配音节奏。

1. **配音**：对每句文案调 text_to_audio_plus。定稿音色为"低沉磁性男声"；音色、语速这类主观选择用 interaction_ask 让用户拍板。系统 SAPI 合成被明确否决过（"太人机"），不要回退。
2. **下载**：把每条音频存成 `build/vo_natural/vo_XX.wav`（44.1kHz 单声道 16bit）。模板 build/fetch_vo.py 演示了下载 + ffmpeg 转码 + 测有效语音时长，替换成新项目的 URL 即可。
3. **对位混音**：改 `build/make_audio_v3.py` 的 FIT 表（每句：源文件、起点秒、时长上限），运行后输出：
   - `build/mix_v3.wav` 总混音（渲染时喂给 `--wav`）；
   - `build/v3_stem_music.wav / _sfx.wav / _vo.wav` 三条分轨。
   - 过长句子补录"稍快版"而不是暴力变速；atempo 超 1.5 就重录。
4. **配乐音效**：`build/make_audio.py` 用 numpy 合成 120BPM 电子管弦（drums/bass/arp/pad/strings）与雨、地铁、心跳等音效，按新主题改音色和动机。

## 5. 渲染

```powershell
python -m film.render --out build/video.mp4 --wav build/mix_v3.wav
# 段渲染（帧号全局，end 不含）：只出 837–899 帧
python -m film.render --out build/seg.mp4 --start 837 --end 900
```

- 逐帧管线：场景函数 → 字幕 → 相机（亚像素极缓推近）→ 切镜闪白 → bloom → filmic 调色 → 镜头效果 → 全局淡入淡出。
- 编码：libx264、crf 18、yuv420p、+faststart；有 wav 时 AAC 192k。
- 全片约 7–8 分钟（多进程 Pool，workers = CPU 核数 − 2）。

## 6. 质检与交付

- **QC 抽帧**：`python scripts/qc_contact_sheet.py <mp4> <输出目录>`，28 个时间点拼 2 张大图，逐镜过目。
- **稳定度**：`python scripts/stability_check.py <新版.mp4> --other <旧版.mp4>`，逐帧平均像素差应显著下降（实测整改镜 1.568→0.583）。
- **音画同步**：重混后与画面配音段做相关性校验，目标 ≈1（定稿 0.999）。
- **交付**：成片 mp4（RichMediaCard）+ 三条分轨 wav 与总混音（present_files）。分轨命名 `01_配音 / 02_配乐 / 03_音效 / 04_总混音`。
- **返修定位**：让用户报镜号或时间点；单镜只重渲该段再 concat 替换（命令见 references/craft.md）。
