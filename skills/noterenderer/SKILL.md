---
name: noterenderer
description: >-
  Creates, edits, inspects, previews, and opens NoteRenderer (.nrn) notebooks
  via `noterender` / `noterenderer` / `cli-anything-noterenderer`. Use whenever
  the user asks to create or modify NoteRenderer notebooks, import LaTeX
  `\begin{ex}` problems, plot function graphs or dynamic 2D/3D geometry into
  `.nrn`, import PDFs into NoteRenderer, export `.nrn` previews/problems/assets,
  browse or search their local NoteRenderer library, configure per-machine
  storage paths, or launch files in NoteRenderer.exe.
---

# NoteRenderer Skill (`noterenderer`)

Control, author, inspect, preview, and launch **NoteRenderer** (`.nrn`) notebooks using the `noterender` CLI (aliases: `noterenderer`, `cli-anything-noterenderer`).

## Portable Storage & First-Time Setup

Every machine has a different directory layout and sync folder. Never hardcode user-specific drive letters or paths—let the CLI resolve the user's configured storage locations automatically:

1. **Inspect active per-machine settings**:
   ```bash
   noterender --json config show
   ```
   Priority order: **environment variable > user config file > portable default**.
   - **Config file location**: `%APPDATA%\noterenderer\config.json` on Windows, `$XDG_CONFIG_HOME/noterenderer/config.json` (`~/.config/noterenderer/config.json`) on macOS/Linux (override with `NOTERENDERER_CONFIG`).
   - **Portable defaults**:
     - `library_dir`: `D:\NoteRenderer` on Windows when `D:\` exists (auto-created on first save), else `~/Documents/NoteRenderer` (override via `NOTERENDERER_DIR` or `noterender config set library-dir "<path>"`)
     - `save_mode`: `output_dir` (or `cwd`; override via `NOTERENDERER_SAVE_MODE` or `noterender config set save-mode cwd`)
     - `output_dir`: `<library_dir>/CLI` (e.g., `D:\NoteRenderer\CLI` or `~/Documents/NoteRenderer/CLI`) when `save_mode=output_dir`, or current working directory when `save_mode=cwd` (override via `NOTERENDERER_OUTPUT_DIR` / `NOTERENDERER_CLI_DIR` or `noterender config set output-dir "<path>"`)
     - `filename_template`: `notebook_{timestamp}.nrn` — supports `{timestamp}`, `{date}`, `{time}` (override via `NOTERENDERER_FILENAME_TEMPLATE` or `noterender config set filename-template "<template>"`)
     - `exe_path`: auto-detected from `%LOCALAPPDATA%\Programs\NoteRenderer\NoteRenderer.exe` or Windows Registry (override via `NOTERENDERER_EXE` or `noterender config set exe-path "<path>"`)

2. **First-time configuration for a custom folder** (e.g., `D:\NoteRenderer`, OneDrive, Dropbox):
   ```bash
   noterender --json config set library-dir "<user-noterenderer-folder>"
   noterender --json config set output-dir "<user-noterenderer-folder>/CLI"
   ```
   Or save bare filenames in the current working directory instead:
   ```bash
   noterender --json config set save-mode cwd
   ```

## Safety Principles

1. **Bare filenames vs. explicit paths**:
   - Calling `noterender notebook new` without `-o` creates a timestamped file using `filename_template` inside the configured `output_dir`.
   - Passing a bare filename (`-o "lesson.nrn"`) routes to `output_dir` (or CWD if `save_mode=cwd` and `output_dir` is not explicitly set).
   - Passing `./lesson.nrn` or an absolute path always writes to that exact location.
   - Lookup commands (`-p`, `notebook open/info/validate`, `geo inspect-schema`, `app open`) search the current working directory first, then the configured `output_dir`.
2. **Never silently overwrite original user notebooks** in `library_dir`: `library list`, `library search`, `notebook info`, and `geo inspect-schema` are read-only. Copy or save derived notebooks to `output_dir` unless the user explicitly asks to edit an existing file in place.
3. **Always pass `--json`** when invoking commands as an agent to parse structured IDs, paths, and errors reliably.
4. **Use `--dry-run`** to test mutations without writing to disk.
5. **Full Unicode & LaTeX support**: pass `--tex-file` for multi-line LaTeX or complex special characters instead of fragile shell escaping.

## Global Syntax

```bash
noterender [--json] [-p <file.nrn>] [-s <sheet>] [--dry-run] <command-group> <subcommand> ...
```

- `-p, --project <file.nrn>`: Target `.nrn` notebook. Any mutation auto-saves to this file unless `--dry-run` is set.
- `-s, --sheet <name-or-index>`: Target sheet (`0` = primary sheet, `1+` or sheet name/ID = secondary sheets).
- Calling `noterender` with no subcommand starts the interactive REPL.

## Core Command Groups

### 1. Configuration (`config`)

```bash
noterender --json config show
noterender --json config set library-dir "D:\NoteRenderer"
noterender --json config set output-dir "D:\NoteRenderer\CLI"
noterender --json config set save-mode cwd
noterender --json config set filename-template "lesson_{date}_{time}.nrn"
noterender --json config unset output-dir
noterender --json config reset
```

### 2. Notebooks, Sheets, and Pages (`notebook`, `sheet`, `page`)

```bash
# Create a new notebook (uses configured output_dir and filename_template when -o is omitted)
noterender --json notebook new -o "lesson.nrn" --paper grid --pages 2 --paper-color "#fdf6e3"
noterender --json notebook new

