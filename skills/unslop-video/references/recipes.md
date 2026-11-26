# Recipes

## edit.json

Write it to `unslop/<clip>/edit.json` and run `unslop.py render unslop/<clip>/edit.json` from the project root. File paths inside it are relative to the project root. The render writes `final.mp4` (or `out`) next to the edit file, plus `<edit>.sh` with the exact ffmpeg command. It then re-probes the result into `unslop/<clip>/<out name>/`.

```json
{
  "source": "media/launch-ai.mp4",
  "out": "final.mp4",
  "target": { "size": [1080, 1920], "fps": 30 },
  "look": { "base": "clean", "deflicker": true, "grade": "eq=saturation=0.9,colorbalance=bm=0.03" },
  "style": { "font": "public/fonts/Geist-Medium.ttf", "fg": "#f5f5f0", "bg": "#0f1115" },
  "segments": [
    { "src": [6.2, 8.1], "show": "docs/screens/dashboard.png" },
    { "src": [0.6, 2.9], "speed": 1.25, "x": 0.35 },
    { "src": [11.0, 13.4], "show": "media/deploy-recording.mp4", "fit": "crop" },
    { "src": [15.2, 16.9], "x": 0.6, "grade": "eq=brightness=0.03" },
    { "card": { "dur": 2.0, "logo": "public/logo.svg", "text": "acme.dev\nDeploy previews in one click" } }
  ],
  "captions": [
    { "t": [0.1, 1.8], "text": "Every pull request\ngets a live preview" },
    { "t": [1.9, 3.7], "text": "Share the link,\nnot a screen recording" }
  ]
}
```

| Field | Meaning |
|---|---|
| `source` | The AI clip. Every `src` range refers to its timeline. |
| `out` | Output file name. Default `final.mp4`. Set it for each variant. |
| `target.size` | Output `[w, h]`, both even. Default: the source size. |
| `target.fps` | Default: the source rate. |
| `look` | `"none"`, `"clean"`, `"doc"` or `"film"`, or an object with `base` plus any of `grade` (an ffmpeg filter chain that replaces the base grade), `grain` (0–12), `deflicker`, `deband` and `soften` (0.2–0.4). It applies to AI footage only, and `none` leaves the source untouched. |
| `style` | `font` (`.ttf`/`.otf`, used for captions and cards), `fg` and `bg` as `#rrggbb`. `bg` also fills the pads and the caption boxes. |
| `segments[]` | Played in order. A segment is one of three kinds, described below. |
| `captions[]` | `t` is `[start, end]` on the **output** timeline. Put line breaks in `text` yourself. |

The three segment kinds:

- **src:** `{ "src": [a, b], "speed": 1–2, "x": 0–1, "y": 0–1, "fit": "crop"|"pad", "grade": "…" }`
  - It takes that range of the source, with its audio.
  - Output length is `(b − a) / speed`, and speed is limited to 0.5–2.
  - `x` and `y` set the crop position: 0 is left or top, 1 is right or bottom.
  - `grade` is a per-segment fix (to match a shot) that runs before the look.
- **show:** `{ "src": [a, b], "show": "path", "fit": "pad"|"crop" }`
  - Real footage or a screenshot fills `b − a` seconds while the source audio from `[a, b]` keeps playing, so the voiceover stays in sync.
  - It is never graded.
  - It pads by default, so UI is never cropped. On vertical targets it sits high (`y` 0.35), clear of the captions.
  - A short video holds its last frame.
- **card:** `{ "card": { "dur": s, "logo": "path", "text": "…", "fg": "#…", "bg": "#…" } }`
  - A solid brand background, with the logo fitted into the top-center box and the text lines centered below it.
  - It is silent.

To reorder the story, use `src` ranges in any order: a cold open is just the best range placed first. To drop something, leave its range out.

## Cutting on the voice

- `probe.json` has `pauses`: gaps in speech, found by how steady the voice band is, so they work under a music bed. With no audio the whole clip is one pause. Put every segment boundary at least 0.2 s inside one, so no word gets cut in half.
- Template promos crossfade between scenes. Find each dissolve with `unslop.py scrub <clip> <t>...`, end the outgoing segment before it and start the next on the first clean frame after it. When a template puts each line inside its own scene, these cuts are speech-safe by construction. Check `strip_cut_*.png` and `spectrum_cuts.png` after the render.
- When the voiceover runs straight through without pauses, keep its ranges contiguous and swap the picture with `show` instead of cutting.
- A `src` segment with `speed` speeds up the voice too. Use speed only on shots without speech, or where the voice stays natural at 1.15× or below.

## Looks

| Base | Use for | Grade | Grain |
|---|---|---|---|
| `none` | A source that is itself real: screen recordings, or the project's own rendered motion graphics | none | 0 |
| `clean` | Software, UI, products on plain backgrounds | `eq=saturation=0.92` | 0 |
| `doc` | People, places, behind the scenes | `eq=saturation=0.88:contrast=0.97,curves=all='0/0.02 0.5/0.5 1/0.96'` | 5 |
| `film` | Brand and lifestyle pieces | `eq=saturation=0.8:contrast=0.95,curves=all='0/0.04 0.25/0.22 0.75/0.78 1/0.94',colorbalance=rh=0.02:bh=-0.03` | 9 |

Pulling toward the brand: add `colorbalance` toward the brand accent in the shadows or midtones, in small steps of 0.02–0.05.

- A warm accent such as orange, red or amber: `colorbalance=rm=0.03:bm=-0.02`.
- A cool accent such as blue or teal: `colorbalance=bm=0.03:rm=-0.02`.
- A green accent: `colorbalance=gm=0.03`.
- Taming purple-blue AI neon: `colorbalance=bs=-0.04:bm=-0.03,eq=saturation=0.85`.

A user `.cube` LUT: `"grade": "lut3d=file=look.cube"`. Copy the LUT next to edit.json first, because filter arguments can't take paths with spaces.

## Targets

| Platform | Size | Length | Notes |
|---|---|---|---|
| TikTok, Reels, Shorts | 1080×1920 | 6–30 s | Captions sit at 70% of the height, above the platform UI. Keep the right edge clear of buttons. |
| LinkedIn, X and Instagram feed | 1080×1350 or 1080×1080 | 15–45 s | Most people watch muted, so captions carry the story. |
| YouTube, website hero, Product Hunt | 1920×1080 | 15–60 s | A silent hero loop can stay at 10 s or less. |

## Regeneration prompts (for Can't fix)

When a shot is needed but broken, write the user a regeneration prompt that avoids the tell:

- Name a static or locked-off camera, or one simple move.
- Ask for real-world light and a specific material and location.
- Describe hands doing nothing complex.
- Ask for no on-screen text and no screens facing the camera. The real UI gets swapped in afterwards.
- Keep the generation to 4–5 s so the usable part isn't the melting tail.
