# unslop-video

Created by Meetesh Sarvaiya ([LinkedIn](https://www.linkedin.com/in/meetesh-sarvaiya-65443a373)), CTO at [Midnight Softwares](https://midnightsoftwares.in).

**Early access, v0.1.** Two Claude Code skills for product videos that look like *your* product, not like every other AI promo:

- **`/promo-video`** makes a promo, launch or campaign reel from scratch.
- **`/unslop-video`** recuts an AI-generated promo you already have.

<p align="center"><img src="docs/night-shift.gif" width="300" alt="The Night Shift: toy robots do a distributor's night work, report to a constellation brain, and the owner approves on a phone"></p>

*The Night Shift*: a 30 s campaign reel for [Midnight Softwares](https://midnightsoftwares.in), made with `/promo-video` from a one-line idea. It took five rounds of questions and one yes before anything was built. Every number on screen comes from the product's own demos.

## The one rule: Claude asks, it doesn't guess

A video made from a one-line idea is mostly guesses: the length, the look, the claims, the voice, the ending. Both skills turn those guesses into questions before anything is built:

1. **They read your repo first,** so they never ask what they can look up:
   - your product and real numbers (with the file each one comes from)
   - brand colours, fonts and logo
   - your offer and URL
   - your existing videos
2. **They ask short rounds of multiple-choice questions.** Each question gives concrete options taken from your own product, one recommended option with the reason, and honest trade-offs. A typical round:
   > *What should the agents be shown doing?* **Real jobs (Recommended)**: each one shows a real number from your demos · One customer's day · Abstract
   >
   > *How long, and where will it be posted?* **~20 s Reels (Recommended)** · ~30 s Reels · 45–60 s · Several cuts
3. **They check your answers against each other and against your site.** If your site promises "a person signs off" and you ask for "the AI decides everything", you get asked, not overruled.
4. **They write a brief.** It holds:
   - every decision you made
   - every line of on-screen copy
   - every fact with its source
   - a numbered list of the choices Claude made for you, so you can say "change 3"
5. **They build only after you say yes,** then show you a draft before the final render.

## Install

In Claude Code:

```
/plugin marketplace add Memeetesh/unslopvideos
/plugin install unslop-video@memeetesh
```

**What each skill needs:**

| Skill | Needs |
|---|---|
| `/unslop-video` | `ffmpeg` and Python 3.9+ (`brew install ffmpeg`, `sudo apt install ffmpeg` or `winget install ffmpeg`) |
| `/promo-video` | Node 18+ and the HyperFrames skills: run `npx hyperframes skills` once ([HyperFrames](https://hyperframes.heygen.com) renders HTML to video) |

## Use

From your project's root, in Claude Code:

```
/promo-video a 30 s reel for our launch
/unslop-video media/launch.mp4
```

Or just ask: "make a reel for our campaign", "unslop our launch video". Say "just do it" to skip the questions. You still get the brief, with every choice listed.

**What you get:**

| Skill | Output |
|---|---|
| `/promo-video` | A HyperFrames project: `BRIEF.md`, `SPEC.md`, `STORYLINES.md`, the scenes, `renders/*.mp4`, and `REVIEW.md` (what was checked, and what wasn't) |
| `/unslop-video` | `unslop/<clip>/`: `brief.md`, `final.mp4`, `edit.json` (the cut list) and `edit.sh` (the exact ffmpeg command) |

## Early-access status

What's been tested, and what hasn't:

- **`/unslop-video`** has been run on 17 real promo reels and caught every measurable tell in them. Its automatic flags still raise false alarms on typewriter titles and deliberate light/dark design, and it hasn't yet been calibrated on Sora, Veo or Kling footage.
- **`/promo-video`** has made one full reel, a 30 s 3D campaign film, from idea to draft. Expect rough edges on other kinds of video.
- **Claude can't hear audio.** Sound is measured (loudness, where hits land) and checked on spectrograms, never listened to. Watch every render once before posting.
- **No automated evals yet.** That's the next milestone.

Found a rough edge? [Open an issue](https://github.com/Memeetesh/unslopvideos/issues) with what you asked and what came back.

## What it won't do

- Remove watermarks, AI labels or provenance metadata.
- Invent claims, numbers, testimonials or customer logos. Every number on screen traces to your repo or to you.
- Make a real person appear to say or do something.
- Make footage pass as real. It makes AI promos better, not undetectable.

## Hire me to make it

Would rather have a person do it? I'll make one 30 s product reel for your launch, from your repo's real product, in 3 days. DM me on [LinkedIn](https://www.linkedin.com/in/meetesh-sarvaiya-65443a373).

## Credits

- The "unslop" idea comes from [heydamir/unslop](https://github.com/heydamir/unslop) (CC BY 4.0), which unslops UI. This project applies it to video.
- Videos are built with [HyperFrames](https://hyperframes.heygen.com).

MIT licensed.
