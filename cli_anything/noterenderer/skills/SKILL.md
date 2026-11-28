---
name: "noterenderer-cli"
description: "Agent-native CLI harness for NoteRenderer (.nrn ink, math, graph, and dynamic geometry notebooks). Use to configure storage paths and create, inspect, edit, preview, export, and launch NoteRenderer notebooks."
---

# noterenderer-cli (`noterender`)

Stateful CLI and REPL for **NoteRenderer**, producing authentic GZIP-JSON `.nrn` notebooks compatible with `NoteRenderer.exe`.

## Entry Points

- `noterender` (primary short command)
- `noterenderer`
- `cli-anything-noterenderer`
- `python -m cli_anything.noterenderer`

## Portable Storage & Per-Machine Configuration

- Each machine can configure its own paths via `noterender config set <key> <value>` (saved to `%APPDATA%\noterenderer\config.json` on Windows or `~/.config/noterenderer/config.json` on macOS/Linux; override path with `NOTERENDERER_CONFIG`).
- Precedence: **environment variables > user config file > portable defaults**.
- Defaults:
  - `library_dir`: `D:\NoteRenderer` on Windows when `D:\` exists (auto-created on first save), else `~/Documents/NoteRenderer` (`NOTERENDERER_DIR`)
  - `save_mode`: `output_dir` or `cwd` (`NOTERENDERER_SAVE_MODE`)
  - `output_dir`: `<library_dir>/CLI` (e.g., `D:\NoteRenderer\CLI` or `~/Documents/NoteRenderer/CLI`) or CWD when `save_mode=cwd` (`NOTERENDERER_OUTPUT_DIR` / `NOTERENDERER_CLI_DIR`)
  - `filename_template`: `notebook_{timestamp}.nrn` (`NOTERENDERER_FILENAME_TEMPLATE`)
  - `exe_path`: auto-detected (`NOTERENDERER_EXE`)

## Global Options

- `--json`: Structured JSON output for agent parsing.
- `-p, --project <file.nrn>`: Target notebook for one-shot commands (auto-saves after mutations; resolves bare names in CWD then configured `output_dir`).
- `-s, --sheet <name-or-index>`: Target sheet (`0` = primary sheet, `1+` or name = secondary sheets).
- `--dry-run`: Run mutations without writing changes to disk.

## Command Groups

- `config`: `show`, `set`, `unset`, `reset`
- `notebook`: `new`, `open`, `save`, `info`, `validate`, `paper`
- `sheet`: `list`, `add`, `rename`, `remove`
- `page`: `list`, `add`, `remove`, `clear`, `resize`
- `problem`: `list`, `add`, `import-tex`, `update`, `remove`
- `graph`: `list`, `add`, `remove`
- `image`: `list`, `add`, `remove`
- `pdf`: `list`, `import`
- `geo`: `list`, `preset-list`, `draw`, `inspect-schema`, `construct`, `add-point`, `add-vec-point`, `add-segment`, `add-circle`, `add-cap`, `add-polygon`, `add-right-angle`, `add-tick`, `add-midpoint`, `add-median`, `add-angle-arc`, `build-scene`, `clear`
  - `geo construct` (accepts point IDs or unique labels): `divide-segment`, `parallel`, `perpendicular`, `altitude`, `bisector`, `intersection`, `centroid`, `orthocenter`, `circumcenter`, `incenter`, `circumcircle`, `incircle`, `reflect-point`, `reflect-line`, `translate`, `rotate`, `homothety`, `tangents`
- `stroke`: `list`, `add`, `clear`
- `export`: `preview`, `problems`, `assets`, `json`
- `library`: `list`, `search`
- `app`: `status`, `open`
- `session`: `status`, `undo`, `redo`, `history`
- `repl`: Interactive REPL (default when called with no subcommand)
