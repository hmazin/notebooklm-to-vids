"""Simple GUI for the NLM2GVds pipeline (tkinter)."""
from __future__ import annotations

import logging
import queue
import sys
import threading
from pathlib import Path

from .config import Config
from .main import run


def _run_pipeline(
    config: Config,
    log_queue: queue.Queue,
    result_holder: list,
    error_holder: list,
) -> None:
    """Run pipeline in thread; put log records in log_queue, result in result_holder."""
    handler = QueueHandler(log_queue)
    handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    root_logger = logging.getLogger("nlm2gvds")
    root_logger.propagate = False
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)
    try:
        result = run(config, skip_google_on_error=True)
        result_holder.append(result)
    except Exception as e:
        error_holder.append(e)
        root_logger.exception("Pipeline failed")
    finally:
        root_logger.removeHandler(handler)
        log_queue.put(None)  # sentinel to stop GUI polling


class QueueHandler(logging.Handler):
    """Send log records to a queue for the GUI thread to display."""

    def __init__(self, log_queue: queue.Queue):
        super().__init__()
        self.log_queue = log_queue

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.log_queue.put(self.format(record))
        except Exception:
            self.handleError(record)


def _open_folder(path: Path) -> None:
    import subprocess
    path = Path(path).resolve()
    if not path.exists():
        return
    if sys.platform == "win32":
        subprocess.run(["explorer", "/select", str(path)], check=False)
    elif sys.platform == "darwin":
        subprocess.run(["open", "-R", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path.parent)], check=False)


