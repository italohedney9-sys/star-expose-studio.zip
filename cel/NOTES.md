# cel/ — luxury-tabloid Reel pipeline (v3) — committed copy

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
