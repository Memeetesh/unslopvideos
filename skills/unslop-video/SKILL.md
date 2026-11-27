---
name: unslop-video
description: Turns AI-generated promo and project videos (launch videos, product and app promos, ads, feature explainers, project showcases made with Sora, Veo, Kling, Runway, Hailuo, Wan, AI avatars, template editors, or rendered from code by an AI agent) into an edit that only this project could have made. Reads the project for its real product, facts, logo, colors and fonts, audits the video for slop tells like fake UI, glowing filler, morphing, flicker, candy grade, floaty slow motion, hype voiceover, unverifiable claims and gradient end cards, then cuts, swaps in real screenshots, regrades, captions and adds a brand end card with ffmpeg. Use when the user asks to unslop, clean up, fix, polish or recut an AI video, launch video, promo or ad, or make it look less cheap or less AI-generated. Keeps watermarks and provenance intact.
license: MIT
metadata:
  author: Memeetesh
---

# Unslop video

AI promo videos fail in the same ways every time. The product never shows up and glowing orbs, holographic brains and smiling people at laptops stand in for it. Laptops display invented interfaces with nonsense labels. Every shot is a slow push-in at 0.7× speed that starts to melt in its last second. The grade is candy, the voiceover says "revolutionize" twice, the claims can't be checked, and it ends on a gradient logo with sparkles.

Unslopping keeps the footage that works, cuts the rest and puts the real product on screen. It makes every shot, word and color belong to this project. A clean promo that could advertise any product is the next template. Every run ends with a video that only this project could have made.

## What good looks like

- **The product within two seconds.** The real UI, the real object or the real problem, not a mood shot.
- **One true claim.** A plain sentence about what it does and for whom, taken from facts the project states.
- **Footage that holds up.** No morphs, no gibberish text, and every shot cut before it degrades.
- **Brand, not trend.** Grade, type and end card come from the project's own colors, font and logo.
- **Calm words.** Sentence-case captions in the safe zone, one concrete call to action.

## Run it

The script lives next to this file: `python3 <skill folder>/scripts/unslop.py`. It needs ffmpeg and Python 3. If ffmpeg is missing, give the user the one install command it prints and stop.

1. **Read the project.** If the video is about the project in the working directory, collect the following and write them to `unslop/project.md` in at most 15 lines. Write it once per project and reuse it for every clip:
   - **Product, audience and facts** from the README, `package.json` / `pyproject.toml` description and docs. Facts are things the project itself states, quoted.
   - **Brand.**
     - Accent and background colors as hex, from the Tailwind config, CSS custom properties or theme files.
     - The font file, from `public/fonts`, `@font-face` rules or `node_modules/@fontsource/*`. It must be a `.ttf` or `.otf`.
     - The logo, from `logo.*`, `public/`, `assets/` or a favicon source. SVG works if ffmpeg has librsvg, otherwise convert with `rsvg-convert -w 1200`.
   - **Proof.** Real screenshots and screen recordings, from README images, `docs/`, `screenshots/`, `.github/`, `public/` and `media/`.
   - **CTA.** The homepage URL or the install command.
   - **Source.** Whether the repo renders this video itself, for example a `make-*-reel.py`, a HyperFrames or Remotion project, or a screen-recording script. If it does, the recut can only cut, reorder, pace and re-level. The copy, palette, voice and music live in that source, so list those fixes under Can't fix with the file to change.

   If there is no repo, or the repo isn't this video's project, ask the user once, through the question tool if you have one:
   - what it is and who it is for
   - the URL
   - the logo file
   - one brand color
   - 1–3 real screenshots or a screen recording
   - the voiceover script, if the video has one

   You can't hear audio, so ask for the script whenever there is speech.
2. **Probe.** Run `unslop.py probe <clip>`. Read `unslop/<clip>/probe.json` and look at `sheet.png`, `crop.png`, `spectrum.png` and every `strip_*.png`. The flags are candidates, not verdicts. Confirm each one by looking.
   - **The sheet** is one frame every ~2 s, each stamped with its source time. Read cut points off it.
   - **`pauses`** are gaps in speech, found even under a music bed. Their edges are good to about ±0.3 s, so cut at least 0.2 s inside them. A pause can be missed where the music swells. When a cut point has none, zoom the spectrogram: `ffmpeg -ss <t-2> -t 4 -i <clip> -lavfi "highpass=f=150,showspectrumpic=s=1000x220:legend=1:stop=5000:scale=log" zoom.png`.
   - **`spectrum.png`**: speech is stacks of curved harmonics, a music bed is flat horizontal lines, and drums are thin vertical lines.
   - **`shots`** come from hard cuts only. Template edits that crossfade between scenes report one long shot. Use the sheet and the pauses to find their scenes.
   - **Scrub** before you set a cut point: `unslop.py scrub <clip> <t> <t> ...` writes one row of 12 stamped frames, 0.1 s apart, around each time, all in one image. In a dissolve both headlines are faint. Start a segment on the first frame where the old scene is fully gone, and end one before the next dissolve starts. Voice pauses alone miss by up to a second when the scenes outlast their lines.
