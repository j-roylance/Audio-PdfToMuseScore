# Instrument Isolation for Basic Pitch

Split mixed audio into **stems** (vocals, drums, bass, other) using **Demucs**, so each stem can be transcribed separately with **Basic Pitch**. Basic Pitch works best with one instrument at a time; isolating first improves transcription quality.

## How it works

1. **Demucs** (Meta): mixed audio → separate stems (vocals, drums, bass, other).
2. **Optional `--to-musescore`:** run Basic Pitch on each stem → MuseScore (`.mscx` / `.mscz`).

## Prerequisites

- **Python 3.10+**
- **MuseScore 3 or 4** (only for `--to-musescore`) — [musescore.org](https://musescore.org/en/download)

**Tested on:** MacBook Pro, macOS Sequoia 15.7.3.

## Setup

**Dependencies (Demucs, Basic Pitch) are installed automatically** when you run the script. On first run, if they’re missing, it will:

1. Create a `.venv` in the project folder (if you use system Python).
2. Run `pip install -r requirements-isolate.txt` into that venv.
3. Re-run itself using the venv, then continue.

You can also install manually:

```bash
pip install -r requirements-isolate.txt
```

For `--to-musescore`, install **MuseScore 4** (or 3) from [musescore.org](https://musescore.org/en/download). The script does not install MuseScore.

**Optional launcher** `run_isolate_instruments.sh`: checks for `python3` and, on macOS with Homebrew, can install it via `brew install python3` if missing. Then runs the script (which handles pip install). Use: `./run_isolate_instruments.sh "mix.mp3"` (same args as below).

## Usage

On macOS, use `python3`:

```bash
# Isolate only — writes ./trackname_stems/{vocals,drums,bass,other}.wav
python3 isolate_instruments.py "mix.mp3"

# Output to a specific folder
python3 isolate_instruments.py "mix.wav" -o ./stems

# Karaoke-style: only vocals + no_vocals
python3 isolate_instruments.py "mix.mp3" --two-stems

# Isolate, then transcribe each stem to MuseScore
python3 isolate_instruments.py "mix.mp3" --to-musescore

# Only transcribe vocals and bass to MuseScore
python3 isolate_instruments.py "mix.mp3" --to-musescore --stems vocals,bass

# Output .mscz, use CPU for Demucs (no GPU)
python3 isolate_instruments.py "mix.mp3" --to-musescore --mscz --cpu
```

### Options

| Option | Description |
|--------|-------------|
| `-o`, `--output` | Output directory (default: current) |
| `--two-stems` | Only vocals + no_vocals (faster, karaoke-style) |
| `--model` | Demucs model (default: `htdemucs`) |
| `--cpu` | Run Demucs on CPU (use if no GPU / OOM) |
| `--to-musescore` | Run Basic Pitch + MuseScore on each stem |
| `--stems` | With `--to-musescore`, only these stems (e.g. `vocals,bass`) |
| `--mscz` | With `--to-musescore`, output .mscz instead of .mscx |
| `--musescore` | Path to MuseScore executable |

## Output layout

- **Without `--to-musescore`:** `{output}/{trackname}_stems/vocals.wav`, `drums.wav`, `bass.wav`, `other.wav` (or `vocals` + `no_vocals` with `--two-stems`).
- **With `--to-musescore`:** same stem WAVs, plus `vocals.mscx`, `bass.mscx`, etc. (or only the `--stems` you specified).

You can then run `audio_to_musescore.py` on individual stems manually if you prefer.

## Limitations

- **Demucs** is CPU/GPU intensive. Long tracks can take many minutes; use `--cpu` if you run out of GPU memory.
- **Separation quality** varies with the mix. Clean, well-produced tracks usually separate best.
- **Basic Pitch** on stems is still monophonic-per-stem; dense “other” (keys, guitars, etc.) may need manual editing in MuseScore.

## Related

- **Audio → MuseScore (no isolation):** `audio_to_musescore.py` — see [README-AUDIO.md](README-AUDIO.md).
- **PDF → MuseScore:** `pdf_to_musescore.py` — see [README](README.md).
