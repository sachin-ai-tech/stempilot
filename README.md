# StemPilot

**Split a song into vocals, drums, bass and other — locally, from your AI agent.**

StemPilot is an agent skill plus a small Python wrapper around [Stem Fission](https://github.com/facebookresearch/stem-fission), Meta FAIR's MIT-licensed music source separation model. Everything runs on your own machine. Your audio is never uploaded.

## What it does
- **Preflight** — checks Python, uv, the official `stem-fission` CLI, ffmpeg and GPU VRAM, then recommends `v1-Large` (7 GB VRAM) or `v1-Small` (4 GB VRAM).
- **Separate** — one song or a batch, all four stems or a subset, with a dry-run plan first.
- **Verify** — writes `manifest.json` with model, timing, paths and status. No silent failures.
- **Karaoke mix** — `--karaoke` mixes drums+bass+other into `instrumental.wav`.

## Install the skill
```bash
npx skills add sachin-ai-tech/stempilot
```
Then ask your agent: "Split this song into stems" or "Make a karaoke version of track.wav".

## Use it directly
```bash
python3 skills/stem-pilot/scripts/stempilot.py preflight
python3 skills/stem-pilot/scripts/stempilot.py separate song.wav --dry-run
python3 skills/stem-pilot/scripts/stempilot.py separate song.wav --karaoke --out stems
```
First run installs the official CLI: `uv tool install --python 3.12 git+https://github.com/facebookresearch/stem-fission`
Weights download from Hugging Face: v1-Small 1.8 GB, v1-Large 4.1 GB. GPU strongly recommended.

## Honest limits
- Four fixed stems: vocals, drums, bass, other.
- StemPilot ships no model weights — it drives Meta's official CLI and checks output.
- Only separate audio you have the right to use.

## Tests
```bash
python3 -m unittest discover -s tests -v
```

## Licence
MIT. Stem Fission code and weights are MIT-licensed by Meta FAIR.