3. **Audit.** Go through [references/tells.md](references/tells.md) and list every tell you find, one line each, as `#number  timestamp  evidence`.
4. **Triage.** Classify each clip, then show the person your audit before anything is cut:
   - **Heavy slop:** many tells across the footage, the words and the brand. Every pass.
   - **Light slop:** a mostly working promo. Fix only what the audit found, and keep its look and structure.
   - **No slop:** say so and suggest at most two changes with exact values.

   Your triage is a proposal, not a verdict. When the person said something was sloppy and you see light or no slop, ask what they see before deciding they're wrong.
5. **Ask, then brief, then one yes.** Don't guess what the person wants the recut to be. Ask with the question tool, in one or two rounds of 2–4 questions, each with concrete options, one marked "(Recommended)" with a reason. Skip any question the repo or the probe already answers.
   - **What feels sloppy to them.** List the tells you found as options (multi-select). Their answer decides which passes run.
   - **Targets:** platform, aspect and length, with options like "~25 s Reels" or "keep the full length".
   - **What must stay:** a scene, a line, a disclosure or the end card. **What must go.**
   - **Captions:** none (the video already has burned-in text) / captions for muted viewing / re-record the voice.
   - **When several clips are one campaign:** the same treatment for all, or per clip.

   Then write `unslop/<clip>/brief.md`:
   - their answers
   - your direction lines:
     - **Product:** what it does and for whom, in one plain sentence.
     - **Claim:** the one true thing the video should land, from the facts.
     - **Proof:** which real footage shows it, and where it goes in the edit.
     - **Look:** the base look plus the brand color, and the reason for both.
     - **Targets:** platforms, with aspect and length for each.
     - **Can't fix:** what needs a regenerated shot, a re-recorded voice, or a change in the repo's video source.
   - the segment list with source times and what each shows
   - numbered **Claude's calls** for every choice they didn't make

   Show it and ask one question: build it / change something. Render only on a yes.

   When they say "just do it", skip the questions but not the brief: take your recommendations, list every one as a Claude's call, show the brief, then render.
6. **Render.** Write `unslop/<clip>/edit.json` in the format in [references/recipes.md](references/recipes.md) and run `unslop.py render unslop/<clip>/edit.json`. It prints the before and after flags and writes `edit.sh`, which reruns the exact ffmpeg command.
7. **Verify.** Look at the after `sheet.png` and the strips, and check that:
   - the product shows within 2 s
   - no join shows half a dissolve or a flash frame (`strip_cut_*.png`: 3 frames either side of each join, top row before it). A faint headline that rises after the join is the next scene's own intro, which is fine.
   - no cut lands mid-word (`spectrum_cuts.png`: 3 s around each join, the white line is the join). A harmonic arc that ends exactly on the line is a clipped word. Zoom the source spectrogram there and move the cut into the bed.
   - captions are readable and inside the safe zone
   - the end card is legible
   - duration matches the plan
   - loudness is within 1 LU of −14

   Re-render at most twice per join problem. After-flags 5, 12 and 15 often come from your own `show` and `card` segments (a still screenshot reads as a freeze), so judge those on the AI segments only.
8. **Variants.** For each extra platform, copy the edit to `edit_916.json`, `edit_11.json` and so on, with its own `out`, crop positions and caption line breaks.
9. **Report** using the template at the end of this file.

## Passes

Plan the edit in this order. The render applies them in one ffmpeg graph.

