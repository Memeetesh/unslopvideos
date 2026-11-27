---
name: promo-video
description: Makes a promo, launch, campaign or feature reel from scratch for the project in the working directory, and never guesses what the person wants. It reads the repo first (product, real numbers with their sources, brand colours, fonts, logo, offers, existing videos), then asks the person in short rounds of multiple-choice questions until every decision is theirs or a clearly marked call of Claude's. It writes a brief, gets one yes, and builds the video with HyperFrames (motion graphics, 3D or generated footage), reviewed frame by frame. Use when the person asks to make, create or build a reel, promo, ad, launch video, explainer, campaign video or social video for their product, especially from an idea or a one-line brief.
license: MIT
metadata:
  author: Memeetesh
---

# Promo video, question first

A video made from a one-line idea is mostly guesses: the length, the look, who it's for, what it claims, the voice, the ending. Each guess is a place the person says "that's not what I meant" after the render. This skill turns every guess into a question before anything is built, or into a call of Claude's that is written down where the person can see and overrule it.

**The rule:** nothing reaches the video that the person didn't choose or can't see in the brief.

## 0. Before the first question

- **The build tool:** this skill builds with HyperFrames. If `/hyperframes` isn't in your skill list, tell the person in one line to run `npx hyperframes skills` (it installs the HyperFrames skills, free, needs Node 18+), and wait until they say it's done. Ask your questions meanwhile, since nothing is built before the yes.
- **No repo:** if the working directory isn't the product's repo, round 1 starts with what the repo would have answered, in one round:
  - the product and who it's for
  - the URL
  - a logo file
  - one or two brand colours
  - 1–3 real numbers they can stand behind
  - screenshots, if they have them

  Mark every fact as theirs in the brief.

## 1. Look first

Never ask what the repo can answer. Before the first question, read:

- **Product and audience:** the README, site copy (`content/`, `site.ts`, landing pages), `docs/BRAND.md` or similar.
- **Facts:** every number that could appear on screen, with its source as `file:line`. Tests that assert demo numbers are the best source. A number read off a video ("the product appears at 10 s") gets frame-scrubbed (`unslop.py scrub`), not estimated from a contact sheet.
- **Offers and CTAs:** the booking link, pre-booking caps and the URL, verbatim.
- **What the site promises:** for example "with a person signing off". A video that contradicts it needs a question, not a silent choice.
- **Brand:**
  - colours as hex, from tokens or CSS
  - display, body and figure fonts as files, checking that each one has the glyphs the copy needs (₹, €, accents) and noting a fallback face for any that don't
  - the logo files, for light and dark grounds
- **Existing videos:** the scripts or projects that made them (`scripts/*reel*`, HyperFrames or Remotion folders). They show the house style and are where a new project belongs.
- **Tools:**
  - `npx hyperframes` and its usage
  - `npx hyperframes auth status`, because catalog music needs a sign-in
  - whether 3D (Three.js) or generated footage is possible here

Write what you learned as one short paragraph in your first message, so the person sees you looked.

## 2. Ask in rounds

Ask with the question tool: 2–4 questions a round, 2–4 options each, the person can always answer "Other". [references/questions.md](references/questions.md) has the question bank and what each answer changes.

- **Every question stands alone.** It names the video and gives the context it depends on: "Your site says 'with a person signing off'. In the reel, who has the final say?"
- **Options are concrete.** They use the repo's real things: the actual features, the actual numbers, the actual offer. "Freight checker: ₹24,450 overcharged on 14 bills" beats "a feature".
- **Recommended first.** Put "(Recommended)" on one option with the reason in one clause. Recommend what the facts and brand support, not what is easiest to build.
- **Trade-offs are honest.** Say when an option costs a sign-in, money, time or credits, or risks a slop tell. For example, "glowing holographic brains are the look your unslop skill flags".
- **Order the rounds big to small:**
  1. what the video shows, how it's built, the claim constraints, and length/platform
  2. the cast (which features), the voice, and how the key objects look
  3. style, tone, the key moment and the ending
  4. **three storylines** (see 3) plus the music source
