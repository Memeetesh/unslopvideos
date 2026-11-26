# Slop tells

Each tell has a stable number. Probe flags and corpus labels use these numbers, so never renumber them; new tells get the next number. Each one also has:

- **Kind**
  - **fix:** the render repairs it.
  - **swap:** real footage replaces it.
  - **cut:** it can only be removed.
  - **flag:** it is reported with advice.
- **Weight**, which feeds the slop score.

Probe-flagged tells are marked ⚑. Confirm each flag by looking before you list it.

## Product and proof

**25 · Fake product UI** · swap · 15
Screens, laptops and phones show an invented interface with nonsense labels, lorem-like text or impossible layouts. Look at every screen in the sheet and strips. If it isn't the project's real UI, it's fake. Swap in a real screenshot or recording over the same time range, or cut it.

**26 · No product, only filler** · swap · 15
Glowing orbs, particle networks, holographic brains, robots shaking hands, neon cities and smiling people at laptops stand in for the product. The test is whether a viewer could say what the product does from the frames alone. Keep at most one mood shot and replace the rest with proof.

**27 · Mangled name or logo** · cut · 15
The product name or logo generated inside a shot comes out misspelled, warped or morphing. Cut it. The real logo goes on the end card.

## Footage

**1 · Morphing** · cut · 15
Objects, hands or faces change shape between frames, edges bend and things merge. These show up in the strips, especially near hands, rotating objects and anything that passes behind something else. End the segment before the morph starts.

**2 · Broken anatomy** · cut · 15
Extra or fused fingers, teeth that change count, eyes that drift. Check every frame with a close-up of a person. Cut it.

**3 · Gibberish text** · cut · 10
Signs, packaging, screens and documents carry text that is almost letters. Cut it, or reframe so it leaves the frame. Never blur over it in a promo, because a blur reads as hiding something.

**4 · Physics fails** · cut · 10
Liquid that pours wrong, feet sliding on the floor, objects passing through each other, hair that doesn't move. Cut it.

**5 · Frozen opening, degrading ending** ⚑ · fix · 10
Generations often sit still for their first frames and drift or melt in their last second. Check `freeze` in probe.json and `strip_tail.png`. Start each segment after the freeze and end it at least 0.5 s before a generation's end.

**6 · Exposure flicker** ⚑ · fix · 10
Brightness pumps from frame to frame. Texture shimmer is the same tell at a smaller scale: fine detail like grass, hair or fabric re-rolls every frame. The probe measures only the global part, so look at the strips for shimmer. Turn on `deflicker`.

## Texture

**7 · Waxy surfaces** · fix · 10
Skin like plastic, surfaces with no pores, fibers or sensor noise. Check `crop.png`. Grain masks it but can't restore detail, and `clean` promos with UI keep grain at 0.

**8 · Over-sharpened halos** · fix · 5
Bright outlines along edges and crunchy fine detail. Use `soften` at 0.2–0.4.

**9 · Banding** · fix · 5
Skies, gradients and dark backgrounds break into steps. Turn on `deband`, then add grain if the look allows it.

## Grade

**10 · Candy saturation** ⚑ · fix · 10
Colors more saturated than anything a camera saw. Every look already lowers saturation. Go further in a custom `grade` if the sheet still looks candy.

**11 · The AI grade** · fix · 10
Teal-and-orange everything, blooming highlights and glowing edges. Use a highlight roll-off `curves`, plus `colorbalance` toward neutral.

**12 · Shots that don't match** ⚑ · fix · 5
Stitched generations, each with its own exposure and color. `luma.per_shot` and `saturation.per_shot` show the spread. Give the outlier segment its own `grade`, for example `eq=brightness=0.04:saturation=0.9`, so it matches its neighbors before the look applies.

**31 · Off-brand palette** · fix · 10
Purple-to-blue neon and glow that match no brand color in project.md. Grade toward the brand accent and neutral, and never grade the real UI.

## Pace and frame

**13 · Floaty slow motion** · fix · 10
Everything moves at about 0.7×: hair, water, people walking through syrup. A low `motion` value is a hint, but confirm it by eye. Use a speed of 1.15–1.5.

**14 · The endless camera move** · fix · 10
Every shot is a slow push-in, orbit or drone glide. Keep the best 1.5–3 s of each.

**15 · Generator-length shots** ⚑ · fix · 10
Shots run exactly 5, 6, 8 or 10 s, the generator's default. Vary the cut lengths.

**16 · Hookless opening** · fix · 5
A scenic establishing shot or a 2–3 s logo sting comes before anything happens. Cold open on the product or the problem.

**17 · Dead-center symmetry** · fix · 5
Every subject is centered and every composition is mirrored. When reframing, set `x` and `y` off center on the subject.

## Words

**21 · Hype or template script** · fix · 10
"Introducing…", "Meet X", "In a world where", "It's not just X, it's Y", revolutionize, seamless, unlock, game-changer, the future of, and listicle triples. These appear in the voiceover script, the titles and the overlays. Rewrite the captions from the facts and write a voiceover script to re-record.

**28 · Unverifiable claims** · flag · 10
"10× faster", "trusted by 10,000+ teams", star ratings, testimonials from nobody, customer logos. Remove anything the project doesn't state. Ask the user about the rest.

**29 · Generic call to action** · fix · 5
"Get started today!", "Don't miss out", "Link in bio 🚀". Replace it with one concrete action: a URL or an install command.

**22 · Template captions** · flag · 10
Word-by-word pop-in, ALL CAPS, an emoji on every line, a highlight color on every third word. If they're burned in, flag them and suggest re-exporting without them. Your own captions follow the Words rules in SKILL.md.

## Brand and packaging

**30 · Template end card** · fix · 10
A gradient or glow logo tile, sparkles, "Thanks for watching". Replace it with a `card` segment: the real logo, URL and CTA on the brand background.

**32 · Template overlays** · cut · 5
Light leaks, lens flares, glitch frames and kinetic-type presets. Cut around them. If they're burned into a shot you need, flag them.

**23 · Gratuitous transitions** · cut · 5
Whoosh, zoom, spin, flash. Cut around them and use hard cuts.

**24 · Ken Burns on stills** · cut · 5
A slow zoom over a generated still. Cut it or shorten it hard. Real screenshots go in as `show` segments and hold still.

**34 · Wrong for the platform** · fix · 5
16:9 posted to 9:16 with blurred bars, captions under the platform buttons, or a length that misses the slot. Render one variant per target.

## Voice and sound

**18 · Off-target loudness** ⚑ · fix · 5
`loudness.I` is far from −14 LUFS. The render fixes it.

**19 · Silent or buried** ⚑ · flag · 5
No audio at all, or a stock "epic" music bed as loud as the voice. Flag it. Separating the music from the voice is out of scope.

**20 · TTS voice** · flag · 10
Even pacing, no breaths, mispronounced product names. Flag it and supply the re-record script.

**33 · AI avatar presenter** · flag · 10
An uncanny talking head with drifting lip sync and a fixed stare. Suggest a founder recording or a screen-led edit. If it stays, its AI disclosure stays.
