#!/usr/bin/env python3
"""
Convert audio (MP3, WAV, FLAC, M4A, OGG) to MuseScore (.mscx / .mscz) files.

Uses Basic Pitch (Spotify) for transcription (audio → MIDI) and MuseScore CLI
for MIDI → MuseScore. Requires Basic Pitch (pip) and MuseScore.

Usage:
  python3 audio_to_musescore.py recording.wav
  python3 audio_to_musescore.py *.mp3 -o ./scores
  python3 audio_to_musescore.py song.flac --mscz
"""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".ogg"}


# ---------------------------------------------------------------------------
# MuseScore path detection (same logic as pdf_to_musescore)
# ---------------------------------------------------------------------------


def _musescore_candidates() -> list[Path]:
    cands: list[Path] = []
    for name in ("mscore", "MuseScore4", "MuseScore 4", "MuseScore3", "MuseScore 3", "MuseScore2", "MuseScore 2"):
        exe = shutil.which(name)
        if exe:
            cands.append(Path(exe))
    if platform.system() == "Darwin":
        for app in ("MuseScore 4", "MuseScore 3", "MuseScore 2", "MuseScore"):
            base = Path(f"/Applications/{app}.app/Contents/MacOS")
            for exe in ("mscore", "MuseScore4", "MuseScore3", "MuseScore"):
                p = base / exe
                if p.exists():
                    cands.append(p)
    return cands


def find_musescore(override: str | None) -> Path | None:
    if override:
        p = Path(override)
        return p if p.exists() else None
    for c in _musescore_candidates():
        if c.exists():
            return c
    return None


# ---------------------------------------------------------------------------
# Basic Pitch (audio → MIDI)
# ---------------------------------------------------------------------------


def run_basic_pitch(audio: Path, out_dir: Path) -> Path | None:
    """Run Basic Pitch: audio → MIDI. Returns path to .mid/.midi or None."""
    try:
        from basic_pitch import ICASSP_2022_MODEL_PATH
        from basic_pitch.inference import predict_and_save
    except ImportError:
        print("Basic Pitch not installed. Run: pip install basic-pitch", file=sys.stderr)
        return None

    try:
        predict_and_save(
            [str(audio)],
            str(out_dir),
            save_midi=True,
            sonify_midi=False,
            save_model_outputs=False,
            save_notes=False,
            model_or_model_path=ICASSP_2022_MODEL_PATH,
        )
    except Exception as e:
        print(f"Basic Pitch failed: {e}", file=sys.stderr)
        return None

    # Basic Pitch outputs {stem}_basic_pitch.mid
    stem = audio.stem
    for name in (f"{stem}_basic_pitch.mid", f"{stem}_basic_pitch.midi", f"{stem}.mid", f"{stem}.midi"):
        p = out_dir / name
        if p.exists():
            return p
    for f in out_dir.iterdir():
        if f.suffix.lower() in (".mid", ".midi") and stem in f.name:
            return f
    mids = list(out_dir.glob("*.mid")) + list(out_dir.glob("*.midi"))
    return mids[0] if mids else None


# ---------------------------------------------------------------------------
# MuseScore (MIDI → MuseScore)
# ---------------------------------------------------------------------------


def run_musescore_job(midi_path: Path, msc_out: Path, musescore: Path) -> bool:
    """Convert MIDI → MuseScore via mscore -j job.json."""
    job = [{"in": str(midi_path), "out": str(msc_out)}]
    job_path = midi_path.parent / "_audio2ms_job.json"
    try:
        job_path.write_text(json.dumps(job), encoding="utf-8")
        cmd = [str(musescore), "-j", str(job_path)]
        subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=120)
        return msc_out.exists()
    except subprocess.CalledProcessError as e:
        print(f"MuseScore conversion failed: {e.stderr or e.stdout or str(e)}", file=sys.stderr)
        return False
    except subprocess.TimeoutExpired:
        print("MuseScore conversion timed out.", file=sys.stderr)
        return False
    finally:
        if job_path.exists():
            job_path.unlink(missing_ok=True)


def convert_one(
    audio: Path,
    output_dir: Path,
    musescore: Path,
    out_ext: str,
) -> bool:
    with tempfile.TemporaryDirectory(prefix="audio2ms_") as tmp:
        work = Path(tmp)
        midi = run_basic_pitch(audio, work)
        if not midi:
            print(f"  Skipping (no MIDI): {audio.name}", file=sys.stderr)
            return False

        msc_name = f"{audio.stem}{out_ext}"
        msc_out = output_dir / msc_name
        msc_out.parent.mkdir(parents=True, exist_ok=True)

        if not run_musescore_job(midi, msc_out, musescore):
            return False

        print(f"  -> {msc_out}")
        return True


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Convert audio to MuseScore (.mscx / .mscz) using Basic Pitch + MuseScore CLI.",
        epilog="Requires: pip install basic-pitch, and MuseScore 3/4.",
    )
    ap.add_argument("audio", nargs="+", type=Path, help="Audio file(s): MP3, WAV, FLAC, M4A, OGG")
    ap.add_argument("-o", "--output", type=Path, default=Path("."),
                    help="Output directory (default: current)")
    ap.add_argument("--mscz", action="store_true", help="Output .mscz (compressed) instead of .mscx")
    ap.add_argument("--musescore", type=str, metavar="PATH", help="Path to MuseScore executable (mscore)")
    args = ap.parse_args()

    musescore = find_musescore(args.musescore)
    if not musescore:
        print("MuseScore not found. Install MuseScore 3 or 4, or set --musescore PATH.", file=sys.stderr)
        return 1

    out_ext = ".mscz" if args.mscz else ".mscx"
    ok = 0
    for p in args.audio:
        if not p.exists():
            print(f"File not found: {p}", file=sys.stderr)
            continue
        if p.suffix.lower() not in AUDIO_EXTS:
            print(f"Skipping unsupported format: {p} (use MP3, WAV, FLAC, M4A, OGG)", file=sys.stderr)
            continue
        if convert_one(p, args.output, musescore, out_ext):
            ok += 1

    print(f"\nConverted {ok}/{len(args.audio)} audio file(s).")
    return 0 if ok == len(args.audio) else 1


if __name__ == "__main__":
    raise SystemExit(main())
