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
- **前后关联但不要重复整句**：问答/因果承接（街角见→哪个街角？→纽约的街角）、母题换词复现（"两条河，守着一颗不睡的心"→"两条河，还在奔流"；"上了八十六楼，脚下还是街"→"整座城在脚下"；"低音直往脚底钻"→"整座城在脚下"同一"脚"意象），首尾**呼应而不重句**（开场"街角见。"/结尾"还是这个街角。"）。整片 22 句必须每句唯一——"欢迎来到纽约！"只留一次，宁可换词也不要复读。运镜同步做首尾镜像（s01→s28），并把整片镜头排成一条故事弧线（邀请→起飞→俯瞰→落地穿行→舍不得走→出发→再升空→回到街角）。
- 关键视觉符号（出租车、天际线、食物特写、雨、地铁）优先在参考片里找到对应镜头再改编，保持"神似"。

## 3. 搭工程

```powershell
python scripts/new_project.py <目标目录>
pip install -r <目标目录>/requirements.txt
```

- 场景函数约定：`sXX(lt, d, fi)` 返回 H×W×3 的 uint8 RGB 数组（1920×1080）。
  - `lt` 镜内时间秒、`d` 镜长、`fi` 全局帧号。需要随机纹理时用 `fi` 做种子，保证逐帧可复现、可多进程。
- 每镜先画"能看"版本，用 `python -m film.render --preview <帧号>` 出单帧确认构图，再铺全片。
- **运镜设计**：在 `film/camera.py` 的 `CAM` 里逐镜写 `_spec(...)`（见 references/craft.md 第二节的语汇表）。改完跑 `python -m film.camera`，全 OK 才渲染；起始 zoom 太低而带横移/旋转会越界，把 z0 提到 1.11+ 或缩小 cx/cy 位移。要让"视角连贯/有故事感"：相邻镜 cy/zoom 交接、cy 切点不反向；关键切点前后镜用 `ease="in"`→`ease="out"` 做速度匹配（v7 五组：s05→s06、s11→s12、s14→s15、s17→s18、s22→s23）；先跑 `build/cam_handoff_v7.py`（模板外可自写 20 行脚本）打印每个切点前后速度核对，再预览几帧确认构图没被 cy 改动破坏。
- 多进程渲染，帧与帧之间不得有共享可变状态；缓存用 functools.lru_cache 装饰纯函数。

## 4. 音频先行

先出音频再渲画面，让画面时长服从配音节奏。

1. **配音**：`build/tts_edge.py`（edge-tts，`pip install edge-tts`）。单一固定音色 `zh-CN-YunjianNeural`，逐句给 `rate/pitch` 做情绪与语速分层（v7：rate −6%~+5%、pitch −2~+3Hz；v6 曾到 −12%，实测偏拖）；LINES 表逐句填文案。输出 `build/vo_edge/vo_XX.wav`（44.1kHz 单声道 16bit）。只重录某句：删掉 `vo_XX.mp3/.wav` 后 `python build/tts_edge.py XX`。
   - 不要回退到系统 SAPI（"太人机"）；也不要用 text_to_audio_plus 逐句生成整片旁白（音色漂移+语调平，同样被否决）。
   - 音色、语速这类主观选择用 interaction_ask 让用户拍板。
   - **语感/语速自检**：生成后用 `build/_measure_v7.py` 式小脚本打印每句 `trim_edges→tighten_silence` 后的自然时长与字/秒（目标 4.8–6.2 字/秒）；凡超过 FIT 上限的句子，优先改短文案/换顺口词再重生成，其次才微调 rate（±2% 一档），**不要**让 `make_audio_v4.py` 的 atempo>1.015 兜底。改完重跑 `python build\tts_edge.py` 看 `atempo=1.00` 全部成立。