# Inspect and validate schema
noterender --json notebook info "lesson.nrn"
noterender --json notebook validate "lesson.nrn"

# Configure paper style (grid | lined | dotted | blank | cornell)
noterender --json -p "lesson.nrn" notebook paper --paper dotted --spacing 28

# Manage sheets and pages
noterender --json -p "lesson.nrn" sheet add "Solutions" --pages 2
noterender --json -p "lesson.nrn" -s "Solutions" page list
noterender --json -p "lesson.nrn" page add
```

### 3. LaTeX Problem Cards (`problem`)

```bash
# Add a single problem card (y and h auto-stack cleanly if omitted)
noterender --json -p "lesson.nrn" problem add --page 0 --title "Problem 1" --tex-file "problem1.tex"

# Batch-import \begin{ex}...\end{ex} blocks from a .tex file (2 problems per page)
noterender --json -p "lesson.nrn" problem import-tex "exam.tex" --per-page 2 --title-prefix "Problem"

# List, update, or remove by item_id
noterender --json -p "lesson.nrn" problem list
noterender --json -p "lesson.nrn" problem update <item_id> --page 0 --title "Problem 1 (Revised)"
noterender --json -p "lesson.nrn" problem remove <item_id> --page 0
```

### 4. Function Graphs (`graph`)

```bash
# Plot one or more functions with optional :#hex colors
noterender --json -p "lesson.nrn" graph add --page 0 \
  --fn "x^2-2x-3:#d32f2f" --fn "x-1:#1565c0" \
  --xmin -6 --xmax 8 --ymin -6 --ymax 8 --legend
```

### 5. Quick-Draw Toolbar Presets (`geo draw` & `geo preset-list`)

The CLI includes all **45 quick-draw toolbar presets** from NoteRenderer (run `geo preset-list` to inspect categories and `native_dynamic` / `native_composite` / `hybrid_curve` modes):

- **Lines (`lines`, 4)**: `segment`, `vector`, `line`, `ray`
- **Plane Geometry (`plane`, 19)**: `triangle`, `right-triangle`, `isosceles-triangle`, `equilateral-triangle`, `triangle-altitude`, `square`, `rectangle`, `parallelogram`, `rhombus`, `trapezoid`, `regular-polygon` (`--sides`), `circle`, `arc`, `semicircle`, `sector`, `ellipse`, `hyperbola`, `parabola`, `annulus`
- **Solid Geometry (`solid`, 22)**: `pyramid-parallelogram`, `pyramid-parallelogram-sa`, `pyramid-quad`, `pyramid-trapezoid`, `pyramid-tri`, `pyramid-tri-sa`, `box`, `cube`, `prism-tri`, `prism-oblique`, `parallelepiped`, `octahedron`, `frustum-pyramid`, `cone`, `cylinder`, `sphere`, `frustum-cone`, `frustum-cylinder`, `wedge-1`, `wedge-2`, `spherical-cap` (native `kind: "cap"`), `plane`

> **`.nrn` Architecture Note**: `NoteRenderer.exe` has no direct toolbar-click IPC. Polygons, polyhedra, circles, annuli, spherical caps (`cap`), and `vec` constructions use **100% native schema** (`free`, `vec`, `segment`, `circle`, `cap`); curves without a dedicated native primitive (ellipses, parabolas, hyperbolas, arcs, cones/cylinders/sphere equators) combine `geo` anchor/axis points with smooth `strokes`. Use `noterender --json geo inspect-schema <file.nrn>` on a hand-drawn sample notebook to inspect native `kind` / `def.t` schemas.

```bash
# List all 45 quick-draw presets
noterender --json geo preset-list
noterender --json geo preset-list --category solid

