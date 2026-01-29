# Audio to MuseScore Converter

Convert audio recordings (MP3, WAV, FLAC, M4A, OGG) into MuseScore (`.mscx` or `.mscz`) files using **Basic Pitch** (Spotify) for transcription and the **MuseScore** CLI.

## How it works

1. **Basic Pitch**: Audio → MIDI (transcription).
2. **MuseScore** (CLI): MIDI → MuseScore (`.mscx` / `.mscz`).

## Prerequisites

- **Python 3.10+** (3.10 recommended on Apple Silicon Macs for Basic Pitch)
- **[Basic Pitch](https://github.com/spotify/basic-pitch)** — `pip install basic-pitch`
- **[MuseScore 3 or 4](https://musescore.org/en/download)** — notation app (used for CLI conversion)

**Tested on:** MacBook Pro, macOS Sequoia 15.7.3.

## Setup

```bash
pip install -r requirements-audio.txt
# or
pip install basic-pitch
```

Install **MuseScore 4** (or 3) from [musescore.org](https://musescore.org/en/download). The script looks for it in `/Applications/MuseScore 4.app/...` or `mscore` in `PATH`.

## Usage

On macOS, use `python3`:

```bash
# Convert a single audio file (output: current directory, .mscx)
python3 audio_to_musescore.py "My Recording.wav"

# Output as compressed .mscz
python3 audio_to_musescore.py "My Recording.wav" --mscz

# Output to a specific folder
python3 audio_to_musescore.py "song.mp3" -o ./scores

# Batch convert
python3 audio_to_musescore.py *.mp3 *.wav -o ./scores
```

### Optional: MuseScore path

If the script can’t find MuseScore:

```bash
python3 audio_to_musescore.py "recording.wav" \
  --musescore "/Applications/MuseScore 4.app/Contents/MacOS/mscore"
```

## Supported audio formats

- MP3, WAV, FLAC, M4A, OGG

## Output

- **Default:** `.mscx` (uncompressed MuseScore).
- **With `--mscz`:** `.mscz` (compressed).

Output files use the audio base name (e.g. `song.wav` → `song.mscx` or `song.mscz`).

## Limitations

- **Transcription quality** depends on the recording (clarity, single instrument vs. full mix, etc.). Basic Pitch works best with **one instrument at a time**.
- **Processing time:** Basic Pitch runs on CPU/GPU and can take a few minutes for long files.
- **MIDI import:** MuseScore uses default MIDI import settings (quantization, voicing). You may want to tweak these in MuseScore after opening the score.

## Related

- **Isolate instruments first:** use `isolate_instruments.py` to split a mix into stems (vocals, bass, etc.), then run Basic Pitch on each. See [README-ISOLATE.md](README-ISOLATE.md).
- **PDF → MuseScore:** use `pdf_to_musescore.py` (see main [README](README.md)).
