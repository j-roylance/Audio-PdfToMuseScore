# Ward Choir — Sheet Music Tools

Tools to work with sheet music: **convert PDFs to MuseScore**, **transcribe audio to MuseScore**, and **isolate instruments** in a mix so transcription works better. Includes a **GUI** that runs all three.

- **PDF → MuseScore:** Audiveris (OMR) + MuseScore CLI  
- **Audio → MuseScore:** Basic Pitch + MuseScore CLI  
- **Isolate instruments:** Demucs stem separation (+ optional Basic Pitch → MuseScore)

## How it works

1. **Audiveris** (OMR): PDF → MusicXML (`.mxl` / `.musicxml`)
2. **MuseScore** (CLI): MusicXML → MuseScore (`.mscx` or `.mscz`)

## Prerequisites

- **Python 3.10+**
- **[Audiveris](https://github.com/Audiveris/audiveris)** — OMR engine
- **[MuseScore 3 or 4](https://musescore.org/en/download)** — notation app (used for CLI conversion)

**Tested on:** MacBook Pro, macOS Sequoia 15.7.3.

### Installing Audiveris (macOS)

1. Go to [Audiveris releases](https://github.com/Audiveris/audiveris/releases).
2. Download the macOS installer:
   - **Apple Silicon:** `Audiveris-*-macosx-arm64.dmg`
   - **Intel:** `Audiveris-*-macosx-x86_64.dmg`
3. Open the DMG, drag **Audiveris** into **Applications**.
4. The script will look for `/Applications/Audiveris.app/Contents/MacOS/Audiveris` (or `audiveris` in `PATH`).

### Installing MuseScore (macOS)

1. Download from [musescore.org](https://musescore.org/en/download) (or via MuseHub).
2. Install **MuseScore 4** (or 3). The script checks:
   - `/Applications/MuseScore 4.app/Contents/MacOS/mscore`
   - `/Applications/MuseScore 3.app/...`
   - and `mscore` in `PATH` if available.

## Usage

On macOS, use `python3` (not `python`):

```bash
# Convert a single PDF (output: current directory, .mscx)
python3 pdf_to_musescore.py "My Sheet Music.pdf"

# Output as compressed .mscz
python3 pdf_to_musescore.py "My Sheet Music.pdf" --mscz

# Output to a specific folder
python3 pdf_to_musescore.py "score.pdf" -o ./scores

# Batch convert all PDFs in a directory
python3 pdf_to_musescore.py *.pdf -o ./scores

# Force Audiveris to re-process (ignore cached .omr)
python3 pdf_to_musescore.py "score.pdf" --force
```

### Optional: custom paths

If the script can’t find Audiveris or MuseScore:

```bash
python3 pdf_to_musescore.py "score.pdf" \
  --audiveris "/Applications/Audiveris.app/Contents/MacOS/Audiveris" \
  --musescore "/Applications/MuseScore 4.app/Contents/MacOS/mscore"
```

## Output

- **Default:** `.mscx` (uncompressed MuseScore XML).
- **With `--mscz`:** `.mscz` (compressed), same as “Save” in MuseScore.

Output files use the PDF base name (e.g. `score.pdf` → `score.mscx` or `score.mscz`).

## Limitations

- **OMR quality** depends on scan quality, layout, and notation complexity. Clean, simple scores usually convert best; complex or handwritten scores may need manual edits in MuseScore.
- **Processing time:** Audiveris can take several minutes per multi-page PDF.
- **Formats:** Input must be PDF. Output is MuseScore only (`.mscx` / `.mscz`).

## GUI app

A **graphical interface** runs all three tools (isolate, audio→MuseScore, PDF→MuseScore) from one window:

```bash
python3 gui_app.py
# or
./run_gui.sh
```

Choose a mode, add input files (or a folder), set the output folder, adjust options, then **Run**. Log output appears in the app. Same prerequisites as the CLI tools (Audiveris + MuseScore for PDF; Demucs / Basic Pitch + MuseScore for isolate and audio).

## Testing

```bash
python3 run_tests.py
```

Runs smoke tests (CLI `--help`, optional GUI check).

## Publish to GitHub

To put this project on GitHub so others can use it:

1. **Create a new repository** on [github.com/new](https://github.com/new) (e.g. `ward-choir`, Public).
2. **From the project folder**, run:
   ```bash
   ./publish_to_github.sh
   ```
   This inits git, adds files, and commits. Then run the `git remote add` and `git push` commands it prints (use your username and repo name).

## See also

- **Audio → MuseScore:** use `audio_to_musescore.py` for MP3/WAV/FLAC etc. → MuseScore. See [README-AUDIO.md](README-AUDIO.md).
- **Isolate instruments:** use `isolate_instruments.py` to split a mix into stems for better Basic Pitch transcription. See [README-ISOLATE.md](README-ISOLATE.md).

## License

Use and modify as you like. Audiveris and MuseScore have their own licenses.
