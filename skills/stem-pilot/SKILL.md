---
name: stem-pilot
description: Separate a song into vocals, drums, bass and other stems locally with Meta's MIT-licensed Stem Fission model. Use when the user asks to split a song into stems, make a karaoke/instrumental version, isolate vocals, extract drums or bass, or batch-separate tracks they have the right to use.
---

# Stem Pilot

Run Meta FAIR's Stem Fission (MIT code and weights) through a small wrapper that checks the machine first, picks the right model, verifies the output stems, and writes a manifest. Audio never leaves the user's machine.

## Rules
- Only separate audio the user has the right to use. Never download songs for the user.
- Never claim a separation worked without checking manifest status and stem files.
- Weights download on first run (v1-Small 1.8 GB, v1-Large 4.1 GB). Warn before first run.
- GPU strongly recommended. On CPU-only, say plainly it can take very long.

## Workflow
1. Preflight: `python3 scripts/stempilot.py preflight`
2. If stem_fission is null: `uv tool install --python 3.12 git+https://github.com/facebookresearch/stem-fission`
3. Plan: `python3 scripts/stempilot.py separate song.wav --dry-run`
4. Separate: `python3 scripts/stempilot.py separate song.wav --out stems` or `--karaoke` for instrumental.wav
5. Report from stems/manifest.json: model, seconds, stem paths, missing stems.

## Model choice
v1-Large: 4.1 GB, 7 GB VRAM, best quality. v1-Small: 1.8 GB, 4 GB VRAM, faster. dereverb-v1-Large: strip reverb from isolated vocals.
Stems fixed: vocals, drums, bass, other.

## Troubleshooting
WAV works out of the box; convert other formats with ffmpeg if they fail. Out of VRAM: use --model v1-Small.
