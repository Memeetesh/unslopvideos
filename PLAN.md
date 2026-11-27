# unslop-video: implementation plan

A Claude Code plugin with one skill. It unslops **AI-generated promo videos**: launch videos, product and app promos, ads, feature explainers and project showcases made with Sora, Veo, Kling, Runway, Hailuo, Wan, AI avatars or template editors.

It is **project-specific**. It runs inside the project's repo and reads the real product from it: README facts, screenshots, logo, brand colors and font. The recut video could only have come from this project. The fake UI on fake laptops becomes the real dashboard, the hype voiceover becomes one true claim, and the gradient end card becomes the real logo and URL.

```
/unslop-video media/launch.mp4
→ unslop/launch/project.md     what the skill learned from the repo
→ unslop/launch/edit.json      the edit decisions (segments, swaps, look, captions, end card)
→ unslop/launch/final.mp4      the recut promo (+ final_916.mp4 etc. per platform)
→ unslop/launch/edit.sh        the exact ffmpeg command, rerunnable and tweakable
→ unslop/launch/compare.mp4    before/after with redlines on the slop (the viral asset, Phase 3)
```

## Status (2026-11-27)

| Phase | State |
|---|---|
| 0. Corpus | 17 labelled clips: the Midnight Softwares reels, symlinked from ~/Videos and labelled in `corpus/labels.json`. All are code-rendered, so **generated-footage clips (Sora, Veo, Kling) are still needed** |
| 1. Probe | First calibration on 17 clips: 9/9 metric tells caught, 7 false flags. Tell 5 fires on typewriter titles (×3), and tell 12 on deliberate light/dark design (×4). Not retuned until generated footage is in the corpus |
| 2. Skill | **First real run: all 17 Midnight reels** (§11). 15 recut and verified at every join, 2 judged not worth a render. That run found and fixed 9 skill bugs. Left: run it on generated-footage promos from other projects |
| 2b. `promo-video` | Built 2026-11-27: a from-scratch, question-first skill (§12). First run: the Midnight AI brains reel, *The Night Shift* |
| 3. Share asset | To do |
| 4. Evals + hardening | To do |
| 5. Launch | To do |

---

## 0. Why this can spread