# Draw a pyramid with SA perpendicular to the base, or a regular hexagon
noterender --json -p "lesson.nrn" geo draw pyramid-parallelogram-sa --x 320 --y 540 --w 460 --h 380
noterender --json -p "lesson.nrn" geo draw regular-polygon --sides 6 --x 240 --y 600 --w 300 --h 300
```

### 6. Dynamic Constructions (`geo construct`) & Metric 2D/3D Scenes (`geo build-scene`)

Default page canvas is `1240` px wide by `1754` px tall with origin `(0, 0)` at top-left. All `geo` and `geo construct` commands accept **unique point labels** on the page or point IDs:

```bash
# Dynamic geometric constructions (divisions, centers, transformations, tangents)
noterender --json -p "lesson.nrn" geo construct divide-segment A B --n 3 --label-prefix M --ticks 1
noterender --json -p "lesson.nrn" geo construct altitude S A B --foot-label H
noterender --json -p "lesson.nrn" geo construct perpendicular H A B --color "#1565c0"
noterender --json -p "lesson.nrn" geo construct parallel S A B --color "#1565c0"
noterender --json -p "lesson.nrn" geo construct bisector A B C --label D
noterender --json -p "lesson.nrn" geo construct intersection A C B D --label O
noterender --json -p "lesson.nrn" geo construct circumcircle A B C --label O
noterender --json -p "lesson.nrn" geo construct incircle A B C --label I
noterender --json -p "lesson.nrn" geo construct centroid A B C --label G
noterender --json -p "lesson.nrn" geo construct orthocenter A B C --label H
noterender --json -p "lesson.nrn" geo construct reflect-point A O --label "A'"
noterender --json -p "lesson.nrn" geo construct reflect-line A B C --label "A'"
noterender --json -p "lesson.nrn" geo construct translate A B C --label "A'"
noterender --json -p "lesson.nrn" geo construct rotate A O --deg 60 --label "A'"
noterender --json -p "lesson.nrn" geo construct homothety A O --k 2 --label "A'"
noterender --json -p "lesson.nrn" geo construct tangents P O R --labels "T1,T2"
```

#### Mandatory Analytical Rules for Geometry Diagrams

1. **Compute exact 2D/3D analytical coordinates from the problem statement**—never eyeball pixel coordinates:
   - Normalize edge lengths and angles analytically (e.g., $AB = a \Rightarrow 1$, $AD = 2a \Rightarrow 2$, equilateral altitude $SH = \frac{\sqrt{3}}{2}$, angles $30^\circ, 45^\circ, 60^\circ, 120^\circ$ via exact $\sin/\cos/\tan$).
   - Use `noterender geo build-scene --spec-file <scene.json>` for uniform-scale 3D oblique projection (`mode: "3d"`, preserving true metric ratios) or 2D analytical coordinates (`mode: "2d"`).
2. **Add all right-angle markers (`right_angles`)**:
   - Every perpendicular relationship in the problem (altitude $SH \perp (ABCD)$, rectangular base corners, right triangles) should include `right_angles` projected cleanly in perspective.
3. **Mark midpoints, medians, and equal-length segments (`midpoints`, `medians`, `ticks`)**:
   - Midpoints and medians should use dynamic `vec` points (`midpoints`/`medians`) with distinct `ticks` counts (`1`, `2`, `3`) for each congruent segment group.
4. **Mark target and given angles (`angle_arcs`)**:
   - Draw angle arcs with `angle_arcs` for angles between lines/planes or given vertex angles.
5. **Distinguish visible vs. hidden edges & verify via PNG preview**:
   - Visible foreground edges: `dashed: false`; occluded back edges: `dashed: true`; altitudes/auxiliary lines: distinct color with `dashed: true`.
   - Always render `export preview` and inspect the PNG before opening in `NoteRenderer.exe`.

```bash
# Build an exact 2D/3D metric scene with markers from JSON
noterender --json -p "lesson.nrn" geo build-scene --page 0 --spec-file "scene.json"

