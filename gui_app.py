#!/usr/bin/env python3
"""
GUI for Ward Choir tools: Isolate instruments, Audio → MuseScore, PDF → MuseScore.

Run: python3 gui_app.py
"""

from __future__ import annotations

import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

SCRIPT_DIR = Path(__file__).resolve().parent
AUDIO_EXTS = (".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac")


def _script(name: str) -> Path:
    return SCRIPT_DIR / name


def _python() -> str:
    return sys.executable


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def run_subprocess(cmd: list[str], cwd: Path, log_queue: queue.Queue) -> int:
    """Run cmd, forward stdout/stderr to log_queue. Return exit code."""
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        for line in proc.stdout:
            log_queue.put(("out", line))
        proc.wait()
        return proc.returncode
    except Exception as e:
        log_queue.put(("err", str(e) + "\n"))
        return -1


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------


class App:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Ward Choir — Isolate / Audio → MuseScore / PDF → MuseScore")
        self.root.minsize(520, 420)
        self.root.geometry("640x560")

        self.input_paths: list[Path] = []
        self.output_dir = Path(".")
        self.log_queue: queue.Queue = queue.Queue()
        self.running = False

        self._build_ui()
        self._poll_log()

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill=tk.BOTH, expand=True)

        # Mode
        mode_f = ttk.LabelFrame(main, text="Mode", padding=6)
        mode_f.pack(fill=tk.X, pady=(0, 8))
        self.mode = tk.StringVar(value="isolate")
        ttk.Radiobutton(mode_f, text="Isolate instruments (Demucs) — split mix into stems", variable=self.mode, value="isolate", command=self._on_mode_change).pack(anchor=tk.W)
        ttk.Radiobutton(mode_f, text="Audio → MuseScore — transcribe audio to sheet music", variable=self.mode, value="audio", command=self._on_mode_change).pack(anchor=tk.W)
        ttk.Radiobutton(mode_f, text="PDF → MuseScore — convert PDF sheet music to MuseScore", variable=self.mode, value="pdf", command=self._on_mode_change).pack(anchor=tk.W)

        # Input
        in_f = ttk.LabelFrame(main, text="Input files", padding=6)
        in_f.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        btns = ttk.Frame(in_f)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Add files…", command=self._add_files).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btns, text="Add folder…", command=self._add_folder).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btns, text="Clear", command=self._clear_inputs).pack(side=tk.LEFT)
        self.input_list = tk.Listbox(in_f, height=4, selectmode=tk.EXTENDED)
        self.input_list.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        # Output
        out_f = ttk.Frame(main)
        out_f.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(out_f, text="Output folder:").pack(side=tk.LEFT, padx=(0, 4))
        self.out_var = tk.StringVar(value=".")
        out_e = ttk.Entry(out_f, textvariable=self.out_var, width=50)
        out_e.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        ttk.Button(out_f, text="Browse…", command=self._browse_output).pack(side=tk.LEFT)

        # Options (mode-specific)
        self.opts_f = ttk.LabelFrame(main, text="Options", padding=6)
        self.opts_f.pack(fill=tk.X, pady=(0, 8))
        self._build_isolate_opts()
        self._build_audio_opts()
        self._build_pdf_opts()
        self._on_mode_change()

        # Run + Log
        run_f = ttk.Frame(main)
        run_f.pack(fill=tk.X, pady=(0, 8))
        self.run_btn = ttk.Button(run_f, text="Run", command=self._run)
        self.run_btn.pack(side=tk.LEFT, padx=(0, 8))

        log_f = ttk.LabelFrame(main, text="Output", padding=4)
        log_f.pack(fill=tk.BOTH, expand=True)
        self.log = scrolledtext.ScrolledText(log_f, height=10, wrap=tk.WORD, state=tk.DISABLED)
        self.log.pack(fill=tk.BOTH, expand=True)

    def _build_isolate_opts(self) -> None:
        f = ttk.Frame(self.opts_f)
        f.pack(fill=tk.X)
        self.isolate_two = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Two stems only (vocals + no_vocals)", variable=self.isolate_two).pack(side=tk.LEFT, padx=(0, 12))
        self.isolate_cpu = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Use CPU", variable=self.isolate_cpu).pack(side=tk.LEFT, padx=(0, 12))
        self.isolate_toms = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Then transcribe to MuseScore", variable=self.isolate_toms).pack(side=tk.LEFT, padx=(0, 12))
        self.isolate_mscz = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Output .mscz", variable=self.isolate_mscz).pack(side=tk.LEFT)
        f2 = ttk.Frame(self.opts_f)
        f2.pack(fill=tk.X, pady=(4, 0))
        ttk.Label(f2, text="Stems to transcribe (e.g. vocals,bass):").pack(side=tk.LEFT, padx=(0, 4))
        self.isolate_stems_var = tk.StringVar(value="")
        ttk.Entry(f2, textvariable=self.isolate_stems_var, width=24).pack(side=tk.LEFT)
        self.isolate_opts = (f, f2)

    def _build_audio_opts(self) -> None:
        f = ttk.Frame(self.opts_f)
        f.pack(fill=tk.X)
        self.audio_mscz = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Output .mscz (compressed)", variable=self.audio_mscz).pack(side=tk.LEFT)
        self.audio_opts = (f,)

    def _build_pdf_opts(self) -> None:
        f = ttk.Frame(self.opts_f)
        f.pack(fill=tk.X)
        self.pdf_mscz = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Output .mscz (compressed)", variable=self.pdf_mscz).pack(side=tk.LEFT, padx=(0, 12))
        self.pdf_force = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Force re-process", variable=self.pdf_force).pack(side=tk.LEFT)
        self.pdf_opts = (f,)

    def _show_opts(self, *frames: ttk.Frame) -> None:
        for c in self.opts_f.winfo_children():
            c.pack_forget()
        for f in frames:
            f.pack(fill=tk.X, pady=2)

    def _on_mode_change(self) -> None:
        m = self.mode.get()
        if m == "isolate":
            self._show_opts(*self.isolate_opts)
        elif m == "audio":
            self._show_opts(*self.audio_opts)
        else:
            self._show_opts(*self.pdf_opts)

    def _add_files(self) -> None:
        m = self.mode.get()
        if m == "pdf":
            types = [("PDF files", "*.pdf"), ("All files", "*.*")]
        else:
            types = [("Audio", "*.mp3 *.wav *.flac *.m4a *.ogg"), ("All files", "*.*")]
        paths = filedialog.askopenfilenames(filetypes=types)
        for p in paths:
            self.input_paths.append(Path(p))
            self.input_list.insert(tk.END, p)

    def _add_folder(self) -> None:
        d = filedialog.askdirectory()
        if not d:
            return
        root = Path(d)
        m = self.mode.get()
        if m == "pdf":
            exts = {".pdf"}
        else:
            exts = {e.lower() for e in AUDIO_EXTS}
        added = 0
        for f in sorted(root.iterdir()):
            if f.is_file() and f.suffix.lower() in exts:
                self.input_paths.append(f)
                self.input_list.insert(tk.END, str(f))
                added += 1
        if added == 0:
            messagebox.showinfo("Add folder", "No matching files found in that folder.")

    def _clear_inputs(self) -> None:
        self.input_paths.clear()
        self.input_list.delete(0, tk.END)

    def _browse_output(self) -> None:
        d = filedialog.askdirectory()
        if d:
            self.out_var.set(d)

    def _log(self, text: str) -> None:
        self.log.configure(state=tk.NORMAL)
        self.log.insert(tk.END, text)
        self.log.see(tk.END)
        self.log.configure(state=tk.DISABLED)

    def _poll_log(self) -> None:
        try:
            while True:
                kind, line = self.log_queue.get_nowait()
                self._log(line)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_log)

    def _run(self) -> None:
        if self.running:
            return
        paths = [Path(p) for p in self.input_list.get(0, tk.END)]
        if not paths:
            messagebox.showwarning("Run", "Add at least one input file (or folder).")
            return
        out = Path(self.out_var.get().strip() or ".")
        out.mkdir(parents=True, exist_ok=True)

        self.log.configure(state=tk.NORMAL)
        self.log.delete(1.0, tk.END)
        self.log.configure(state=tk.DISABLED)
        self.running = True
        self.run_btn.configure(state=tk.DISABLED)

        def do() -> None:
            try:
                cmd, cwd = self._build_cmd(paths, out)
                self._log(f"Running: {' '.join(cmd)}\n\n")
                code = run_subprocess(cmd, cwd, self.log_queue)
                self.log_queue.put(("out", f"\nExit code: {code}\n"))
            finally:
                self.root.after(0, self._run_done)

        threading.Thread(target=do, daemon=True).start()

    def _run_done(self) -> None:
        self.running = False
        self.run_btn.configure(state=tk.NORMAL)

    def _build_cmd(self, paths: list[Path], out: Path) -> tuple[list[str], Path]:
        py = _python()
        cwd = SCRIPT_DIR
        base = [py, "-u"]

        if self.mode.get() == "isolate":
            script = str(_script("isolate_instruments.py"))
            cmd = base + [script, "-o", str(out)]
            if self.isolate_two.get():
                cmd.append("--two-stems")
            if self.isolate_cpu.get():
                cmd.append("--cpu")
            if self.isolate_toms.get():
                cmd.append("--to-musescore")
                if self.isolate_mscz.get():
                    cmd.append("--mscz")
                s = self.isolate_stems_var.get().strip()
                if s:
                    cmd.extend(["--stems", s])
            cmd.extend(str(p) for p in paths)
            return cmd, cwd

        if self.mode.get() == "audio":
            script = str(_script("audio_to_musescore.py"))
            cmd = base + [script, "-o", str(out)]
            if self.audio_mscz.get():
                cmd.append("--mscz")
            cmd.extend(str(p) for p in paths)
            return cmd, cwd

        # PDF
        script = str(_script("pdf_to_musescore.py"))
        cmd = base + [script, "-o", str(out)]
        if self.pdf_mscz.get():
            cmd.append("--mscz")
        if self.pdf_force.get():
            cmd.append("--force")
        cmd.extend(str(p) for p in paths)
        return cmd, cwd

    def run(self) -> None:
        self.root.mainloop()


def main() -> int:
    app = App()
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
