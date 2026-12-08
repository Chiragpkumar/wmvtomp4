#!/usr/bin/env python3
"""Simple GUI to convert WMV files to MP4 using ffmpeg."""

import os
import shutil
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


def find_ffmpeg() -> str | None:
    path = shutil.which("ffmpeg")
    if path:
        return path
    for candidate in (
        "/opt/homebrew/bin/ffmpeg",
        "/usr/local/bin/ffmpeg",
        "C:\\ffmpeg\\bin\\ffmpeg.exe",
    ):
        if Path(candidate).is_file():
            return candidate
    return None


class ConverterApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("WMV → MP4 Converter")
        self.geometry("520x280")
        self.resizable(False, False)
        self.configure(padx=20, pady=20)

        self.ffmpeg = find_ffmpeg()
        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.status = tk.StringVar(value="Select a WMV file to begin.")
        self._proc: subprocess.Popen | None = None

        self._build_ui()
        if not self.ffmpeg:
            self.status.set("ffmpeg not found. Install it, then restart.")
            self.convert_btn.configure(state=tk.DISABLED)

    def _build_ui(self) -> None:
        title = ttk.Label(self, text="WMV → MP4", font=("Helvetica", 18, "bold"))
        title.pack(anchor="w", pady=(0, 12))

        # Input row
        in_frame = ttk.Frame(self)
        in_frame.pack(fill="x", pady=4)
        ttk.Label(in_frame, text="Input", width=8).pack(side="left")
        ttk.Entry(in_frame, textvariable=self.input_path).pack(
            side="left", fill="x", expand=True, padx=(0, 8)
        )
        ttk.Button(in_frame, text="Browse…", command=self.browse_input).pack(side="left")

        # Output row
        out_frame = ttk.Frame(self)
        out_frame.pack(fill="x", pady=4)
        ttk.Label(out_frame, text="Output", width=8).pack(side="left")
        ttk.Entry(out_frame, textvariable=self.output_path).pack(
            side="left", fill="x", expand=True, padx=(0, 8)
        )
        ttk.Button(out_frame, text="Browse…", command=self.browse_output).pack(side="left")

        # Progress
        self.progress = ttk.Progressbar(self, mode="indeterminate")
        self.progress.pack(fill="x", pady=(16, 8))

        # Actions
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill="x", pady=4)
        self.convert_btn = ttk.Button(btn_frame, text="Convert", command=self.start_convert)
        self.convert_btn.pack(side="left")
        self.cancel_btn = ttk.Button(
            btn_frame, text="Cancel", command=self.cancel_convert, state=tk.DISABLED
        )
        self.cancel_btn.pack(side="left", padx=(8, 0))

        ttk.Label(self, textvariable=self.status, wraplength=480).pack(
            anchor="w", pady=(12, 0)
        )

    def browse_input(self) -> None:
        path = filedialog.askopenfilename(
            title="Select WMV file",
            filetypes=[
                ("WMV video", "*.wmv *.WMV"),
                ("All video", "*.wmv *.avi *.mkv *.mov *.mp4"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return
        self.input_path.set(path)
        out = str(Path(path).with_suffix(".mp4"))
        self.output_path.set(out)
        self.status.set("Ready to convert.")

    def browse_output(self) -> None:
        initial = self.output_path.get() or "converted.mp4"
        path = filedialog.asksaveasfilename(
            title="Save MP4 as",
            defaultextension=".mp4",
            initialfile=Path(initial).name,
            filetypes=[("MP4 video", "*.mp4"), ("All files", "*.*")],
        )
        if path:
            self.output_path.set(path)

    def start_convert(self) -> None:
        src = self.input_path.get().strip()
        dst = self.output_path.get().strip()

        if not src or not Path(src).is_file():
            messagebox.showerror("Missing input", "Please select a valid input video file.")
            return
        if not dst:
            messagebox.showerror("Missing output", "Please choose an output MP4 path.")
            return
        if Path(dst).resolve() == Path(src).resolve():
            messagebox.showerror("Invalid output", "Output path must differ from the input file.")
            return
        if Path(dst).exists():
            if not messagebox.askyesno("Overwrite?", f"Overwrite existing file?\n{dst}"):
                return

        Path(dst).parent.mkdir(parents=True, exist_ok=True)

        self.convert_btn.configure(state=tk.DISABLED)
        self.cancel_btn.configure(state=tk.NORMAL)
        self.progress.start(12)
        self.status.set("Converting…")

        threading.Thread(target=self._run_ffmpeg, args=(src, dst), daemon=True).start()

    def _run_ffmpeg(self, src: str, dst: str) -> None:
        assert self.ffmpeg
        cmd = [
            self.ffmpeg,
            "-y",
            "-i",
            src,
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            dst,
        ]
        try:
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            _, stderr = self._proc.communicate()
            code = self._proc.returncode
            self._proc = None
            if code == 0:
                self.after(0, self._on_success, dst)
            elif code < 0:
                self.after(0, self._on_cancelled)
            else:
                msg = stderr.strip().splitlines()[-1] if stderr.strip() else f"exit {code}"
                self.after(0, self._on_error, msg)
        except Exception as exc:  # noqa: BLE001
            self._proc = None
            self.after(0, self._on_error, str(exc))

    def cancel_convert(self) -> None:
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
            self.status.set("Cancelling…")

    def _reset_ui(self) -> None:
        self.progress.stop()
        self.convert_btn.configure(state=tk.NORMAL)
        self.cancel_btn.configure(state=tk.DISABLED)

    def _on_success(self, dst: str) -> None:
        self._reset_ui()
        size_mb = os.path.getsize(dst) / (1024 * 1024)
        self.status.set(f"Done — saved {size_mb:.1f} MB\n{dst}")
        messagebox.showinfo("Conversion complete", f"Saved:\n{dst}")

    def _on_cancelled(self) -> None:
        self._reset_ui()
        self.status.set("Conversion cancelled.")

    def _on_error(self, msg: str) -> None:
        self._reset_ui()
        self.status.set(f"Failed: {msg}")
        messagebox.showerror("Conversion failed", msg)


if __name__ == "__main__":
    app = ConverterApp()
    app.mainloop()
