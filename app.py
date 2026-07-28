from __future__ import annotations

import os
import tempfile
import threading
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

try:
    from markitdown import MarkItDown
except Exception as exc:  # pragma: no cover - shown in UI
    MarkItDown = None
    MARKITDOWN_IMPORT_ERROR = exc
else:
    MARKITDOWN_IMPORT_ERROR = None


@dataclass
class ConvertedFile:
    path: Path
    markdown: str


def build_converter(enable_plugins: bool, docintel_endpoint: str, cu_endpoint: str, cu_analyzer_id: str):
    kwargs = {}
    if docintel_endpoint.strip():
        kwargs["docintel_endpoint"] = docintel_endpoint.strip()
    if cu_endpoint.strip():
        kwargs["cu_endpoint"] = cu_endpoint.strip()
    if cu_analyzer_id.strip():
        kwargs["cu_analyzer_id"] = cu_analyzer_id.strip()

    if enable_plugins:
        for plugin_arg in ("enable_plugins", "use_plugins"):
            try:
                return MarkItDown(**kwargs, **{plugin_arg: True})
            except TypeError:
                continue

    return MarkItDown(**kwargs)


def convert_path(path: Path, enable_plugins: bool, docintel_endpoint: str, cu_endpoint: str, cu_analyzer_id: str):
    suffix = path.suffix or ".bin"
    tmp_path = None
    try:
        with path.open("rb") as source, tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(source.read())
            tmp_path = Path(tmp.name)

        converter = build_converter(enable_plugins, docintel_endpoint, cu_endpoint, cu_analyzer_id)
        result = converter.convert_local(str(tmp_path))
        markdown = getattr(result, "text_content", None) or getattr(result, "markdown", "")
        return markdown, None
    except Exception as exc:
        return "", exc
    finally:
        if tmp_path is not None:
            try:
                os.remove(tmp_path)
            except OSError:
                pass


class MarkItDownGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MarkItDown GUI")
        self.geometry("1280x820")
        self.minsize(1050, 700)

        self.files: list[Path] = []
        self.outputs: dict[Path, ConvertedFile] = {}
        self.worker: threading.Thread | None = None

        self.enable_plugins = tk.BooleanVar(value=False)
        self.docintel_endpoint = tk.StringVar(value="")
        self.cu_endpoint = tk.StringVar(value="")
        self.cu_analyzer_id = tk.StringVar(value="")
        self.status_text = tk.StringVar(value="Ready")

        self._build_ui()
        self._show_initial_state()

    def _build_ui(self):
        self.configure(bg="#0f111a")

        root = ttk.Frame(self, padding=16)
        root.pack(fill="both", expand=True)

        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 12))

        title = ttk.Label(header, text="MarkItDown GUI", font=("Segoe UI", 22, "bold"))
        title.pack(anchor="w")

        subtitle = ttk.Label(
            header,
            text="Convert local files to Markdown and bundle the app into a Windows executable.",
        )
        subtitle.pack(anchor="w", pady=(4, 0))

        body = ttk.Frame(root)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=0)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body, padding=(0, 0, 12, 0))
        left.grid(row=0, column=0, sticky="ns")

        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        settings = ttk.LabelFrame(left, text="Settings", padding=12)
        settings.pack(fill="x", pady=(0, 12))

        ttk.Checkbutton(settings, text="Enable plugins", variable=self.enable_plugins).pack(anchor="w")
        self._entry(settings, "Document Intelligence endpoint", self.docintel_endpoint)
        self._entry(settings, "Content Understanding endpoint", self.cu_endpoint)
        self._entry(settings, "Content Understanding analyzer id", self.cu_analyzer_id)

        actions = ttk.LabelFrame(left, text="Files", padding=12)
        actions.pack(fill="both", expand=True)

        toolbar = ttk.Frame(actions)
        toolbar.pack(fill="x", pady=(0, 10))

        ttk.Button(toolbar, text="Add Files", command=self.add_files).pack(side="left")
        ttk.Button(toolbar, text="Remove", command=self.remove_selected).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text="Convert", command=self.convert_files).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text="Save MD", command=self.save_current).pack(side="left", padx=(8, 0))

        self.file_list = tk.Listbox(actions, height=24, exportselection=False)
        self.file_list.pack(fill="both", expand=True)
        self.file_list.bind("<<ListboxSelect>>", self.on_select_file)

        ttk.Label(left, textvariable=self.status_text).pack(fill="x", pady=(12, 0))

        preview_frame = ttk.LabelFrame(right, text="Markdown Preview", padding=12)
        preview_frame.grid(row=0, column=0, sticky="nsew")
        preview_frame.rowconfigure(0, weight=1)
        preview_frame.columnconfigure(0, weight=1)

        self.preview = scrolledtext.ScrolledText(preview_frame, wrap="word", height=30)
        self.preview.grid(row=0, column=0, sticky="nsew")

        footer = ttk.Frame(right)
        footer.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        footer.columnconfigure(0, weight=1)

        self.note = ttk.Label(
            footer,
            text="Tip: Word, PowerPoint, Excel, PDF, and plain text are supported; install markitdown[all] for the broadest coverage.",
        )
        self.note.grid(row=0, column=0, sticky="w")

    def _entry(self, parent, label, variable):
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=(10, 0))
        ttk.Label(frame, text=label).pack(anchor="w")
        ttk.Entry(frame, textvariable=variable).pack(fill="x", pady=(4, 0))

    def _show_initial_state(self):
        if MarkItDown is None:
            messagebox.showerror("MarkItDown unavailable", f"MarkItDown could not be imported:\n{MARKITDOWN_IMPORT_ERROR}")

    def add_files(self):
        chosen = filedialog.askopenfilenames(title="Select files to convert")
        if not chosen:
            return

        for item in chosen:
            path = Path(item)
            if path not in self.files:
                self.files.append(path)
                self.file_list.insert("end", path.name)

        self.status_text.set(f"Added {len(chosen)} file(s)")

    def remove_selected(self):
        selection = list(self.file_list.curselection())
        if not selection:
            return

        for index in reversed(selection):
            path = self.files.pop(index)
            self.outputs.pop(path, None)
            self.file_list.delete(index)

        self.preview.delete("1.0", "end")
        self.status_text.set("Removed selected file(s)")

    def convert_files(self):
        if MarkItDown is None:
            messagebox.showerror("Cannot convert", f"MarkItDown could not be imported:\n{MARKITDOWN_IMPORT_ERROR}")
            return

        if not self.files:
            messagebox.showinfo("No files", "Add files first.")
            return

        if self.worker and self.worker.is_alive():
            messagebox.showinfo("Busy", "A conversion is already running.")
            return

        self.status_text.set("Converting...")
        self.worker = threading.Thread(target=self._convert_worker, daemon=True)
        self.worker.start()
        self.after(100, self._poll_worker)

    def _convert_worker(self):
        self.outputs.clear()
        for path in self.files:
            markdown, error = convert_path(
                path,
                self.enable_plugins.get(),
                self.docintel_endpoint.get(),
                self.cu_endpoint.get(),
                self.cu_analyzer_id.get(),
            )
            if error:
                self.outputs[path] = ConvertedFile(path=path, markdown=f"# Error converting {path.name}\n\n{error}")
            else:
                self.outputs[path] = ConvertedFile(path=path, markdown=markdown)

    def _poll_worker(self):
        if self.worker and self.worker.is_alive():
            self.after(100, self._poll_worker)
            return

        self.status_text.set(f"Converted {len(self.outputs)} file(s)")
        self._refresh_preview()

    def on_select_file(self, _event=None):
        self._refresh_preview()

    def _current_path(self) -> Path | None:
        selection = self.file_list.curselection()
        if not selection:
            return None
        index = selection[0]
        if index >= len(self.files):
            return None
        return self.files[index]

    def _refresh_preview(self):
        path = self._current_path()
        self.preview.delete("1.0", "end")

        if path is None:
            self.preview.insert("end", "Select a file to preview its Markdown output.")
            return

        converted = self.outputs.get(path)
        if converted is None:
            self.preview.insert("end", f"{path.name}\n\nNot converted yet.")
            return

        self.preview.insert("end", converted.markdown or "")

    def save_current(self):
        path = self._current_path()
        if path is None:
            messagebox.showinfo("No file selected", "Select a converted file first.")
            return

        converted = self.outputs.get(path)
        if converted is None:
            messagebox.showinfo("Not converted", "Convert the selected file first.")
            return

        out_path = filedialog.asksaveasfilename(
            title="Save Markdown",
            defaultextension=".md",
            initialfile=f"{path.stem}.md",
            filetypes=[("Markdown", "*.md"), ("All files", "*.*")],
        )
        if not out_path:
            return

        Path(out_path).write_text(converted.markdown, encoding="utf-8")
        self.status_text.set(f"Saved {Path(out_path).name}")


def main():
    app = MarkItDownGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
