# NoteRenderer CLI Test Plan (`TESTING.md`)

## 1. Test Inventory

| Test File | Scope |
|-----------|-------|
| `cli_anything/noterenderer/tests/test_core.py` | Unit tests for `schema`, `notebook`, `items`, `geometry`, `geometry3d`, `presets`, `export`, `session`, and portable `noterenderer_backend` config/path resolution |
| `cli_anything/noterenderer/tests/test_full_e2e.py` | Real PDF import, PNG preview rendering, optional sample `.nrn` compatibility, backend EXE check, and subprocess CLI tests (`CLI_ANYTHING_FORCE_INSTALLED=1`) |

## 2. Unit Test Coverage (`test_core.py`)

- **`core/schema.py`**:
  - `new_id` uniqueness and prefix handling (`p`, `s`)
  - `make_envelope` / `validate_envelope` valid & invalid cases
- **`core/notebook.py`**:
  - `create_notebook`, `save_nrn` (valid GZIP `\x1f\x8b` + UTF-8), `load_nrn` round-trip
  - Preservation of unknown top-level/doc/page/item fields
  - `sheet` CRUD & `page` CRUD + `set_paper` options
- **`core/items.py`**:
  - `add_problem` auto-stacking Y coordinate, height estimation, figure embedding (`figs`)
  - `import_tex_problems` splitting `\begin{ex}...\end{ex}` blocks across pages
  - `update_problem`, `remove_item`, `add_graph`, `add_image`, `add_stroke`
- **`core/geometry.py`, `core/geometry3d.py`, & `core/presets.py`**:
  - `free` and `vec` points, `segment`, `circle`, `cap`, `polygon`
  - 3D analytical projection (`build_scene`), right-angle markers, angle arcs, midpoints, medians, ticks
  - All 45 quick-draw presets render and validate cleanly with English `name` & `description` metadata
  - All 18 `geo construct` operations and `inspect_geo_schema`
- **`utils/noterenderer_backend.py`**:
  - Portable default paths (`D:\NoteRenderer\CLI` when `D:\` exists on Windows, else `~/Documents/NoteRenderer/CLI`) with zero hardcoded user paths
  - Per-machine `config.json` persistence (`set`, `unset`, `reset`), `save_mode="cwd"`, custom `filename_template`, and `env > config > default` precedence
- **`core/session.py`**:
  - `Session` `snapshot()`, `undo()`, `redo()`, `--dry-run`, and `_locked_save_json`

## 3. E2E Test Coverage (`test_full_e2e.py`)

- **Real PDF Import Pipeline**: Create a multi-page PDF with PyMuPDF, import via `import_pdf`, verify `.nrn` GZIP integrity and byte-exact asset extraction.
- **Real Preview Rendering**: Build a page with problem card, graph, geometry polygon, and ink stroke; render PNG via `render_page_preview` and verify `%PNG` magic bytes, dimensions, and non-blank pixel variance.
- **Optional User Notebook Round-Trip**: When `NOTERENDERER_SAMPLE_NRN` points to an existing `.nrn` file, copy to `tmp_path`, validate, render preview, re-save, and verify totals match.
- **Backend Executable Check**: Verify `find_noterenderer_exe()` locates `NoteRenderer.exe` (skips cleanly on headless/CI machines unless `NOTERENDERER_REQUIRE_EXE=1`).
- **Installed CLI Subprocess Tests (`TestCLISubprocess`)**: Verify `noterender`, `noterenderer`, `cli-anything-noterenderer` (`--help`, `--version`, `config`, `notebook`, `problem`, `graph`, `geo`, `export`, `app status`).

## 4. Running Tests

```bash
pip install -e .
CLI_ANYTHING_FORCE_INSTALLED=1 python -m pytest cli_anything/noterenderer/tests/ -v
```
