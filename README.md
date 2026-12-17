# cinematic-frame-renderer (vibe-film)

把抖音爆款/参考短片改编成电影感城市宣传短片的纯代码逐帧渲染工作流。
Turn a reference short video into a cinematic city film with pure-code frame
rendering — numpy + Pillow drawing, ffmpeg encoding, no video-generation model.

来自一个已交付的定稿项目：60s / 1920×1080 / 30fps / 28 镜纽约短片（仿《万物皆可Vibe》重庆片）。

- `SKILL.md` — DoubaoWork Skill 入口（何时用、总流程、返修铁律）
- `references/pipeline.md` — 六步工作流：参考片分析 → 分镜 → 工程 → 配音混音 → 渲染 → 质检交付
- `references/craft.md` — 电影感 / 镜头稳定 / 配音自然度 / 单镜重渲的参数与根因分析
- `scripts/` — new_project.py（复制模板）、qc_contact_sheet.py（QC 抽帧）、stability_check.py（稳定度数值检查）
- `assets/template/` — 完整可运行的定稿工程源码，改 `film/timeline.py` 即可复用到新城市

## Quick start

```powershell
python scripts/new_project.py D:\workspace\my_city_vibe
pip install -r D:\workspace\my_city_vibe\requirements.txt
cd D:\workspace\my_city_vibe
python -m film.render --out build/video.mp4 --wav build/mix_v3.wav
```

成片与分轨音频不入库，仅代码与文档。