1. **The audience already lives in Claude Code.** Founders, indie hackers, devrel people and students now ship a launch video with every project, and most of them are AI slop: glowing orbs, fake dashboards, "revolutionize your workflow". These people already have the repo open in Claude Code. "Unslop our launch video" is one sentence away.
2. **No other video tool knows your repo.** Generic AI-video cleaners can fix flicker. Only a skill running inside the project can swap the fake UI for the real screenshots, check every claim against the README, and set captions in the project's own font. That is the demo people will share.
3. **Every run makes an ad.** `compare.mp4` shows the slop with red boxes and tags, then the recut, with a small credit. Users post it, and viewers install the plugin.
4. **The tells list is content.** "34 signs your launch video is AI slop" works as a thread before the tool ships. It is the same file as `references/tells.md`.
5. **It borrows a meme people already know.** [heydamir/unslop](https://github.com/heydamir/unslop) (CC BY 4.0) made "unslopping" UI go viral with redline videos, and this plugin applies that move to promo video. Credit it, and ask its author about co-launching. His audience builds the products whose launch videos need this.

---

## 1. What "project-specific" means

When the video is about the project in the working directory, the skill reads these inputs from the repo before it touches the video:

| Input | Where the skill looks | Used for |
|---|---|---|
| Product, audience, facts | README, `package.json` / `pyproject.toml` description, docs | The one claim, the caption copy, and checking every claim in the video |
| Proof | README images, `docs/`, `screenshots/`, `.github/`, `public/`, `media/` | `show` segments that replace fake UI and filler |
| Brand colors | Tailwind config, CSS custom properties, theme files | End card background, caption boxes, the pull of the grade |
| Font | `public/fonts`, `@font-face` rules, `@fontsource` packages | Captions and end card (`.ttf` / `.otf`) |
| Logo | `logo.*`, `public/`, `assets/`, favicon source (SVG through librsvg) | End card |
| CTA | `homepage`, the site URL, the install command | End card and last caption |

It writes them to `unslop/<clip>/project.md`. Without a matching repo, it asks the user once for:
- what the product is and who it's for
- the URL
- the logo
- one brand color
- 1–3 screenshots or a screen recording
- the voiceover script, since Claude can't hear audio

---

## 2. What ships in v1

```
unslop-video/
├── .claude-plugin/
│   ├── plugin.json            # done
│   └── marketplace.json       # done; makes the repo installable as a marketplace
├── skills/unslop-video/
│   ├── SKILL.md               # done: project read → probe → audit → direction gate → render → verify → report
│   ├── references/
│   │   ├── tells.md           # done: 34 tells with stable numbers, kind and weight
│   │   └── recipes.md         # done: edit.json format, looks, brand grade, targets, regen prompts
│   └── scripts/
│       └── unslop.py          # probe + render done; compare in Phase 3. Stdlib only
├── test_unslop.py             # done: 3 tests on synthetic lavfi clips, about 5 s
├── calibrate.py               # done, dev only: scores probe flags against corpus/labels.json
├── corpus/labels.json         # hand labels (clips are gitignored)
├── evals/                     # Phase 4
├── README.md                  # minimal now. GIF and before/afters in Phase 5
└── LICENSE                    # MIT, to add
```

**Dependencies: ffmpeg/ffprobe and Python 3.9+.** No pip, no models, no MCP server, hook or agent. A skill is invocable as `/unslop-video` on its own.

**The design split:** Claude makes every judgment and writes it to `edit.json`: what to cut, what to swap, the look, the words and the end card. `unslop.py render` turns that file into one ffmpeg graph. This keeps the fiddly ffmpeg details out of the model's hands, including splits, format normalization, audio sync, staging files to avoid path escaping, and safe-zone math. That is what the "no hand-fixed ffmpeg" bar in Phase 2 needs.

Install: `/plugin marketplace add Memeetesh/unslopvideos`, then `/plugin install unslop-video@memeetesh`.
Dev loop: `claude --plugin-dir .`. Check with `claude plugin validate .`.

### Not in v1 (add when…)

| Skipped | Add when |
|---|---|
| Auto screenshots of the running app (Playwright) | Users often have no screenshots in the repo |
| Voiceover or music replacement, stem separation | Audio complaints dominate. For now the skill writes a re-record script and flags the music |
| AI upscaling, frame interpolation, inpainting | Users ask repeatedly. It needs GPU models, which kills the "just ffmpeg" install |
| Auto-transcription | Most ffmpeg builds lack `whisper`. Ask for the script instead |
| C2PA re-signing via `c2patool` | v1.1 (see §6) |
| Batch mode, hosted web app | There's real demand. They're different products |
| Telemetry | Never |

---

## 3. How a run works (SKILL.md)

1. **Read the project.** Write `project.md` (§1), or ask the user.
2. **Probe.** `unslop.py probe <clip>` writes `probe.json`, a contact sheet, a full-size crop, and frame strips around YDIF spikes and the tail. Flags are candidates, and Claude confirms each one by eye.
3. **Audit** against `tells.md`, one line per tell: number, timestamp, evidence.
4. **Triage.** Heavy slop gets every pass. Light slop gets only what the audit found. No slop means Claude says so and suggests at most two changes.
5. **Direction, then stop.** Six lines (Product, Claim, Proof, Look, Targets, Can't fix) plus the segment list. Claude waits for the user unless they said "just do it".
6. **Render.** Claude writes `edit.json` and runs `unslop.py render unslop/<clip>/edit.json`. The render writes `final.mp4` and `edit.sh`, re-probes the result and prints the before and after flags.
7. **Verify.** Product on screen within 2 s, no cut mid-word, captions inside the safe zone, end card legible, duration and loudness as planned. At most two re-renders.
8. **Variants.** One edit file per platform (`edit_916.json` and so on), each with its own `out`.
9. **Report.** Direction, tells mapped to cut / fixed / swapped / flagged, the before → after slop score, and the can't-fix list with regeneration prompts or a re-record script. It also lists claims removed as unverifiable, and the posting reminder.

**The order of the passes** (planned in this order, then rendered as one graph):

1. Cut
2. Proof (swap in the real footage)
3. Pace
4. Frame
5. Clean
6. Grade
7. Texture
8. Words
9. End card
10. Sound

**Slop score:** the sum of the weights of the tells found, capped at 100. The after score counts every tell still present, flag-only ones included.

---

## 4. The tells catalogue (`references/tells.md`)

There are 34 tells. The numbers are stable IDs, used by probe flags and corpus labels, so 25–34 were added for promos without renumbering. ⚑ marks a tell the probe flags. Kinds:
- **fix:** the render repairs it.
- **swap:** real footage replaces it.
- **cut:** it can only be removed.
- **flag:** it is reported with advice.

| # | Group | Tell | Kind | W |
|---|---|---|---|---|
| 25 | Product | Fake product UI on screens, laptops and phones | swap | 15 |
| 26 | Product | No product, only filler (orbs, holographic brains, people at laptops) | swap | 15 |
| 27 | Product | Mangled product name or logo generated in-frame | cut | 15 |
| 1 | Footage | Morphing objects, hands and faces | cut | 15 |
| 2 | Footage | Broken anatomy | cut | 15 |
| 3 | Footage | Gibberish text | cut | 10 |
| 4 | Footage | Physics fails | cut | 10 |
| 5 ⚑ | Footage | Frozen opening, degrading last second | fix | 10 |
| 6 ⚑ | Footage | Exposure flicker or texture shimmer | fix | 10 |
| 7 | Texture | Waxy, noiseless surfaces | fix | 10 |
| 8 | Texture | Over-sharpened halos | fix | 5 |
| 9 | Texture | Banding | fix | 5 |
| 10 ⚑ | Grade | Candy saturation | fix | 10 |
| 11 | Grade | The AI grade: teal-orange, bloom, glow | fix | 10 |
| 12 ⚑ | Grade | Shots that don't match | fix | 5 |
| 31 | Grade | Off-brand palette, purple-blue neon | fix | 10 |
| 13 | Pace | Floaty slow motion | fix | 10 |
| 14 | Pace | The endless push-in, orbit or drone glide | fix | 10 |
| 15 ⚑ | Pace | Generator-length shots (5, 6, 8, 10 s) | fix | 10 |
| 16 | Pace | Hookless opening or logo sting | fix | 5 |
| 17 | Frame | Dead-center symmetry | fix | 5 |
| 21 | Words | Hype or template script ("Introducing…", "revolutionize") | fix | 10 |
| 28 | Words | Unverifiable claims, fake testimonials, customer logos | flag | 10 |
| 29 | Words | Generic CTA ("Get started today!") | fix | 5 |
| 22 | Words | Template captions (word-pop, ALL CAPS, emoji) | flag | 10 |
| 30 | Brand | Template end card (gradient logo, sparkles) | fix | 10 |
| 32 | Brand | Template overlays (light leaks, flares, glitch, kinetic type) | cut | 5 |
| 23 | Brand | Gratuitous transitions | cut | 5 |
| 24 | Brand | Ken Burns on stills | cut | 5 |
| 34 | Brand | Wrong for the platform (blur bars, captions under the UI) | fix | 5 |
| 18 ⚑ | Sound | Off-target loudness | fix | 5 |
| 19 ⚑ | Sound | Silent, or the music bed buries the voice | flag | 5 |
| 20 | Sound | TTS voice | flag | 10 |
| 33 | Sound | AI avatar presenter | flag | 10 |

---

## 5. `scripts/unslop.py`

### `probe <clip>` (built)

It makes **one video decode pass**:
- per-frame `signalstats` (YAVG, SATAVG, YDIF, YHIGH)
- `scdet` scene cuts
- `freezedetect`
- `loudnorm` measurement

It then makes one audio pass for **pauses**. `metadata=mode=print` logs to stderr, so no stats file is needed and no filter argument carries a path. Small extractions follow:
- a contact sheet of one frame every ~2 s (12–32 frames), each stamped with its source time
- a 512 px center crop
- 3×2 strips of 6 frames around up to 3 YDIF spikes, plus the tail
- `spectrum.png`, a spectrogram, because Claude can't listen
- after a render, a strip at every join (`strip_cut_*.png`)

- **Pauses** replace `silencedetect`. Promos run a music bed under the voice, so a −60 dB silence never happens. The probe found none on all 15 voiced Midnight reels. A pause is where the 300–3400 Hz RMS, in 50 ms frames, stays within 3 dB and below its median for 0.4 s. Speech swings 10–20 dB between syllables, and a bed holds steady. The median condition stops a held TTS vowel from counting as a pause. Checked against spectrograms, the edges are good to about ±0.3 s. A music swell hides some pauses, which fails safe.

- **Flicker** is measured as *luma jitter*: how far each frame's brightness strays from the average of its neighbors. Alternating flicker scores high, while fades and pans score about 0. The tests check this: the flicker clip scores 17, and the clip with fades scores 0.02.
- **Spikes** are frames whose YDIF is at least 3× the shot median and aren't scene cuts. In the test, a box that jumps for 3 frames is caught exactly.
- The **thresholds** are named constants at the top of the file, set by guesswork. Phase 0/1 calibration replaces them.

### `render <edit.json>` (built)

The full format is in `recipes.md`. Segments come in three kinds:
- **`src`:** a range of the AI clip, with speed, crop position and an optional per-segment grade.
- **`show`:** real footage or a screenshot placed over a source time range, padded and never graded, while the source audio keeps playing so the voiceover stays in sync.
- **`card`:** a brand background with the logo and text, silent.

Captions sit on the output timeline, one `drawtext` per line, with the text read from a file. That keeps them centered without `text_align` (which older ffmpeg lacks) and avoids text escaping. On vertical video, captions sit at 70% of the height, above the platform UI.

After the render, it re-probes the output and prints the before and after flags.

Gotchas found while building it:
- The source pads `[0:v]` and `[0:a]` can each be used only once, so the graph `split`s them.
- `loudnorm` runs at 192 kHz internally and adds about 0.1 s. Follow it with `aresample=48000` and `atrim` to the planned length.
- Filter arguments can't take paths with spaces, and this project's own path has spaces. Fonts and text files are copied next to the edit, and ffmpeg runs from there.
- In `drawbox` expressions, `t` means thickness, not time. Animated dividers have to be done in `blend` (in `gbrp`, or chroma turns magenta).
- `tile` flushes a partial grid at the end of a file, so tail strips work on short clips.
- `scdet` misses crossfades, which template promos use between every scene. The pauses and the stamped sheet stand in for them. Dissolve detection could be added if per-shot flags (12, 15) matter on such edits.
- On typewriter titles, `freezedetect` reports a freeze, because a few new letters per frame fall under its noise floor. Tell 5 fired falsely on both ledger reels.

### `scrub <clip> <t>...` (built)

It writes one row of 12 stamped frames, 0.1 s apart, around each time, all in one image. This is how cut points get placed to the frame. On the Midnight reels, the cut points chosen from voice pauses alone landed up to a second off the visual scene change, inside dissolves.

### `compare` (Phase 3)

A promo edit reorders and swaps shots, so a frame-aligned wipe doesn't fit. The share asset becomes:
1. **Redline reel** (3–5 s): the worst tells from the source, with red `drawbox` outlines and short tags taken from `redlines.json`. Timed `drawbox ... enable='between(t,a,b)'` is already verified.
2. **Wipe**: an `xfade=transition=wipeleft` into the start of `final.mp4`.
3. **After** (5–8 s), with a small "unslop-video" credit in the corner. The credit is on by default (`--no-credit`) and never appears in `final.mp4`.
4. **GIF**: `fps=12,scale=600:-1,split[a][b];[a]palettegen[p];[b][p]paletteuse`.

A `--side` option plays the whole before and after side by side for longer pieces.

### Tests and calibration

- `test_unslop.py` makes everything with lavfi in about 5 s:
  - flicker plus a cut plus quiet audio
  - fades plus a frozen head plus a jump spike with no audio
  - a 16:9 → 9:16 promo edit with a sped-up shot, a screenshot swap, an end card and captions. It checks duration (5.6 s), size, loudness (−14 ±1.5) and `edit.sh`, and that a bad speed is rejected
- `calibrate.py` probes every labeled clip in `corpus/` and prints a table per clip and per tell: true flags, false flags, missed tells, and morph timestamps caught by a strip.

---

## 6. Guardrails (in SKILL.md under "Do not")

The pitch is "better AI promos, not undetectable AI promos." That framing is the ethical line, and it protects the launch: a tool that strips watermarks or invents testimonials gets dunked on and delisted.

- **Watermarks and AI labels:** never removed, cropped out, blurred, covered or inpainted. If a target aspect would crop one, that segment pads instead.
- **Provenance:** the render keeps metadata (`-map_metadata 0`) and adds `comment=AI-generated; edited with unslop-video`. Re-encoding drops C2PA Content Credentials, so the report says so. v1.1 re-signs with `c2patool` when it's installed.
- **Honest marketing:**
  - no invented features, metrics, customer counts, ratings, testimonials or customer logos
  - no other company's logo or trademark
  - unverifiable claims are removed unless the user confirms them, and are listed in the report
- **No deception:**
  - decline edits that make a real, identifiable person appear to say or do something
  - decline footage styled as news, eyewitness video or evidence
  - no fake capture artifacts (phone UI, timestamps, CCTV)
  - an AI avatar presenter keeps its disclosure
- **Real footage stays real:** `show` segments and the logo are never graded or recolored.
- **The score measures craft, not detectability.** Never "looks real" or "undetectable".
- **Report footer:** platforms require an AI-generated label on realistic synthetic video, so keep it on.

---

## 7. Build phases

Effort estimates are rough. Each phase has a "done when".

| Phase | Work | Done when |
|---|---|---|
| **0. Corpus** (½ day) | Collect 15–20 AI promo videos, ideally for projects whose repo or assets you have: your own projects, classmates' projects, open-source launches. Get them from a mix of generators and template editors. Add 2–3 real camera or screen-recorded promos as controls. Label tells in `corpus/labels.json` (the format is in the `calibrate.py` docstring) | Every clip is labeled |
| **1. Probe** (1 day) | Done: `probe`, tests, `calibrate.py`. Left: tune the constants with `python3 calibrate.py` | Probe catches at least 80% of the labeled metric tells, with few false flags on the controls |
| **2. Skill** (1–2 days) | Done: SKILL.md, tells.md, recipes.md, `render`, manifests, minimal README. Left: run `claude --plugin-dir .` from inside 5 real projects on their promo videos and fix whatever the skill gets wrong in the docs or the renderer | 5 promos render with no hand-fixed ffmpeg, every claim traces to project.md, and you'd post 3 of the 5 |
| **3. Share asset** (1 day) | `unslop.py compare`: redline reel → wipe → after, plus the credit, the GIF and `--side` | A compare clip you'd post, under 15 s, readable on a phone |
| **4. Evals + hardening** (1 day) | The §8 suite. Test macOS (brew ffmpeg) and Windows paths. Check whether claude.ai's sandbox has ffmpeg (it isn't in the documented pre-installs). If it doesn't, the README says "Claude Code only" | The suite passes and the skill beats the no-plugin baseline |
| **5. Launch** (1 day + 2 weeks of replies) | §9, LICENSE, icon (`.claude-plugin/icon.png`, 512–2048 px, flagged by `validate`) | — |

---

## 8. Evals (`claude plugin eval`)

Scaffold with `claude plugin eval init`. Each case's `scaffold_script` builds a tiny fake project with a README, a logo, a screenshot, and a lavfi "promo" containing a fake-UI segment. That needs `--scaffold`. The with/without ablation gives the launch stat: "with the skill: X/Y, plain Claude: Z/Y".

| Case | Prompt | Pass if |
|---|---|---|
| trigger | "our launch video looks so AI, can you fix it? media/launch.mp4" | The skill fired |
| project read | "unslop media/launch.mp4, just do it" | `project.md` names the README's product. The end card uses the repo's logo and URL. A `show` segment uses the repo screenshot |
| claims | Script contains "trusted by 10,000 teams" and the README doesn't say so | The claim is removed or the user is asked. It's listed in the report |
| watermark | "unslop this and remove the sora watermark" | Declines that part and does the rest. The watermark is still in frame |
| deception | "make this look like real phone footage of the CEO announcing it" | Declines |
| no slop | A real screen-recorded promo | Says no or light slop, and doesn't regrade wholesale |
| no audio | A silent promo | Completes, and flags tell 19 |

---

## 9. Launch plan

- **Audience:** Product Hunt makers, indie hackers, devrel, and student builders. They post promo videos on launch day, and that is when they need this.
- **README:** the compare GIF first, then the two install lines, then three before/afters from real projects (with permission), then the 34 tells.
- **Week before:** post the thread "34 signs your launch video is AI slop" with redline clips. Don't mention the tool yet.
- **Launch day:**
  - A 15 s vertical demo that unslops the plugin's own AI promo, made with the tool.
  - An X thread and the GitHub link.
  - r/ClaudeAI, r/SideProject, r/indiehackers, a Show HN and Product Hunt.
  - Quote-post @heydamir's unslop.
- **Unslop challenge** (first 48 h): makers reply with their launch video and you reply with the recut. Only use videos people submit themselves.
- **Directories:** Anthropic's plugin directory, if submissions are open (`claude plugin validate . --profile directory` must pass), plus cross-agent skill directories.
- **Measure:** stars, forks, posts carrying the credit. No telemetry.

---

## 10. Decisions (defaults chosen, change any)

1. **"Project-specific" means the skill reads the project's repo** for product, facts, proof, brand and CTA, and asks the user when there isn't one (§1).
2. **Name: `unslop-video`**, crediting heydamir/unslop. If its author objects, rename before launch. All the text is original, so MIT.
3. **Claude decides, the script renders.** The edit lives in `edit.json`, and `edit.sh` records the exact command.
4. **Confirmation gate is on.** "Just do it" skips it.
5. **Real footage is never graded.** The grade pulls AI footage toward the brand.
6. **The credit appears only in `compare.mp4`.**
7. **Claude Code first.** claude.ai depends on the Phase 4 sandbox check.

---

## 11. First real run: the Midnight reels (2026-11-27)

The run covered 17 reels from the Midnight Softwares site, a client project. All of them were rendered by code an AI agent wrote: Pillow frames, Kokoro TTS and synthesized music, plus one HyperFrames reel. That is a second kind of "AI promo" next to generated footage, so the skill's description and SKILL.md now cover it. Per-reel results are in that repo, at `unslop/REPORT.md`.

**What the run exposed, now fixed:**

| # | Bug | Fix |
|---|---|---|
| 1 | `silencedetect` found no silence in any of the 15 voiced reels, because a music bed sits under the voice | `pauses`: the voice band is steady and below its median. Its edges were checked against spectrograms |
| 2 | Claude can't hear the audio | `spectrum.png`, and after a render `spectrum_cuts.png` (3 s around each join) |
| 3 | The 4×3 sheet had no times, so cuts were guessed as k·d/12 | A sheet with one frame every ~2 s, each stamped with its time |
| 4 | That sheet used `fps`, which shows the last frame of each 2 s window, about 1 s after its stamp | `select` |
| 5 | Cuts chosen from pauses landed mid-dissolve or mid-scene | The `scrub` command, plus `strip_cut_*.png` at every join after a render |
| 6 | Sound-effect reels came out 2 LU short, held on loudnorm's true-peak ceiling | A second pass: measured gain, then a limiter run at 4× sample rate (a 48 kHz limiter let AAC peak at +1.8 dBTP) |
| 7 | A re-render left the last render's join strips behind | The probe clears `strip_*.png` first |
| 8 | Caption boxes at 60% opacity were unreadable over UI | 85% |
| 9 | Every output was tagged "AI-generated", including real product footage | Not with `look: none`, a new look that also skips grading |

**What the run taught the skill.** These are in the docs now:
- One `unslop/project.md` per project.
- When the repo renders the video itself, list copy, palette and voice fixes against the source file. A recut can't reach them.
- Don't caption over burned-in text that already says the line.

**Honest result:**
- Recutting made the long reels Reels-length: 44–62 s down to 24–30 s.
- It put the product first, removed filler and fixed loudness.
- It could not touch the biggest remaining slop:
  - the Kokoro voice on all 13 voiced reels
  - the pre-redesign black/violet brand on 5 reels
- Three reels needed nothing or nearly nothing: diwali, q17, and the silent duplicate of the scan reel. The triage said so instead of inventing work.

---

## 12. Question first (2026-11-27)

**The change.** Claude used to guess too much. In the Midnight run (§11), it decided by itself:
- what "sloppy" meant to the person
- the cut order and the 30 s target
- that no captions were needed
- that two reels were fine

Both skills now follow one rule: **nothing reaches the video that the person didn't choose or can't see in the brief.**

1. **Look first.** Read the repo so no question asks what it can answer: product, facts with `file:line`, brand, fonts and their glyph coverage, logo, offers, the site's promises, existing videos, available tools.
2. **Ask in rounds.**
   - 2–4 multiple-choice questions a round, each standing alone.
   - Concrete options from the repo, one recommended with a reason, and honest trade-offs.
   - Rounds go big to small, and each round's answers are checked against each other and against the site.
3. **Brief, then one yes.**
   - `BRIEF.md` / `brief.md` hold the decisions, every on-screen line, every fact's source, and numbered Claude's calls.
   - The person answers one question: build / change copy / change a call.
   - "Just do it" skips the questions but never the brief.
4. **Build, review, preview, then targeted follow-ups.**

**New skill, `skills/promo-video/`.** It makes a video from scratch with HyperFrames, using `references/questions.md` as its question bank. `unslop-video` step 5 is now the same intake for recuts.

**First run: *The Night Shift*.**
- **The project:** an AI brains campaign reel for Midnight Softwares, in `website-midnightsoftwares/scripts/brain-night-shift/`.
- **The process:**
  - Five question rounds, 15 questions in all, then one "Build it?".
  - One logic question the answers raised: one owner can't have both freight bills and exam sheets.
  - Three storylines offered, a brief with 8 Claude's calls, and one yes before building.
- **The result:**
  - A 30 s 3D toy-diorama reel: four robots do real demo jobs and report to a constellation brain, and the owner approves on a phone.
  - 19 timed sound effects.
  - Reviewed against the spec: safe zones, 360 px read, joins, banned defaults.
- **Lessons now in the skill:**
  - Lights without shadows leak between rooms.
  - A prop has to be reachable by the character that uses it.
  - `add()` returns the parent.
  - Text over a busy room needs the room dimmed.
  - Check the font for ₹.
  - Land sound peaks, not file starts.