- **Check the answers against each other.** After each round, see whether the combined answers still make sense: one business that has both freight bills and exam sheets, a 15 s reel with six features, a calm tone with a punchy track. A conflict is the next question, never a silent fix.
- **Stop when nothing is left to guess.** That's when every row of the brief is either the person's answer or a marked Claude's call. Usually that takes 3–5 rounds. Never ask something you could look up, and never ask the same thing twice.

## 3. Three storylines, then one

After the big decisions, write three storylines that are different films, not three titles on one film: a different world, device and form each, with one bold choice among them. Show them as options with a preview:

- the name, its device and form
- the first 2 s exactly
- the beats in one line
- the look in one line
- the sound in one line

The person picks one. HyperFrames' `references/story.md` has the devices and forms to choose from.

## 4. The brief, then one yes

Write `BRIEF.md` in the video's project folder:

| Section | What it holds |
|---|---|
| Your decisions | Every answer, one row each, in the person's terms |
| The film in N seconds | A table of time, what you see, and the text on screen. Every line of copy appears here verbatim |
| Facts used | Every number and claim with its `file:line` source |
| Claude's calls | Every choice nobody asked about: copy, times on clocks, fonts, which result goes in the key moment, sound sources, disclosure lines. Number them so the person can say "change 3" |
| How it gets checked | What the review will measure and look at |

Also write `SPEC.md` (HyperFrames `references/spec.md`: every adjective as a number, banned defaults by name, shots by frame) and `STORYLINES.md`.

Show the film table and the Claude's calls in chat. Then ask one question: **Build it / Change the copy first / Change one of your calls.** Build only on a yes.

When the person says "just do it" or "you decide", skip the rounds but not the brief. Take the recommended option everywhere, write the brief with every choice under Claude's calls, show it, and build.

## 5. Build and review

- **Build** with HyperFrames: load `/hyperframes` and follow its contract. Put the project where the repo keeps its videos.
- **Review against the brief**, not your memory of it. Snapshot every shot and check:
  - every text line over a calm area (dim, crop or reframe whatever is busy behind it)
  - the platform safe zones (`npx hyperframes check`)
  - every line readable at 360 px (`snapshot --review`, the phone sheet)
  - the joins between scenes
  - the banned defaults
  - in 3D: light that leaks between rooms (lights don't stop at walls without shadows), props a character can actually reach, and `add()` returning the parent
- **Sound:** effects only on visible actions, each landing one frame after its picture (`npx hyperframes audio` gives each file's peak). Credit CC BY sounds in a `CREDITS.md` and tell the person the caption line.
- **Preview before the final render:** a draft render or the Studio preview. Then ask targeted questions, never "how is it?":
  - "The cold open is 2.5 s; shorter?"
  - "Is the robot on the left readable at phone size?"
  - "Keep the sound effects, or will you add music over them?"

## Do not

- Put a number, claim, testimonial or customer on screen that the repo doesn't state.
- Contradict the site's own promises without asking.
- Make a real, identifiable person appear to say or do something.
- Fill a gap silently. If it isn't the person's answer, it's a numbered Claude's call in the brief.
- Ask more than one round after the brief. A change request is answered by editing the brief and showing the changed rows.

## Checklist

- [ ] First message says what was read in the repo
- [ ] Every round's questions stand alone, have concrete options and one recommendation with a reason
- [ ] Contradictions between answers or with the site were asked, not fixed silently
- [ ] Three different storylines were offered and one was picked
- [ ] `BRIEF.md` lists every decision, every on-screen line, every fact's source and every Claude's call
- [ ] One yes before building
- [ ] Review: text readable at 360 px, safe zones, joins, banned defaults, sound measured (not heard, and said so)
- [ ] Preview shown before the final render, with targeted follow-up questions
