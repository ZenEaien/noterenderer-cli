# NoteRenderer CLI Architecture (`noterenderer-cli`)

## Overview

`noterenderer-cli` (aliases: `noterender`, `noterenderer`, `cli-anything-noterenderer`) is a stateful, agent-native CLI harness for **NoteRenderer** — an ink, LaTeX, graphing, and dynamic geometry notebook application.

- **Installed Windows Executable**: auto-detected via `NOTERENDERER_EXE`, `config.json` (`exe_path`), `%LOCALAPPDATA%\Programs\NoteRenderer\NoteRenderer.exe`, or Windows Registry.
- **Per-Machine Configuration File**: `%APPDATA%\noterenderer\config.json` (Windows) or `$XDG_CONFIG_HOME/noterenderer/config.json` (POSIX), overridable via `NOTERENDERER_CONFIG`.
- **Default Notebook Library**: `D:\NoteRenderer` on Windows when `D:\` exists (auto-created on first save), else `~/Documents/NoteRenderer` (override via `NOTERENDERER_DIR` or `noterender config set library-dir <path>`).
- **Default CLI Output Directory**: `<library_dir>/CLI` (e.g., `D:\NoteRenderer\CLI` or `~/Documents/NoteRenderer/CLI`) when `save_mode=output_dir`, or current working directory when `save_mode=cwd` (override via `NOTERENDERER_OUTPUT_DIR` / `NOTERENDERER_CLI_DIR` or `noterender config set output-dir <path>`).
- **Primary File Format**: `.nrn` (GZIP-compressed UTF-8 JSON).

---

## Verified `.nrn` File Schema

Every `.nrn` file is a GZIP-compressed JSON object (`format: "NoteRenderer"`, `version: 1`):

```json
{
  "format": "NoteRenderer",
  "version": 1,
  "doc": {
    "version": 1,
    "paper": "grid",
    "spacing": 28,
    "titleBox": true,
    "names": false,
    "dotSize": 3,
    "infinite": false,
    "sheetName": "Sheet 1",
    "paperColor": "#fdf6e3",
    "pdfs": {
      "<pdf_id>": "<base64 PDF bytes>"
    },
    "pages": [
      {
        "id": "p...",
        "height": 1754,
        "strokes": [],
        "items": [],
        "geo": {
          "points": {},
          "shapes": []
        }
      }
    ],
    "sheets": [
      {
        "id": "s...",
        "name": "Sheet 2",
        "doc": { "...same doc structure..." }
      }
    ]
  }
}
```

### Canvas & Coordinate System
- Default page width: **1240 px** (A4 portrait scale).
- Default page height: **1754 px** (pages may specify custom `height`, e.g., from an imported PDF aspect ratio).
- Origin `(0, 0)` is top-left; `x` increases right, `y` increases down.

### Item Types (`page["items"]`)
1. **Problem (`type: "problem"`)**:
   - Fields: `id`, `type`, `x`, `y`, `w`, `h`, `tex`, `frame` (`"boxed"`), `title`, `color` (`"#650f12"`), `size` (`26`), `figs` (`[{"src": "data:image/...;base64,...", "w": float, "h": float}]`).
   - Supports LaTeX `\begin{ex}...\end{ex}` blocks, Unicode text, and embedded figures.
2. **Graph (`type: "graph"`)**:
   - Fields: `id`, `type`, `x`, `y`, `w`, `h`, `xmin`, `xmax`, `ymin`, `ymax`, `fns` (`[{"expr": "...", "color": "#d32f2f"}]`), `grid`, `stepX`, `stepY`, `equal`, `legend`, `points`, `ineqs`.
3. **Image (`type: "image"`)**:
   - Fields: `id`, `type`, `x`, `y`, `w`, `h`, `src` (`data:image/png;base64,...` or `data:image/jpeg;base64,...`), optional `bg` (`true` for background/PDF page), `fill` (`bool`), `pdf` (`{"id": "<pdf_id>", "page": 1}`).

### Dynamic Geometry (`page["geo"]`)
- `points`: dict keyed by point ID:
  - Free point: `{"id": "...", "def": {"t": "free", "x": float, "y": float}, "label": "O", "show": true, "group": "..."}`
  - Vector/derived point: `{"id": "...", "def": {"t": "vec", "o": id, "a": id, "b": id, "k": float, "perp": bool}, "label": "T", "show": true, "group": "..."}`
- `shapes`: list of shape objects:
  - Segment: `{"id": "...", "kind": "segment", "pts": [id1, id2], "color": "#000000", "width": 2.2, "dashed": bool, "group": "..."}`
  - Circle: `{"id": "...", "kind": "circle", "pts": [center_id, radius_pt_id], "color": "#000000", "width": 2.2, "dashed": bool, "group": "..."}`
  - Cap / angle / construction: `{"id": "...", "kind": "cap", "pts": [o_id, r_id, t_id], "color": "#000000", "width": 2.2, "group": "..."}`

### Ink Strokes (`page["strokes"]`)
- `{"id": "...", "kind": "pen" | "highlighter", "color": "#000000", "width": 2.75, "pts": [x1, y1, p1, x2, y2, p2, ...], ...}` (optional `alpha`, `pen`, `smooth`).

---

## CLI Architecture

- **Entry Points**: `noterender`, `noterenderer`, `cli-anything-noterenderer`, `python -m cli_anything.noterenderer`
- **Global Flags**: `--json`, `-p/--project <file.nrn>`, `-s/--sheet <name-or-index>`, `--dry-run`, `-v/--version`
- **Command Groups**:
  - `config`: `show`, `set`, `unset`, `reset`
  - `notebook`: `new`, `open`, `save`, `info`, `validate`, `paper`
  - `sheet`: `list`, `add`, `rename`, `remove`
  - `page`: `list`, `add`, `remove`, `clear`, `resize`
  - `problem`: `list`, `add`, `update`, `import-tex`, `remove`
  - `graph`: `list`, `add`, `remove`
  - `image`: `list`, `add`, `remove`
  - `pdf`: `list`, `import`
  - `geo`: `list`, `preset-list`, `draw`, `inspect-schema`, `construct`, `add-point`, `add-vec-point`, `add-segment`, `add-circle`, `add-cap`, `add-polygon`, `add-right-angle`, `add-tick`, `add-midpoint`, `add-median`, `add-angle-arc`, `build-scene`, `clear`
    - `geo construct`: `divide-segment`, `parallel`, `perpendicular`, `altitude`, `bisector`, `intersection`, `centroid`, `orthocenter`, `circumcenter`, `incenter`, `circumcircle`, `incircle`, `reflect-point`, `reflect-line`, `translate`, `rotate`, `homothety`, `tangents`
  - `stroke`: `list`, `add`, `clear`
  - `export`: `preview`, `problems`, `assets`, `json`
  - `library`: `list`, `search`
  - `app`: `status`, `open`
  - `session`: `status`, `undo`, `redo`, `history`
  - `repl`: interactive REPL (default when no subcommand is given)

---

## Safety & Preservation Rules

1. **Preserve unknown fields**: Load and re-save `.nrn` dictionaries without stripping unrecognized keys on documents, pages, items, strokes, or geo objects.
2. **Atomic saves + file locking**: All `.nrn`, session metadata, and config writes go through temp-file + atomic `os.replace` and exclusive locking (`msvcrt`/`fcntl`).
3. **Never silently overwrite original user notebooks**: One-shot mutations only save to the explicitly passed `--project` path (unless `--dry-run` is active).