def main_gui() -> int:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, scrolledtext

    root = tk.Tk()
    root.title("NLM2GVds - NotebookLM to Google Vids")
    root.minsize(520, 420)
    root.geometry("620x520")

    # Variables
    input_path = tk.StringVar(value=str(Path.cwd() / "Architectural_Thinking.mp4"))
    output_dir = tk.StringVar(value=str(Path.cwd() / "output"))
    no_google = tk.BooleanVar(value=False)
    whisper_model = tk.StringVar(value="base")
    scene_threshold = tk.DoubleVar(value=3.0)

    result_holder: list = []
    error_holder: list = []
    log_queue: queue.Queue = queue.Queue()
    running = threading.Event()

    def pick_input() -> None:
        path = filedialog.askopenfilename(
            title="Select NotebookLM MP4",
            filetypes=[("MP4 video", "*.mp4"), ("All files", "*.*")],
        )
        if path:
            input_path.set(path)

    def pick_output() -> None:
        path = filedialog.askdirectory(title="Select output directory")
        if path:
            output_dir.set(path)

    def poll_log() -> None:
        try:
            while True:
                msg = log_queue.get_nowait()
                if msg is None:
                    on_pipeline_done()
                    break
                log_text.insert(tk.END, msg + "\n")
                log_text.see(tk.END)
        except queue.Empty:
            pass
        if running.is_set():
            root.after(200, poll_log)

    def on_pipeline_done() -> None:
        running.clear()
        run_btn.config(state=tk.NORMAL)
        if error_holder:
            messagebox.showerror("Error", str(error_holder[0]))
        elif result_holder:
            res = result_holder[0]
            log_text.insert(tk.END, "\nDone.\n", "done")
            log_text.insert(tk.END, f"Manifest: {res['manifest_path']}\n", "done")
            log_text.insert(tk.END, f"Slides:   {res['slides_dir']}\n", "done")
            if res.get("slides_url"):
                log_text.insert(tk.END, f"Google Slides: {res['slides_url']}\n", "done")
            open_btn.config(state=tk.NORMAL)
            if res.get("slides_url"):
                slides_btn.config(state=tk.NORMAL)
                slides_url_holder.append(res["slides_url"])

    slides_url_holder: list = []

    def do_run() -> None:
        result_holder.clear()
        error_holder.clear()
        slides_url_holder.clear()
        open_btn.config(state=tk.DISABLED)
        slides_btn.config(state=tk.DISABLED)
        log_text.delete(1.0, tk.END)
        run_btn.config(state=tk.DISABLED)
        running.set()

        config = Config.from_env().with_overrides(
            input_path=Path(input_path.get()),
            output_dir=Path(output_dir.get()),
            no_google=no_google.get(),
            whisper_model=whisper_model.get(),
            scene_threshold=scene_threshold.get(),
        )
        thread = threading.Thread(
            target=_run_pipeline,
            args=(config, log_queue, result_holder, error_holder),
            daemon=True,
        )
        thread.start()
        root.after(200, poll_log)

    def open_output_folder() -> None:
        if result_holder:
            _open_folder(result_holder[0]["slides_dir"])

    def open_slides_url() -> None:
        if slides_url_holder:
            import webbrowser
            webbrowser.open(slides_url_holder[0])

    # Layout
    main = ttk.Frame(root, padding=10)
    main.pack(fill=tk.BOTH, expand=True)

    ttk.Label(main, text="Input MP4 (NotebookLM export):").grid(row=0, column=0, sticky=tk.W, pady=(0, 2))
    row0 = ttk.Frame(main)
    row0.grid(row=1, column=0, sticky=tk.EW, pady=(0, 8))
    main.columnconfigure(0, weight=1)
    ttk.Entry(row0, textvariable=input_path, width=50).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
    ttk.Button(row0, text="Browse...", command=pick_input).pack(side=tk.LEFT)

    ttk.Label(main, text="Output directory:").grid(row=2, column=0, sticky=tk.W, pady=(0, 2))
    row1 = ttk.Frame(main)
    row1.grid(row=3, column=0, sticky=tk.EW, pady=(0, 8))
    ttk.Entry(row1, textvariable=output_dir, width=50).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
    ttk.Button(row1, text="Browse...", command=pick_output).pack(side=tk.LEFT)

    opts = ttk.Frame(main)
    opts.grid(row=4, column=0, sticky=tk.W, pady=(0, 8))
    ttk.Checkbutton(opts, text="Skip Google Slides export (local only)", variable=no_google).pack(side=tk.LEFT, padx=(0, 16))
    ttk.Label(opts, text="Whisper:").pack(side=tk.LEFT, padx=(0, 4))
    whisper_combo = ttk.Combobox(opts, textvariable=whisper_model, values=("tiny", "base", "small", "medium", "large"), width=8, state="readonly")
    whisper_combo.pack(side=tk.LEFT, padx=(0, 16))
    ttk.Label(opts, text="Scene threshold:").pack(side=tk.LEFT, padx=(0, 4))
    ttk.Spinbox(opts, from_=1.0, to=10.0, increment=0.5, textvariable=scene_threshold, width=5).pack(side=tk.LEFT)

    btn_row = ttk.Frame(main)
    btn_row.grid(row=5, column=0, sticky=tk.W, pady=(0, 8))
    run_btn = ttk.Button(btn_row, text="Run pipeline", command=do_run)
    run_btn.pack(side=tk.LEFT, padx=(0, 8))
    open_btn = ttk.Button(btn_row, text="Open output folder", command=open_output_folder, state=tk.DISABLED)
    open_btn.pack(side=tk.LEFT, padx=(0, 8))
    slides_btn = ttk.Button(btn_row, text="Open Google Slides", command=open_slides_url, state=tk.DISABLED)
    slides_btn.pack(side=tk.LEFT)

    ttk.Label(main, text="Log:").grid(row=6, column=0, sticky=tk.W, pady=(8, 2))
    log_frame = ttk.Frame(main)
    log_frame.grid(row=7, column=0, sticky=tk.NSEW, pady=(0, 0))
    main.rowconfigure(7, weight=1)
    log_text = scrolledtext.ScrolledText(log_frame, height=14, state=tk.NORMAL, wrap=tk.WORD, font=("Consolas", 10))
    log_text.pack(fill=tk.BOTH, expand=True)
    log_text.tag_configure("done", foreground="green")

    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main_gui())