2. **对位混音**：`build/make_audio_v4.py` 的 `FIT` 表（编号、起点秒、时长上限）+ `BREATH_AT` 气声表；运行后输出：
   - `build/mix_v4.wav` 总混音（渲染时喂给 `--wav`）；
   - `build/v4_stem_music.wav / _sfx.wav / _vo.wav` 三条分轨。
   - 逐句 `trim_edges → tighten_silence → (超时长才 atempo) → vo_fx`；脚本会打印每句 natural/atempo/final 时长，以及各句落点。句子过长优先改短文案再重生成，而不是暴力变速。改文案要同步三处：`film/timeline.py` 的 en/cn/c0/c1、`build/tts_edge.py` 的 LINES、`build/make_audio_v4.py` 的 FIT。
   - 旁白可 L-cut 压镜尾/进下镜；改完 FIT 后看打印的落点是否两两不重叠，且相邻句气口尽量留 0.1–0.35s（太密会在 RMS 质检里并成一段，听感像抢话）。
3. **配乐音效**：`build/make_audio.py` 用 numpy 合成 120BPM 电子管弦（drums/bass/arp/pad/strings）与雨、地铁、心跳等音效；`extra_sfx()` 另外叠加转场 whoosh、高空风噪、sub 冲击，按新主题改音色和动机。

## 5. 渲染

```powershell
python -m film.render --out build/video.mp4 --wav build/mix_v4.wav
# 段渲染（帧号全局，end 不含）：只出 837–899 帧
python -m film.render --out build/seg.mp4 --start 837 --end 900
```

- 逐帧管线：场景函数 → finish（无 grain/vignette）→ 虚拟无人机相机（`camera.apply_cam`）→ 字幕（`draw_caption`，屏幕空间）→ 切镜闪白 + `_FLARE` → bloom → filmic 调色 → 镜头效果 → 全局淡入淡出。
- 编码：libx264、crf 18、yuv420p、+faststart；有 wav 时 AAC 192k。输出文件在编码收尾前可能一直显示 0 字节，以进程结束和日志 `done` 为准。
- 全片耗时随运镜模糊采样浮动（14 进程约 8–20 分钟）。Windows 上从工具里长时跑建议用 `Start-Process python -ArgumentList ... -RedirectStandardOutput log -RedirectStandardError err -WindowStyle Hidden` 拉起并轮询日志（直接后台跑可能被工具超时打断而留下孤儿进程；重启前先确认旧 python/ffmpeg 已清干净，避免两个渲染进程同时写同一个输出）。

## 6. 质检与交付

- **镜头校验**：`python -m film.camera` 28 镜全 OK。
- **QC 抽帧**：`python scripts/qc_contact_sheet.py <mp4> <输出目录>`，28 个时间点拼 2 张大图，逐镜过目。
- **客观验收**：`python scripts/av_qc.py <mp4> <mix.wav> --stems build/v4_stem`：容器信息、内嵌音轨与 mix 波形相关性（目标 ≈1）、分轨 RMS、每句旁白起音 vs 字幕窗偏差（目标 <0.25s）、逐镜逐帧像素差曲线（应平滑钟形，`accent` 低）。**不要**把 v6/v7 的稳定度数值与 v5 直接比小——有合法运镜，diff 会变高，判"顺不顺"看曲线是否平滑无尖刺。v7 参考值：60.00s、1800 帧、diff mean 2.39 / median 1.15、corr 0.9991、peak 0.858、22 条字幕平均起音偏差 0.04s；ease-in 镜（s22）差分呈"升—平台—稳"、ease-out 镜（s23）呈钟形，均属正常。
- **交付**：成片 mp4（RichMediaCard）+ 三条分轨 wav 与总混音（present_files）。分轨命名 `01_配音 / 02_配乐 / 03_音效 / 04_总混音`。
- **返修定位**：让用户报镜号或时间点；单镜只重渲该段再 concat 替换（命令见 references/craft.md）；只改某句配音则重生成该句 → 重混 → 整片重渲。
