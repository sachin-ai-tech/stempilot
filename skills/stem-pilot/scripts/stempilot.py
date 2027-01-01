#!/usr/bin/env python3
"""StemPilot: agent-friendly wrapper around Meta's Stem Fission CLI. Only separate audio you have the right to use."""
from __future__ import annotations
import argparse, json, shutil, subprocess, sys, time
from pathlib import Path

STEMS = ("vocals", "drums", "bass", "other")
MODELS = {"v1-Large": (4.1, 7, "song"), "v1-Small": (1.8, 4, "song"), "dereverb-v1-Large": (3.6, 7, "isolated vocals")}
AUDIO_SUFFIXES = {".wav", ".flac", ".mp3", ".m4a", ".ogg", ".opus", ".aiff", ".aif"}
INSTALL_CMD = ["uv", "tool", "install", "--python", "3.12", "git+https://github.com/facebookresearch/stem-fission"]

def recommend_model(vram_gb, dereverb=False):
    if dereverb:
        return "dereverb-v1-Large"
    if vram_gb is not None and vram_gb >= 7:
        return "v1-Large"
    return "v1-Small"

def detect_vram_gb():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--query-gpu=memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10, check=True).stdout.strip().splitlines()
        mib = max(int(line.strip()) for line in out if line.strip())
        return round(mib / 1024, 1)
    except (subprocess.SubprocessError, ValueError, OSError):
        return None

def preflight(vram_gb=None):
    vram = detect_vram_gb() if vram_gb is None else vram_gb
    return {"python": sys.version.split()[0], "python_ok": sys.version_info >= (3, 11), "uv": shutil.which("uv"), "stem_fission": shutil.which("stem-fission"), "ffmpeg": shutil.which("ffmpeg"), "vram_gb": vram, "recommended_model": recommend_model(vram), "install_command": " ".join(INSTALL_CMD), "note": "Weights download from Hugging Face on first run (v1-Small 1.8 GB, v1-Large 4.1 GB). GPU strongly recommended."}

def validate_stems(requested):
    bad = [s for s in requested if s not in STEMS]
    if bad:
        raise ValueError(f"unknown stem(s) {bad}; choose from {list(STEMS)}")
    return [s for s in STEMS if s in requested]

def build_command(input_path, output_dir, model, stems, quality=None):
    if model not in MODELS:
        raise ValueError(f"unknown model {model!r}; choose from {list(MODELS)}")
    cmd = ["stem-fission", str(input_path), "--model", model, "--output-dir", str(output_dir)]
    if stems and list(stems) != list(STEMS):
        cmd += ["--stems", ",".join(stems)]
    if quality:
        cmd += ["--quality", quality]
    return cmd

def find_stem_files(output_dir, stems):
    found = {}
    files = [p for p in output_dir.rglob("*") if p.is_file()] if output_dir.exists() else []
    for stem in stems:
        match = next((p for p in files if stem in p.stem.lower()), None)
        found[stem] = str(match) if match else None
    return found

def karaoke_command(stem_files, out_path):
    parts = [stem_files.get(s) for s in ("drums", "bass", "other")]
    if any(p is None for p in parts):
        raise ValueError("karaoke mix needs drums, bass and other stems")
    cmd = ["ffmpeg", "-y"]
    for p in parts:
        cmd += ["-i", str(p)]
    cmd += ["-filter_complex", "amix=inputs=3:duration=longest:normalize=0", str(out_path)]
    return cmd

def separate_one(input_path, out_root, model, stems, quality, dry_run, karaoke):
    if input_path.suffix.lower() not in AUDIO_SUFFIXES:
        raise ValueError(f"{input_path}: unsupported audio suffix {input_path.suffix!r}")
    if not dry_run and not input_path.exists():
        raise FileNotFoundError(str(input_path))
    output_dir = out_root / input_path.stem
    cmd = build_command(input_path, output_dir, model, stems, quality)
    result = {"input": str(input_path), "model": model, "stems": stems, "command": cmd, "output_dir": str(output_dir), "dry_run": dry_run, "status": "planned" if dry_run else "pending"}
    if dry_run:
        return result
    if not shutil.which("stem-fission"):
        result["status"] = "missing-cli"
        result["hint"] = "Install with: " + " ".join(INSTALL_CMD)
        return result
    output_dir.mkdir(parents=True, exist_ok=True)
    start = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    result["seconds"] = round(time.time() - start, 1)
    result["returncode"] = proc.returncode
    if proc.returncode != 0:
        result["status"] = "failed"
        result["stderr_tail"] = proc.stderr.strip()[-2000:]
        return result
    found = find_stem_files(output_dir, stems)
    result["stem_files"] = found
    missing = [s for s, p in found.items() if p is None]
    result["status"] = "ok" if not missing else "missing-stems"
    if missing:
        result["missing"] = missing
    if karaoke and not missing:
        if not shutil.which("ffmpeg"):
            result["karaoke"] = "skipped: ffmpeg not on PATH"
        else:
            out = output_dir / "instrumental.wav"
            kproc = subprocess.run(karaoke_command(found, out), capture_output=True, text=True)
            result["karaoke"] = str(out) if kproc.returncode == 0 else "failed: " + kproc.stderr.strip()[-500:]
    return result

def main(argv=None):
    parser = argparse.ArgumentParser(description="StemPilot wrapper around Stem Fission")
    sub = parser.add_subparsers(dest="command", required=True)
    p_pre = sub.add_parser("preflight")
    p_pre.add_argument("--vram-gb", type=float, default=None)
    p_sep = sub.add_parser("separate")
    p_sep.add_argument("inputs", nargs="+", type=Path)
    p_sep.add_argument("--out", type=Path, default=Path("stems"))
    p_sep.add_argument("--model", choices=list(MODELS), default=None)
    p_sep.add_argument("--stems", default=",".join(STEMS))
    p_sep.add_argument("--quality", default=None)
    p_sep.add_argument("--karaoke", action="store_true")
    p_sep.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "preflight":
        print(json.dumps(preflight(args.vram_gb), indent=2))
        return 0
    stems = validate_stems([s.strip().lower() for s in args.stems.split(",") if s.strip()])
    model = args.model or recommend_model(detect_vram_gb())
    results = [separate_one(p, args.out, model, stems, args.quality, args.dry_run, args.karaoke) for p in args.inputs]
    manifest = {"tool": "stempilot", "model": model, "results": results}
    if not args.dry_run:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0 if all(r["status"] in ("ok", "planned") for r in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
