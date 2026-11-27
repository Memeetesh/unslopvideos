# unslop-video

A Claude Code skill that turns AI-generated promo videos into an edit only your project could have made. It works on launch videos, product and app promos, ads and project showcases.

It reads your repo for the real product: README facts, screenshots, logo, brand colors and font. Then it audits the video for 34 slop tells, such as fake UI on fake laptops, glowing filler, morphing hands, candy grade, floaty slow motion, hype voiceover and gradient end cards. Finally it recuts the video with ffmpeg: real screenshots swapped in, brand grade, calm captions, a real end card and loudness at −14 LUFS.

## Two skills, one rule

- **`/unslop-video <clip>`** recuts an existing AI promo.
- **`/promo-video`** makes a new one from an idea.

Neither guesses. Each reads your repo first, then asks short rounds of multiple-choice questions until every decision is yours or a numbered "Claude's call". It writes a brief and builds only after you say yes.

## Install

```
/plugin marketplace add Memeetesh/unslopvideos
/plugin install unslop-video@memeetesh
```

Needs `ffmpeg` and Python 3.9+ (`brew install ffmpeg`, `sudo apt install ffmpeg` or `winget install ffmpeg`).

## Use

From your project's root, in Claude Code:

```
/unslop-video media/launch.mp4
```

Or just ask: "unslop our launch video", or "make a 30 s reel for our launch". It shows you its questions and the brief before rendering. `/promo-video` builds with [HyperFrames](https://hyperframes.heygen.com) (`npx hyperframes`). Output lands in `unslop/<clip>/`:

| File | What it is |
|---|---|
| `final.mp4` | The recut video |
| `edit.json` | The edit decisions |
| `edit.sh` | The exact ffmpeg command, so you can rerun or tweak it |

## What it won't do

It won't remove watermarks, AI labels or provenance metadata, and it won't invent claims or testimonials. It won't make footage pass as real. It makes AI promos better, not undetectable.
