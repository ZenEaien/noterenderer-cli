# NoteRenderer CLI & AI Agent Skill (`noterenderer-cli`)

Agent-native CLI, interactive REPL, and AI coding-agent skill for **NoteRenderer** — create, edit, plot, preview, export, and launch authentic `.nrn` notebooks (ink strokes, LaTeX problems, function graphs, PDF backgrounds, and dynamic 2D/3D geometry).

> [!NOTE]
> This CLI, AI agent skill, and documentation were built with the assistance of **Google Gemini**.

## Key Features

- **Authentic `.nrn` GZIP-JSON Format**: 100% compatible with `NoteRenderer.exe`, preserving all native and unknown fields with atomic locked writes.
- **Per-Machine Portable Storage**: Automatically defaults `library_dir` to `D:\NoteRenderer` and `output_dir` to `D:\NoteRenderer\CLI` on Windows when `D:\` exists (falling back to `~/Documents/NoteRenderer` and `~/Documents/NoteRenderer/CLI` otherwise), and remains fully configurable per machine via `noterender config`.
- **LaTeX Problem Cards & Batch Import**: Insert single cards or batch-split `\begin{ex}...\end{ex}` files across pages with auto-stacking layout and embedded figures.
- **Function Graphs & PDF Workflows**: Plot multi-function graphs with color legends, or import PDF worksheets as page backgrounds while embedding original PDF bytes.
- **45 Quick-Draw Toolbar Presets & Dynamic Geometry**: Draw lines, plane shapes, and 3D solids (`geo draw`), run 18 dynamic constructions (`geo construct`), or build metric-accurate 2D/3D analytical scenes (`geo build-scene`) with right-angle markers, tick marks, and angle arcs.
- **PNG Previews & Exports**: Render visual page previews (`export preview`), extract `.tex`/`.md` problems, or extract embedded PDFs and images.
- **AI Agent Skill Included**: Ships with a ready-to-use `SKILL.md` and `plugin.json` for Antigravity, Claude Code, Codex, and OpenCode.

## Requirements

- Python `>= 3.10`
- Installed dependencies (installed automatically via `pip`): `click`, `prompt_toolkit`, `Pillow`, `pymupdf`, `matplotlib`
- Optional: [NoteRenderer](https://github.com/ZenEaien/noterenderer-cli) desktop app (`NoteRenderer.exe`) for `app open`

## Installation

Install directly from GitHub:

```bash
pip install git+https://github.com/ZenEaien/noterenderer-cli.git
```

Or clone and install in editable mode:

```bash
git clone https://github.com/ZenEaien/noterenderer-cli.git
cd noterenderer-cli
pip install -e .
```

This installs three CLI entry points on `PATH`:
- `noterender` (recommended short command)
- `noterenderer`
- `cli-anything-noterenderer`

## Per-Machine Storage & Configuration

Because every user stores notebooks in a different folder (local `Documents`, Google Drive, OneDrive, Dropbox, or current project directory), `noterender` supports per-machine configuration persisted locally outside the repository:

- **Windows**: `%APPDATA%\noterenderer\config.json`
- **macOS / Linux**: `~/.config/noterenderer/config.json` (or `$XDG_CONFIG_HOME/noterenderer/config.json`)
- **Custom config file**: set `NOTERENDERER_CONFIG=/path/to/config.json`

Resolution priority: **Environment Variable > User Config File > Portable Default**.

### Configure via CLI

By default, `noterender` uses `D:\NoteRenderer` for `library_dir` and `D:\NoteRenderer\CLI` for `output_dir` on Windows when a `D:` drive exists (or `~/Documents/NoteRenderer` and `~/Documents/NoteRenderer/CLI` on systems without `D:`). You can inspect or override this anytime:

```bash
# Inspect current resolved paths and their sources
noterender --json config show

# Point to a custom NoteRenderer folder (e.g., D:\NoteRenderer or a synced folder)
noterender config set library-dir "D:\NoteRenderer"
noterender config set output-dir "D:\NoteRenderer\CLI"

# Or save bare filenames in the current working directory
noterender config set save-mode cwd

# Customize auto-generated filenames (supports {timestamp}, {date}, {time})
noterender config set filename-template "lesson_{date}_{time}.nrn"

# Optional custom NoteRenderer.exe path
noterender config set exe-path "C:\Apps\NoteRenderer\NoteRenderer.exe"

# Reset a key or all overrides
noterender config unset output-dir
noterender config reset
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `NOTERENDERER_CONFIG` | Override `config.json` path | OS config dir |
| `NOTERENDERER_DIR` | Override notebook library folder | `D:\NoteRenderer` (if `D:\` exists on Windows) else `~/Documents/NoteRenderer` |
| `NOTERENDERER_OUTPUT_DIR` | Override default CLI output folder (also honors `NOTERENDERER_CLI_DIR`) | `<library_dir>/CLI` or CWD |
| `NOTERENDERER_SAVE_MODE` | Bare-filename mode: `output_dir` or `cwd` | `output_dir` |
| `NOTERENDERER_FILENAME_TEMPLATE` | Auto-filename pattern for `notebook new` without `-o` | `notebook_{timestamp}.nrn` |
| `NOTERENDERER_EXE` | Path to `NoteRenderer.exe` | Auto-detected |

## Quick Start

```bash
# 1. Check app and storage status
noterender --json app status

# 2. Create a new notebook
noterender --json notebook new -o lesson.nrn --paper grid --pages 2 --paper-color "#fdf6e3"

# 3. Add a LaTeX problem, function graph, and 3D preset
noterender --json -p lesson.nrn problem add --title "Problem 1" \
  --tex "\\begin{ex}Analyze $y = x^2 - 2x - 3$.\\end{ex}"
noterender --json -p lesson.nrn graph add --fn "x^2-2x-3:#d32f2f" --xmin -4 --xmax 6 --ymin -6 --ymax 8 --legend
noterender --json -p lesson.nrn geo draw pyramid-parallelogram-sa --x 320 --y 540 --w 460 --h 380

# 4. Render a PNG preview of page 0
noterender --json -p lesson.nrn export preview --page 0 -o preview.png --scale 0.75

# 5. Validate and open in NoteRenderer.exe
noterender --json notebook validate lesson.nrn
noterender --json app open lesson.nrn
```

## Installing the AI Agent Skill

Copy `skills/noterenderer` into your agent's skills directory:

- **Antigravity**: `~/.gemini/config/skills/noterenderer/SKILL.md`
- **Claude Code / OpenCode**: `~/.claude/skills/noterenderer/SKILL.md` (or `.claude/skills/noterenderer/SKILL.md` in a project)
- **Codex**: `~/.codex/skills/noterenderer/SKILL.md`

You can also install the repository root as an Antigravity plugin (using `plugin.json` + `skills/noterenderer/SKILL.md`).

## Documentation & Testing

- [Architecture & `.nrn` Schema](docs/ARCHITECTURE.md)
- [Test Plan & Coverage](docs/TESTING.md)

Run the test suite:

```bash
CLI_ANYTHING_FORCE_INSTALLED=1 python -m pytest cli_anything/noterenderer/tests/ -v
```

## License

[MIT](LICENSE)
