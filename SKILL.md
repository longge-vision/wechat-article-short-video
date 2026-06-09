---
name: wechat-article-short-video
description: Convert Chinese WeChat Official Account technical articles into short-form video assets for 视频号, Douyin, TikTok-style growth content, including punchy hooks, 45-90 second voiceover scripts, subtitle lines, shot prompts, title options, cover text, hashtags, and optional TTS-ready text. Use when the user wants to turn a WeChat article, paper explainer, industrial vision article, AI article, or technical markdown into short video口播/短视频/视频号/抖音涨粉 content.
---

# WeChat Article Short Video

Use this skill after a WeChat article markdown exists.

## Goal

Turn a long technical article into short video production assets:

- 45-90 second Chinese口播稿.
- 3-5 high-retention title options.
- First 3 seconds hook.
- TTS-ready narration text.
- Subtitle lines split for mobile video.
- Shot prompts for editing with screenshots, paper figures, code, charts, and talking-head overlays.
- Cover text and hashtags for 视频号/抖音.

## Workflow

Run:

```powershell
python C:\Users\User\.codex\skills\wechat-article-short-video\scripts\article_to_short_video.py `
  --input "F:\program\公众号\.paper2wechat\<paper_id>\outputs\<article>.md" `
  --duration 60 `
  --platform both
```

The default output path is beside the article:

`<article>.short-video.md`

## Writing Rules

- Do not summarize every section. Pick one viral angle.
- Start with a concrete pain point or surprising claim.
- Keep each spoken sentence short enough for subtitles.
- Avoid internal production words such as “白名单”“选题标准”“本文将”.
- For technical papers, use this arc:
  1. 痛点: industrial problem.
  2. 反常识/新方法: what is surprising.
  3. 技术核心: one method idea.
  4. 结果/数据集: why credible.
  5. 关注理由: who should read/follow.
- End with a follow prompt, not a generic conclusion.

## Quality Gate

Before using the output:

- Title is not a plain paper title.
- Hook appears in the first 3 seconds.
- Narration has no long English paragraph.
- Subtitles are split into short lines.
- Shot prompts mention usable visual material.
- No unverifiable performance claims are invented.

## Optional Next Step

If the user asks for audio, use the `speech` skill on the TTS-ready narration text.
