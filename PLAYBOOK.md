# STAR EXPOSE — daily 3D Reels playbook

Instagram: @ilstarxpose (Zernio account id `6b16d7a65c5324baaa289e04`, platform `instagram`).
Brand: STAR EXPOSE — "THE STORIES THEY DON'T WANT YOU TO SEE." Audience: USA. Language of videos/captions: English.
Faceless. Style: the 3D card look in `template.html` (dark-red background, floating glyphs, 3D card that flips, gold orbit rings,
"SOURCE: TMZ" pill, white+gold Anton headline, word-synced captions, @ILSTARXPOSE CTA at the end). Every video has narration.

## Daily run (3 Reels/day)

1. **Setup**: `bash setup.sh` (Kokoro TTS from GitHub releases, scipy, soundfile). Needs ffmpeg, node + playwright chromium.
2. **Learn from the niche** (keep it short, ~10 min):
   - Scrape the latest Reels of big gossip pages with Apify `apify--instagram-reel-scraper`
     (start with: theshaderoom, popcrave, enews, hollywoodunlocked, tmz_tv, deuxmoi, pubity; drop/replace pages that fail).
   - Rank by views/plays; for the top ~10 note: hook (first line on screen + first spoken sentence), length, topic type,
     caption style, CTA. Also pull @ilstarxpose's own recent results via Zernio analytics if available.
   - Update `insights/latest.md` (overwrite: top patterns + what to do differently tomorrow) and append one dated line
     to `insights/log.md`. Apply these learnings to today's scripts (hooks, length, topic choice, CTA wording).
3. **Pick 3 stories** from tmz.com (WebSearch/WebFetch the homepage / latest news). Prefer fresh (last 24–48h), celebrity-driven,
   high-emotion stories (feuds, breakups, weddings, arrests already reported, shocking reveals, blind items).
   Skip anything already in `posted.json`. Avoid: minors, sexual content, unverified crime accusations against private people,
   tragedies/deaths told as entertainment. Verify key facts in at least one other outlet; attribute claims ("according to TMZ").
4. **Write each story** as `stories/<YYYY-MM-DD>_<n>_<short-slug>.json` (see `stories/example_eisenberg.json`):
   - 6–9 `segs` of `[narration sentence, top line, big line, card id, scale]`; first sentence = strongest hook.
     Big line max ~18 chars. Total narration 30–60 s. Last item `cta` = `[spoken CTA ending with "follow Star Expose for more.", line1, line2]`.
   - `cards`: 3–5 cards. Type A (red poster): `{"t":"A","label","icon","strip"}` with icon from `icons.py`
     (silhouette, silhouette_spark, silhouette_alert, silhouette_question, duo, duo_spark, house, tv, ring, gavel, chip, dress).
     Type B (dark panel): `{"t":"B","big","sub","small","hazard"}` or checklist `{"t":"B","small","list":[...]}`.
     Change card when the story turns (each change = a 3D flip). Never use real photos/logos of people.
   - `glyph`: a symbol that fits the topic (`?`, `$`, `★`, `♥`, `!`).
5. **Build + render**: `python3 build.py stories/<file>.json` then `node render.js <slug> full`
   (outputs `work/<slug>/<slug>.mp4` + cover). Check 2–3 stills with `node render.js <slug> stills 2 10 20` before the full render.
6. **Publish files**: copy mp4 + cover to `videos/<YYYY-MM-DD>/`, commit and push to `main`.
   Public URL: `https://raw.githubusercontent.com/italohedney9-sys/star-expose-studio.zip/main/videos/<date>/<file>.mp4`
   (check it returns 200 before using it).
7. **Schedule on Zernio** with `posts_create` (account id above, media_urls = the raw URL), at 14:00, 18:00 and 21:00
   America/Sao_Paulo (17:00, 21:00, 00:00 UTC). If a slot is already taken by an existing scheduled post, use the next free one.
   Caption template:
   ```
   <hook line> <1–2 emoji>

   <2 short lines with the key facts>. <question to the audience> 👇

   Source: TMZ

   STAR EXPOSE — The stories they don't want you to see.

   #<Name> #<Name> #CelebNews #CelebrityGossip #EntertainmentNews #StarExpose
   ```
8. **Log**: append to `posted.json` `{date, slug, title, tmz_url, zernio_post_id, scheduled_for}`; commit + push.
9. **Report** in one short message (Portuguese): the 3 stories, times scheduled, and 1–2 learnings from the niche analysis.
