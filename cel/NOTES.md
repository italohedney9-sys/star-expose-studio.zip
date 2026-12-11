# cel/ — STAR EXPOSE Reel pipeline — committed copy

**Current Reel style (Italo approved, Dec 9, 2026): DARK KEYNOTE** → render with `TEMPLATE=keynote_template.html`.
`lux3_template.html` (luxury tabloid) stays available. Edit `keynote_src.html`, then rebuild the template:
`python3 cel/make_keynote.py` (inserts the shared line-art PROPS from lux3).

Same files as the STAR EXPOSE design system's `project/pipeline/`, plus caption-sync fixes (Dec 8, 2026).
Daily runs should use THIS copy (it is newer than the design system's).

## Caption / audio sync
- `setup.sh` runs `cel/make_timed_model.py`, which writes `~/tts/kokoro-v1.0-timed.onnx`: the same Kokoro model with its
  internal per-phoneme duration tensor exposed. `build_cel.py` then gets the real time of every phoneme (`create_timed`)
  and stores per-word `ts`/`te` in cfg.json; `lux3_template.html` shows each word and each keyword hit at `ts`.
- Build prints `word timing: REAL` when it works. If it prints `ESTIMATED`, run `python3 cel/make_timed_model.py`.
- When the phonemizer merges words ("on the", "out of") a DP alignment maps them back (log line "aligned ... (DP)").
- `ONSET = 0.035` s: consonant onsets measured ~35 ms before the predicted boundary.
- Measured on rdj_simu_snub: sentence onsets within ±50 ms of the audio.
- Spell numbers in `say` as words when possible (cleaner alignment).

## Template fixes
- Timeline date column auto-shrinks to fit (`THEN`, `NOW`, `2002` all fit). Keep labels ≤5 chars.

## Thumbnail (post cover) — every Reel
- `node cel/thumb.js cel/stories/<slug>.json` → `cel/work/<slug>/<slug>_cover.jpg`. `cel_render.js <slug> full` runs it
  automatically when the story file is named `<slug>.json`.
- Story field `thumb`: `{kicker, name:"First|Last", lines:[2 short hook lines, ≤3 words each], key:["ONE WORD"], prop, tag}`.
  The `key` word gets the crimson block — pick the most clickable word (SNUBBED, ENGAGED, SPLIT, SUED, FIRED…).
  Falls back to `cover`.
- Everything sits inside the 4:5 grid crop (y 285–1635). The script warns if content goes past it.
- Schedule it as the Instagram Reel cover: Zernio `posts_create_post` media item `instagramThumbnail` = the cover's
  raw.githubusercontent.com URL **with the commit SHA instead of `main`** (avoids GitHub's raw cache).

## Dark keynote template (keynote_template.html)
- Grammar of Lemo-Opuscar's Dark Tech Keynote (MIT), recoloured: onyx stage + 48 px hairline grid, pearl text, crimson as the ONLY accent.
- Every scene is a UI window ("EXPOSE FILE 0N") that expands in and collapses out; hook = notification storm + light reveal of the name;
  fact = figure scrambles then locks in crimson; list = rows with initials avatars (never faces); name = typed with caret; timeline = nodes
  (twist node lit in crimson); end = one lit card + cursor pressing COMMENT BELOW.
- Hook notifications show the story's own headlines: optional story field `notes` [[LABEL, "Short headline"], ...]; otherwise each
  scene's kicker + first line. NEVER invented fan quotes or comments.
- Captions: a dark toast pill, each word appears at its spoken time, keywords get a crimson block.

## Thumbnail = click magnet (Italo, Dec 9): it must make people NEED to watch the Reel
Story `thumb` fields (all optional except name/lines):
- `badge`: urgency pill on top — BREAKING, EXCLUSIVE, JUST IN, UPDATE (only if true).
- `lines`: the hook as a short question or shock line (≤3 words each), `key`: the word on the crimson block.
- `circle`: one word circled with the red tabloid marker (use instead of, or with, key).
- `redact`: {label, hidden} — the "expose": a bar hides what the Reel reveals (e.g. THE TRUTH: ███, WHO: ███, THE REASON: ███).
  `hidden` must be a real fact that the Reel actually reveals (never a fake promise). Nothing of it is visible on the cover.
- `banner`: bottom crimson strip with a play arrow — WAIT FOR THE TWIST, THE REAL STORY, SHE FINALLY ANSWERED…
Rules: curiosity gap, never clickbait that the Reel doesn't pay off; no faces/photos; max ~12 words on the cover.

## Keynote components (Dec 9 update)
- Frame 0 is readable (hook window starts open; a light glint sweeps the name instead of hiding it).
- Progress bar under the top bar, crimson fill + a tick per scene.
- `kind: "quote"`: `quote` = list of the star's EXACT words (1–3 short fragments), `who` = attribution line; each fragment is
  revealed from under an exposure bar. Use it for the twist when the source has a direct quote.

## `kind: "press"` — real headlines (Dec 9)
`items`: 2–3 [OUTLET, "Exact headline"] from outlets that really covered the story (shorten long ones with "…").
Text only, outlet named — NEVER photos of celebrities (copyright/takedowns) and never invented headlines.
Great for the scene that states the core fact ("the moment everyone saw"). `tag` can name two outlets.

## Brand mark + outro sting (Dec 9) — on EVERY Reel
Italo chose the **Paparazzi Eye** (brand/paparazzi-eye.svg): a paparazzi camera with an eye in the lens and a crimson flash star.
The last 2.1 s of every keynote Reel are the sting (automatic, `sting()` in keynote_src.html): the camera draws in, the eye opens and
searches left/right/up for the next scoop, squints, locks on the viewer; a paparazzi burst of flashes pops around it (STING_FLASHES)
with a shutter click for each one in the mix (build_cel.py, same times); then STAR EXPOSE + slogan + @ILSTARXPOSE.
Use `"tail": 3.4` in stories so the end question breathes before the sting.

## End card = binary vote (Dec 11, Italo asked for more views)
End scene option `choices: ["A answer", "B answer"]` (2 items, ≤12 chars each, e.g. FAIR / NOT FAIR, YES, CALL / NO WAY).
Draws two crimson answer chips (A / B) with "VOTE IN THE COMMENTS"; the cursor sways between them and never picks one.
Without `choices` the old COMMENT BELOW button is drawn. Caption question mirrors it: "Fair or not fair? You decide 👀👇".
Why: the gossip pages with the highest comment rate (theneighborhoodtalk, defnoodles "X or Y? You decide.") ask a two-sided question.