1. **Cut.** Keep the strongest 1.5–3 s of each shot. Drop morphs, broken anatomy, physics fails, gibberish text and mangled logos. Trim frozen openings and the degrading last second. Cut inside `pauses` so the voiceover stays whole. When scenes crossfade, end the outgoing segment early in the gap and start the next one late in it, so the cut skips the dissolve.
2. **Proof.** Replace fake UI and abstract filler with the project's real screenshots or recordings using `show` segments, which keep the voiceover playing underneath. Cold open on the product or the problem. Keep at most one pure mood shot.
3. **Pace.** Speed floaty shots up by 1.15–1.5×. Vary shot lengths so nothing runs a generator's 5, 8 or 10 seconds. Fit the target length, 6, 15 or 30 s.
4. **Frame.** Set each segment's crop position (`x`, `y`) on its subject. Use `"fit": "pad"` when a crop would lose a watermark, the product, or text people need to read.
5. **Clean.** Turn on `deflicker`, `deband` or `soften` only for tells you found.
6. **Grade.** Use `none` when the whole source is real: a screen recording, or motion graphics the project rendered in its own colors. Use `clean` for software, UI and products on plain backgrounds, `doc` for people and places, and `film` for brand and lifestyle pieces. Pull the grade toward the brand with a custom `grade` (see recipes). Real footage is never graded: `show` segments pass through untouched, and the logo is never recolored.
7. **Texture.** Grain goes on AI footage only and is part of the look. Keep it at 0 for `clean`.
8. **Words.** Rewrite captions and on-screen text from the facts. Write a voiceover script to re-record when the voice is TTS or the script is hype.
9. **End card.** The real logo, the product name or URL, and one concrete call to action, on the brand background, for 1.5–2.5 s.
10. **Sound.** The render normalizes to −14 LUFS. Flag music beds that bury the voice, and flag TTS.

## Words

- Say what it does for whom, in words that would not fit another product. Use only the facts in `project.md`.
- No hype: revolutionize, seamless, unlock, supercharge, game-changer, next-level, cutting-edge, the future of, "Introducing…", "Meet X", "In a world where". Use "AI-powered" only when AI is the point.
- No numbers, customer counts, ratings or testimonials that the project doesn't state. Ask the user. If they don't confirm, remove them, and list them in the report.
- One call to action, and make it concrete: `Try it at acme.dev` or `npx acme init`, not `Get started today!`.
- Don't caption over burned-in on-screen text that already says the line. Add a caption only for a fact the frames don't show, such as a disclosure the recut would otherwise drop.
- Captions are sentence case, with no emoji and no exclamation marks. Keep lines to 32 characters or fewer on 9:16 and 42 or fewer on 16:9, with at most two lines. Show one idea per caption for 1–3 s. Put line breaks in `text` yourself, because ffmpeg doesn't wrap.

## Do not

- **Watermarks and AI labels.** Never remove, crop out, blur, cover or inpaint a generator watermark or AI label. If a target aspect would cut one off, pad that segment instead.
- **Provenance.** The render keeps metadata and adds an "AI-generated" comment, except with `look: none`, which declares the source real. Re-encoding drops C2PA Content Credentials, so say so in the report.
- **Invented content.** Don't invent features, claims, metrics, testimonials, reviews or customer logos, and don't put another company's logo or trademark in the video.
- **Deception.**
  - Decline edits that make a real, identifiable person appear to say or do something.
  - Decline footage styled as news, eyewitness video or evidence.
  - Don't add fake capture artifacts such as phone UI, timestamps or CCTV looks.
  - An AI avatar presenter keeps its disclosure.
- **Real footage.** Don't regrade real product footage or recolor the logo.
- **Trend swaps.** Don't swap one trend for another. No glitch, light leaks, whooshes, kinetic-type templates or lens flares to replace what you removed.
- **Overclaiming.** Never say the result looks real or is undetectable. The slop score measures craft.

## Slop score

Add up the weights in tells.md of every tell found, capped at 100. The after score counts every tell still present, including flag-only ones, because that honesty is what makes the number worth posting.

## Report

```
Direction    the six lines
Tells        #  what, where  →  cut | fixed | swapped | flagged
Score        before → after
Files        unslop/<clip>/final.mp4 (+ variants), edit.json, edit.sh
Can't fix    for each: why, and the regeneration prompt or the re-record script
Claims       anything removed because it couldn't be verified
Posting      Platforms require an AI-generated label on realistic synthetic video. Keep it on.
             Re-encoding dropped Content Credentials, if the source had them.
```

## Checklist

- [ ] project.md written from the repo or the user's answers, and every claim in the video traces to it
- [ ] The person answered the intake questions (or said "just do it"), saw `brief.md` with every Claude's call numbered, and said yes before the render
- [ ] The product or the problem is on screen within 2 s
- [ ] No fake UI, mangled logo, morph, gibberish text or degraded tail left in a kept segment
- [ ] No shot runs a generator default length, and the total fits the target
- [ ] Real footage is ungraded, and AI footage is graded toward the brand
- [ ] Captions are sentence case, inside the safe zone, at most 2 lines, with no emoji or hype
- [ ] The end card has the real logo, a URL or command, and one CTA
- [ ] Loudness is −14 ±1 LUFS and no cut lands mid-word
- [ ] Watermarks and labels are still in frame and metadata is kept
- [ ] Template check: put a competitor's name on it. If it still fits, push the proof and the claim harder
