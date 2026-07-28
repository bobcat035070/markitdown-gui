# MarkItDown GUI

A local desktop GUI for [Microsoft MarkItDown](https://github.com/microsoft/markitdown).

## Features

- Upload one or more files
- Convert Word, PowerPoint, Excel, PDF, and text files locally
- Optional MarkItDown plugin and Azure endpoint settings
- Preview and save the generated `.md`

## Why This Matters

MarkItDown is useful because it turns messy files into clean Markdown that LLMs and search tools can use directly. This GUI matters because it lowers the friction of that workflow: instead of learning commands or scripting a pipeline, you can drag in files, convert them locally, and save the output in a few clicks. That makes it practical for everyday document cleanup, note taking, indexing, and AI workflows.

## Run

```bash
pip install -e .
python app.py
```

## Build EXE

```bash
python -m pip install -U pyinstaller
python -m PyInstaller --onefile --windowed --name MarkItDownGUI app.py
```

The executable will be in `dist\MarkItDownGUI.exe`.

If you prefer, run `build.bat` instead of typing the command manually.

## Notes

- This app uses the `markitdown` Python package directly.
- The default install includes PDF, Word (`.docx`), PowerPoint (`.pptx`), and Excel (`.xlsx`) support.
- Plain text files (`.txt`) work without extra dependencies.
- For broader format coverage, install `markitdown[all]`.

## Credit

Built on top of [Microsoft MarkItDown](https://github.com/microsoft/markitdown),
the original open-source project for converting files to Markdown.
