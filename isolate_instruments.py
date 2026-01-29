#!/usr/bin/env python3
"""
Isolate instruments in mixed audio (Demucs) so Basic Pitch can transcribe each stem well.

Splits audio into stems (vocals, drums, bass, other). Optionally runs Basic Pitch + MuseScore
on each stem (--to-musescore). Requires Demucs; for --to-musescore also needs basic-pitch + MuseScore.

Usage:
  python3 isolate_instruments.py "mix.mp3"
  python3 isolate_instruments.py "mix.wav" -o ./stems
  python3 isolate_instruments.py "mix.mp3" --two-stems --to-musescore
  python3 isolate_instruments.py "mix.mp3" --to-musescore --stems vocals,bass
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac"}
DEMUCS_STEMS_4 = ("vocals", "drums", "bass", "other")
DEMUCS_STEMS_2 = ("vocals", "no_vocals")


# ---------------------------------------------------------------------------
# Dependency install (pip install -r requirements-isolate.txt)
# ---------------------------------------------------------------------------


def _script_dir() -> Path:
    return Path(__file__).resolve().parent


def _requirements_path() -> Path:
    return _script_dir() / "requirements-isolate.txt"


def _venv_dir() -> Path:
    return _script_dir() / ".venv"


def _venv_python() -> Path:
    root = _venv_dir()
    return root / "bin" / "python" if os.name != "nt" else root / "Scripts" / "python.exe"


def _in_project_venv() -> bool:
    try:
        return Path(sys.prefix).resolve() == _venv_dir().resolve()
    except Exception:
        return False


def _ensure_venv() -> bool:
    """Create .venv in script dir if missing. Return True on success."""
    vd = _venv_dir()
    if vd.is_dir():
        return True
    print("Creating virtual environment (.venv) ...", file=sys.stderr)
    try:
        subprocess.run(
            [sys.executable, "-m", "venv", str(vd)],
            check=True, capture_output=True, text=True, timeout=120,
        )
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return False


def _install_requirements() -> bool:
    """Run pip install -r requirements-isolate.txt (current interpreter). Return True on success."""
    req = _requirements_path()
    if not req.exists():
        print(f"Requirements file not found: {req}", file=sys.stderr)
        return False
    print("Installing dependencies (pip install -r requirements-isolate.txt) ...", file=sys.stderr)
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(req)],
            check=True, capture_output=False, timeout=600,
        )
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as e:
        print(f"pip install failed: {e}", file=sys.stderr)
        return False


def _install_into_venv() -> bool:
    """Install requirements into .venv. Return True on success."""
    req = _requirements_path()
    py = _venv_python()
    if not req.exists() or not py.exists():
        return False
    print("Installing dependencies into .venv (pip install -r requirements-isolate.txt) ...", file=sys.stderr)
    try:
        subprocess.run(
            [str(py), "-m", "pip", "install", "-r", str(req)],
            check=True, capture_output=False, timeout=600,
        )
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as e:
        print(f"pip install failed: {e}", file=sys.stderr)
        return False


def _reexec_with_venv() -> None:
    """Re-run this script with .venv Python. Never returns."""
    py = _venv_python()
    if not py.exists():
        sys.exit(1)
    os.execv(str(py), [str(py), *sys.argv])


def _demucs_available() -> bool:
    """True if 'python -m demucs --help' succeeds."""
    try:
        subprocess.run(
            [sys.executable, "-m", "demucs", "--help"],
            capture_output=True, check=True, timeout=30,
        )
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return False


def _basic_pitch_available() -> bool:
    """True if basic_pitch can be imported."""
    try:
        from basic_pitch.inference import predict_and_save  # noqa: F401
        return True
    except ImportError:
        return False


def ensure_demucs() -> bool:
    """Ensure Demucs is available; run pip install -r requirements-isolate.txt if not. Return True if OK."""
    if _demucs_available():
        return True
    if _in_project_venv():
        if _install_requirements() and _demucs_available():
            return True
        return False
    if _ensure_venv() and _install_into_venv():
        _reexec_with_venv()
    return False
    # unreachable if re-exec succeeds


def ensure_basic_pitch() -> bool:
    """Ensure Basic Pitch is available; run pip install -r requirements-isolate.txt if not. Return True if OK."""
    if _basic_pitch_available():
        return True
    if _in_project_venv():
        if _install_requirements() and _basic_pitch_available():
            return True
        return False
    if _ensure_venv() and _install_into_venv():
        _reexec_with_venv()
    return False


# ---------------------------------------------------------------------------
# Demucs (source separation)
# ---------------------------------------------------------------------------


def run_demucs(
    audio: Path,
    out_root: Path,
    *,
    two_stems: bool = False,
    model: str = "htdemucs",
    cpu: bool = False,
) -> Path | None:
    """Run Demucs. Returns path to track folder (containing vocals.wav, etc.) or None."""
    cmd = [
        sys.executable, "-m", "demucs",
        "-n", model,
        "-o", str(out_root),
    ]
    if two_stems:
        cmd.extend(["--two-stems", "vocals"])
    if cpu:
        cmd.extend(["-d", "cpu"])
    cmd.append(str(audio))

    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=3600)
    except subprocess.CalledProcessError as e:
        print(f"Demucs failed: {e.stderr or e.stdout or str(e)}", file=sys.stderr)
        return None
    except subprocess.TimeoutExpired:
        print("Demucs timed out (1 h).", file=sys.stderr)
        return None

    # Demucs writes out_root/model/trackname/{stems}.wav
    track_dir = out_root / model / audio.stem
    if not track_dir.is_dir():
        return None
    return track_dir


def copy_stems_to(track_dir: Path, dest: Path, two_stems: bool) -> list[Path]:
    """Copy stem WAVs into dest, return list of copied paths."""
    dest.mkdir(parents=True, exist_ok=True)
    stems = DEMUCS_STEMS_2 if two_stems else DEMUCS_STEMS_4
    copied: list[Path] = []
    for s in stems:
        src = track_dir / f"{s}.wav"
        if not src.exists():
            continue
        dst = dest / f"{s}.wav"
        shutil.copy2(src, dst)
        copied.append(dst)
    return copied


# ---------------------------------------------------------------------------
# MuseScore path detection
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
# Basic Pitch + MuseScore (reused logic for --to-musescore)
# ---------------------------------------------------------------------------


def run_basic_pitch(audio: Path, out_dir: Path) -> Path | None:
    """Basic Pitch: audio → MIDI. Returns path to .mid or None."""
    try:
        from basic_pitch import ICASSP_2022_MODEL_PATH
        from basic_pitch.inference import predict_and_save
    except ImportError:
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
    except Exception:
        return None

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


def run_musescore_job(midi_path: Path, msc_out: Path, musescore: Path) -> bool:
    """MIDI → MuseScore via mscore -j."""
    job = [{"in": str(midi_path), "out": str(msc_out)}]
    job_path = midi_path.parent / "_isolate2ms_job.json"
    try:
        job_path.write_text(json.dumps(job), encoding="utf-8")
        subprocess.run(
            [str(musescore), "-j", str(job_path)],
            check=True, capture_output=True, text=True, timeout=120,
        )
        return msc_out.exists()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return False
    finally:
        if job_path.exists():
            job_path.unlink(missing_ok=True)


def stem_to_musescore(stem_wav: Path, msc_out: Path, musescore: Path) -> bool:
    """Transcribe one stem to MuseScore. stem_wav e.g. vocals.wav -> msc_out e.g. vocals.mscx."""
    with tempfile.TemporaryDirectory(prefix="isolate_bp_") as tmp:
        work = Path(tmp)
        midi = run_basic_pitch(stem_wav, work)
        if not midi:
            return False
        return run_musescore_job(midi, msc_out, musescore)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def process_one(
    audio: Path,
    output_dir: Path,
    two_stems: bool,
    model: str,
    cpu: bool,
    to_musescore: bool,
    stems_filter: set[str] | None,
    musescore: Path | None,
    out_ext: str,
) -> bool:
    stem_dir = output_dir / f"{audio.stem}_stems"
    with tempfile.TemporaryDirectory(prefix="demucs_") as tmp:
        root = Path(tmp)
        track_dir = run_demucs(audio, root, two_stems=two_stems, model=model, cpu=cpu)
        if not track_dir:
            print(f"  Demucs failed: {audio.name}", file=sys.stderr)
            return False

        stems = copy_stems_to(track_dir, stem_dir, two_stems)
        if not stems:
            print(f"  No stems produced: {audio.name}", file=sys.stderr)
            return False

    print(f"  -> {stem_dir}")
    for s in stems:
        print(f"      {s.name}")

    if not to_musescore:
        return True

    if not musescore:
        print("  MuseScore not found; skipping --to-musescore.", file=sys.stderr)
        return True

    allowed = stems_filter
    for wav in stems:
        name = wav.stem
        if allowed is not None and name not in allowed:
            continue
        msc = stem_dir / f"{name}{out_ext}"
        print(f"      Transcribing {name} -> {msc.name} ...")
        if stem_to_musescore(wav, msc, musescore):
            print(f"        -> {msc.name}")
        else:
            print(f"        (failed {name})", file=sys.stderr)

    return True


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Isolate instruments (Demucs) so Basic Pitch can transcribe each stem. Optional: run Basic Pitch + MuseScore on stems.",
        epilog="Dependencies (demucs, basic-pitch) auto-install when missing (pip install -r requirements-isolate.txt). For --to-musescore: MuseScore 3/4 required.",
    )
    ap.add_argument("audio", nargs="+", type=Path, help="Audio file(s) to separate")
    ap.add_argument("-o", "--output", type=Path, default=Path("."),
                    help="Output directory (default: current)")
    ap.add_argument("--two-stems", action="store_true",
                    help="Only vocals + no_vocals (karaoke-style)")
    ap.add_argument("--model", type=str, default="htdemucs",
                    help="Demucs model (default: htdemucs)")
    ap.add_argument("--cpu", action="store_true", help="Run Demucs on CPU")
    ap.add_argument("--to-musescore", action="store_true",
                    help="Run Basic Pitch + MuseScore on each stem")
    ap.add_argument("--stems", type=str, metavar="LIST",
                    help="With --to-musescore, only these stems (comma-separated, e.g. vocals,bass)")
    ap.add_argument("--mscz", action="store_true",
                    help="With --to-musescore, output .mscz instead of .mscx")
    ap.add_argument("--musescore", type=str, metavar="PATH",
                    help="Path to MuseScore executable (mscore)")
    args = ap.parse_args()

    if not ensure_demucs():
        print("Demucs not available. Install with: pip install -r requirements-isolate.txt", file=sys.stderr)
        return 1

    stems_filter: set[str] | None = None
    if args.stems:
        stems_filter = {s.strip().lower() for s in args.stems.split(",") if s.strip()}
        valid = set(DEMUCS_STEMS_4) | set(DEMUCS_STEMS_2)
        invalid = stems_filter - valid
        if invalid:
            print(f"Unknown stems: {invalid}. Valid: {', '.join(sorted(valid))}", file=sys.stderr)
            return 1

    musescore = find_musescore(args.musescore) if args.to_musescore else None
    if args.to_musescore and not musescore:
        print("MuseScore not found. Install MuseScore 3/4 or set --musescore PATH.", file=sys.stderr)
        return 1
    if args.to_musescore and not ensure_basic_pitch():
        print("Basic Pitch not available. Install with: pip install -r requirements-isolate.txt", file=sys.stderr)
        return 1

    out_ext = ".mscz" if args.mscz else ".mscx"
    ok = 0
    for p in args.audio:
        if not p.exists():
            print(f"File not found: {p}", file=sys.stderr)
            continue
        if p.suffix.lower() not in AUDIO_EXTS:
            print(f"Skipping unsupported format: {p}", file=sys.stderr)
            continue
        if process_one(
            p, args.output,
            two_stems=args.two_stems,
            model=args.model,
            cpu=args.cpu,
            to_musescore=args.to_musescore,
            stems_filter=stems_filter,
            musescore=musescore,
            out_ext=out_ext,
        ):
            ok += 1

    print(f"\nProcessed {ok}/{len(args.audio)} file(s).")
    return 0 if ok == len(args.audio) else 1


if __name__ == "__main__":
    raise SystemExit(main())