# Individual notation helpers
noterender --json -p "lesson.nrn" geo add-midpoint <A_id> <B_id> --label "H" --ticks 1
noterender --json -p "lesson.nrn" geo add-median <S_id> <A_id> <B_id> --mid-label "H" --ticks 1 --dashed
noterender --json -p "lesson.nrn" geo add-right-angle <H_id> <S_id> <B_id> --size 16 --color "#d32f2f"
noterender --json -p "lesson.nrn" geo add-tick <S_id> <M_id> --count 2
noterender --json -p "lesson.nrn" geo add-angle-arc <C_id> <S_id> <H_id> --radius 42 --arcs 1 --color "#1565c0"
noterender --json -p "lesson.nrn" geo list --page 0
```

Sample `scene.json` for `geo build-scene`:

```json
{
  "mode": "3d",
  "projection": {"box": [200, 520, 840, 540], "depth_angle_deg": 48, "foreshorten": 0.65},
  "points": {
    "A": [0, 0, 0], "B": [1, 0, 0], "C": [1, 2, 0], "D": [0, 2, 0],
    "S": [0.5, 0, 0.8660254]
  },
  "midpoints": [
    {"name": "H", "of": ["A", "B"], "label": "H", "ticks": 1},
    {"name": "M", "of": ["S", "D"], "label": "M", "ticks": 2}
  ],
  "edges": [
    {"pts": ["S", "B"], "color": "#000000", "width": 2.4, "dashed": false},
    {"pts": ["S", "A"], "color": "#000000", "width": 2.2, "dashed": true},
    {"pts": ["S", "H"], "color": "#d32f2f", "width": 2.0, "dashed": true}
  ],
  "right_angles": [
    {"vertex": "H", "p1": "S", "p2": "B", "size": 16, "color": "#d32f2f"}
  ],
  "angle_arcs": [
    {"vertex": "C", "p1": "S", "p2": "H", "radius": 44, "arcs": 1, "color": "#1565c0"}
  ]
}
```

### 7. Images, Ink Strokes, and PDF Import (`image`, `stroke`, `pdf`)

```bash
# Import PDF pages as background images (embeds original PDF bytes)
noterender --json -p "lesson.nrn" pdf import "worksheet.pdf" --dpi 150 --pages "1-4"

# Add a standalone image
noterender --json -p "lesson.nrn" image add "diagram.png" --page 0 --x 120

# Add an ink stroke
noterender --json -p "lesson.nrn" stroke add --page 0 --pts "150,400;250,420;350,400" --color "#d32f2f"
```

### 8. Export Previews, Problems, and Assets (`export`)

```bash
# Render page 0 as a PNG preview to verify layout
noterender --json -p "lesson.nrn" export preview --page 0 -o "preview_p0.png" --scale 0.75

# Export all problem cards to .tex or .md
noterender --json -p "lesson.nrn" export problems -o "extracted.tex" --format tex

# Extract embedded PDFs and images
noterender --json -p "lesson.nrn" export assets -o "extracted_assets/"

# Export notebook JSON with base64 media payloads stripped
noterender --json -p "lesson.nrn" export json --strip-media -o "meta.json"
```

### 9. Local Library & Desktop App (`library`, `app`)

```bash
# Browse and search the configured NoteRenderer library (read-only)
noterender --json library list
noterender --json library search "integral"

# Check NoteRenderer.exe status and open a notebook in the desktop app
noterender --json app status
noterender --json app open "lesson.nrn"
```

## Recommended Authoring Workflow

1. Check storage paths once with `noterender --json config show` (and configure `library-dir` / `output-dir` / `save-mode` if the user wants a custom folder).
2. Create a `.nrn` notebook via `notebook new` (bare filenames route to the user's configured `output_dir`, or `cwd` when `save_mode=cwd`).
3. Populate content: `problem import-tex` for LaTeX exercises, `graph add` for function plots, `geo draw` / `geo construct` for toolbar shapes & dynamic constructions, or `geo build-scene` for exact metric 2D/3D figures.
4. Run `export preview` to render PNGs into a scratch/temp directory and visually verify there are no overlapping cards, clipped labels, or page overflows.
5. Run `notebook validate` and launch `app open <file.nrn>` if the user wants to view or present it immediately in `NoteRenderer.exe`.
