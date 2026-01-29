#!/usr/bin/env python3
"""
Convert PDF sheet music to MuseScore (.mscx / .mscz) files.

Uses Audiveris for OMR (PDF → MusicXML) and MuseScore CLI for MusicXML → MuseScore.
Requires both Audiveris and MuseScore to be installed.

Usage:
  python pdf_to_musescore.py sheet_music.pdf
  python pdf_to_musescore.py *.pdf -o ./scores
  python pdf_to_musescore.py doc.pdf --mscz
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


# ---------------------------------------------------------------------------
# Path detection
# ---------------------------------------------------------------------------


def _audiveris_candidates() -> list[Path]:
    cands: list[Path] = []
    exe = shutil.which("audiveris")
    if exe:
        cands.append(Path(exe))
    if platform.system() == "Darwin":
        for name in ("Audiveris", "Audiveris5"):
            p = Path(f"/Applications/{name}.app/Contents/MacOS/Audiveris")
            if p.exists():
                cands.append(p)
            p = Path(f"/Applications/{name}.app/Contents/MacOS/audiveris")
            if p.exists():
                cands.append(p)
    return cands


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


def find_audiveris(override: str | None) -> Path | None:
    if override:
        p = Path(override)
        return p if p.exists() else None
    for c in _audiveris_candidates():
        if c.exists():
            return c
    return None


def find_musescore(override: str | None) -> Path | None:
    if override:
        p = Path(override)
        return p if p.exists() else None
    for c in _musescore_candidates():
        if c.exists():
            return c
    return None


# ---------------------------------------------------------------------------
# Conversion steps
# ---------------------------------------------------------------------------


def run_audiveris(pdf: Path, out_dir: Path, audiveris: Path, force: bool) -> Path | None:
    """Run Audiveris OMR: PDF -> MusicXML. Returns path to .mxl/.musicxml/.xml or None."""
    cmd = [
        str(audiveris),
        "-batch",
        "-transcribe",
        "-export",
        "-output", str(out_dir),
    ]
    if force:
        cmd.append("-force")
    cmd.extend(["--", str(pdf)])

    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=600)
    except subprocess.CalledProcessError as e:
        print(f"Audiveris failed: {e.stderr or e.stdout or str(e)}", file=sys.stderr)
        return None
    except subprocess.TimeoutExpired:
        print("Audiveris timed out (10 min).", file=sys.stderr)
        return None

    base = pdf.stem
    def find_in(d: Path) -> Path | None:
        for ext in (".mxl", ".musicxml", ".xml"):
            p = d / f"{base}{ext}"
            if p.exists():
                return p
        for f in d.iterdir():
            if f.is_file() and f.suffix.lower() in (".mxl", ".musicxml", ".xml") and base in f.name:
                return f
        return None
    found = find_in(out_dir)
    if found:
        return found
    # Audiveris may use a book subfolder
    sub = out_dir / base
    if sub.is_dir():
        found = find_in(sub)
        if found:
            return found
    return None


def run_musescore_job(
    musicxml: Path,
    msc_out: Path,
    musescore: Path,
) -> bool:
    """Convert MusicXML -> MuseScore via mscore -j job.json."""
    job = [{"in": str(musicxml), "out": str(msc_out)}]
    job_path = musicxml.parent / "_conversion_job.json"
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
    pdf: Path,
    output_dir: Path,
    audiveris: Path,
    musescore: Path,
    out_ext: str,
    force: bool,
) -> bool:
    with tempfile.TemporaryDirectory(prefix="pdf2ms_") as tmp:
        work = Path(tmp)
        musicxml = run_audiveris(pdf, work, audiveris, force)
        if not musicxml:
            print(f"  Skipping (no MusicXML): {pdf.name}", file=sys.stderr)
            return False

        msc_name = f"{pdf.stem}{out_ext}"
        msc_out = output_dir / msc_name
        msc_out.parent.mkdir(parents=True, exist_ok=True)

        if not run_musescore_job(musicxml, msc_out, musescore):
            return False

        print(f"  -> {msc_out}")
        return True


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Convert PDF sheet music to MuseScore (.mscx / .mscz) using Audiveris OMR + MuseScore CLI.",
        epilog="Requires Audiveris (https://github.com/Audiveris/audiveris) and MuseScore 3/4.",
    )
    ap.add_argument("pdfs", nargs="+", type=Path, help="PDF file(s) to convert")
    ap.add_argument("-o", "--output", type=Path, default=Path("."),
                    help="Output directory (default: current)")
    ap.add_argument("--mscz", action="store_true", help="Output .mscz (compressed) instead of .mscx")
    ap.add_argument("--force", action="store_true", help="Force Audiveris to re-process")
    ap.add_argument("--audiveris", type=str, metavar="PATH", help="Path to Audiveris executable")
    ap.add_argument("--musescore", type=str, metavar="PATH", help="Path to MuseScore executable (mscore)")
    args = ap.parse_args()

    audiveris = find_audiveris(args.audiveris)
    musescore = find_musescore(args.musescore)

    if not audiveris:
        print("Audiveris not found. Install from https://github.com/Audiveris/audiveris/releases "
              "or set --audiveris PATH.", file=sys.stderr)
        return 1
    if not musescore:
        print("MuseScore not found. Install MuseScore 3 or 4, or set --musescore PATH.", file=sys.stderr)
        return 1

    out_ext = ".mscz" if args.mscz else ".mscx"
    ok = 0
    for p in args.pdfs:
        if not p.exists():
            print(f"File not found: {p}", file=sys.stderr)
            continue
        if p.suffix.lower() != ".pdf":
            print(f"Skipping non-PDF: {p}", file=sys.stderr)
            continue
        if convert_one(p, args.output, audiveris, musescore, out_ext, args.force):
            ok += 1

    print(f"\nConverted {ok}/{len(args.pdfs)} PDF(s).")
    return 0 if ok == len(args.pdfs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
