"""Click CLI and REPL entrypoint for NoteRenderer (cli-anything-noterenderer / noterender)."""

from __future__ import annotations

import json
import shlex
import sys
from pathlib import Path
from typing import Any

import click

from cli_anything.noterenderer import __version__
from cli_anything.noterenderer.core import export as export_mod
from cli_anything.noterenderer.core import geometry as geo_mod
from cli_anything.noterenderer.core import geometry3d as geo3d_mod
from cli_anything.noterenderer.core import items as items_mod
from cli_anything.noterenderer.core import notebook as nb_mod
from cli_anything.noterenderer.core import presets as presets_mod
from cli_anything.noterenderer.core.schema import PAPER_TYPES, validate_envelope
from cli_anything.noterenderer.core.session import Session
from cli_anything.noterenderer.utils import noterenderer_backend as backend
from cli_anything.noterenderer.utils.repl_skin import ReplSkin


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


class State:
    """Shared CLI execution context."""

    def __init__(
        self,
        json_mode: bool = False,
        project: str | None = None,
        sheet: str | None = None,
        dry_run: bool = False,
        session: Session | None = None,
        in_repl: bool = False,
    ) -> None:
        self.json_mode = json_mode
        self.sheet = sheet
        self.in_repl = in_repl
        resolved_proj = str(backend.resolve_cli_nrn_path(project, for_create=False)) if project else None
        self.session = session or Session(project_path=resolved_proj, dry_run=dry_run)
        if resolved_proj and session is not None and not in_repl:
            self.session.open(resolved_proj)
        self.session.dry_run = dry_run

    def emit(self, payload: Any, message: str | None = None) -> None:
        if self.json_mode:
            click.echo(json.dumps(payload, ensure_ascii=False, indent=2))
            return
        if message:
            click.echo(message)
        elif isinstance(payload, dict):
            for k, v in payload.items():
                click.echo(f"{k}: {v}")
        elif isinstance(payload, list):
            for row in payload:
                click.echo(str(row))
        else:
            click.echo(str(payload))

    def target_doc(self) -> dict[str, Any]:
        data = self.session.ensure_open()
        return nb_mod.get_sheet_doc(data, self.sheet)

    def finish_mutation(self, payload: dict[str, Any], message: str | None = None) -> None:
        if not self.in_repl:
            save_info = self.session.auto_save()
            payload = {**payload, **save_info}
        self.emit(payload, message=message)


def _run_or_fail(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        raise click.ClickException(str(exc)) from exc


@click.group(invoke_without_command=True)
@click.option("--json", "json_mode", is_flag=True, help="Output structured JSON for agents.")
@click.option("-p", "--project", default=None, help="Path to target .nrn notebook.")
@click.option("-s", "--sheet", default=None, help="Target sheet name, ID, or index (0=primary).")
@click.option("--dry-run", is_flag=True, help="Preview mutations without saving to disk.")
@click.option("-v", "--version", is_flag=True, help="Show CLI version and exit.")
@click.pass_context
def cli(ctx: click.Context, json_mode: bool, project: str | None, sheet: str | None, dry_run: bool, version: bool) -> None:
    """NoteRenderer CLI — Create, inspect, edit, preview, and launch .nrn notebooks."""
    _configure_utf8_stdio()
    if version:
        if json_mode:
            click.echo(json.dumps({"name": "noterenderer-cli", "version": __version__}))
        else:
            click.echo(f"noterenderer-cli v{__version__}")
        ctx.exit(0)

    existing_state = ctx.obj if isinstance(ctx.obj, State) else None
    if existing_state is not None:
        existing_state.json_mode = json_mode or existing_state.json_mode
        if sheet is not None:
            existing_state.sheet = sheet
        existing_state.session.dry_run = dry_run or existing_state.session.dry_run
        state = existing_state
    else:
        state = State(json_mode=json_mode, project=project, sheet=sheet, dry_run=dry_run)
        ctx.obj = state

    if ctx.invoked_subcommand is None:
        ctx.invoke(repl, project_path=project)


# ── notebook ──────────────────────────────────────────────────────────


@cli.group()
def notebook() -> None:
    """Create, open, inspect, validate, and configure .nrn notebooks."""


@notebook.command("new")
@click.option(
    "-o",
    "--output",
    default=None,
    help="Output .nrn file path (bare names use configured output_dir or cwd; see 'noterender config show').",
)
@click.option("--paper", type=click.Choice(PAPER_TYPES), default="grid", show_default=True)
@click.option("--spacing", type=int, default=28, show_default=True)
@click.option("--pages", type=int, default=1, show_default=True, help="Initial page count.")
@click.option("--sheet-name", default="Sheet 1", show_default=True)
@click.option("--paper-color", default=None, help="Optional hex background color (e.g. #fdf6e3).")
@click.option("--title-box/--no-title-box", default=True, show_default=True)
@click.option("--infinite/--no-infinite", default=False, show_default=True)
@click.pass_obj
def notebook_new(
    state: State,
    output: str | None,
    paper: str,
    spacing: int,
    pages: int,
    sheet_name: str,
    paper_color: str | None,
    title_box: bool,
    infinite: bool,
) -> None:
    """Create a new .nrn notebook."""
    resolved_out = str(backend.resolve_cli_nrn_path(output, for_create=True))
    _run_or_fail(
        state.session.new,
        path=resolved_out,
        paper=paper,
        spacing=spacing,
        page_count=pages,
        sheet_name=sheet_name,
        paper_color=paper_color,
        title_box=title_box,
        infinite=infinite,
    )
    save_info = state.session.save(resolved_out)
    info = nb_mod.get_notebook_info(state.session.ensure_open())
    payload = {"created": True, **save_info, "totals": info["totals"], "paper": paper}
    state.emit(payload, None if state.json_mode else f"Created notebook: {save_info['path']} ({pages} page(s))")


@notebook.command("open")
@click.argument("path")
@click.pass_obj
def notebook_open(state: State, path: str) -> None:
    """Open an existing .nrn notebook into the active session."""
    resolved = str(backend.resolve_cli_nrn_path(path, for_create=False))
    data = _run_or_fail(state.session.open, resolved)
    info = nb_mod.get_notebook_info(data)
    state.emit({"opened": True, "path": str(Path(resolved).resolve()), **info})


@notebook.command("save")
@click.option("-o", "--output", default=None, help="Optional destination .nrn path.")
@click.pass_obj
def notebook_save(state: State, output: str | None) -> None:
    """Save the active notebook to disk."""
    resolved = str(backend.resolve_cli_nrn_path(output, for_create=True)) if output else None
    res = _run_or_fail(state.session.save, resolved)
    state.emit(res)


@notebook.command("info")
@click.argument("path", required=False)
@click.pass_obj
def notebook_info(state: State, path: str | None) -> None:
    """Inspect structure, sheets, pages, and item counts of a .nrn notebook."""
    resolved = str(backend.resolve_cli_nrn_path(path, for_create=False)) if path else None
    data = _run_or_fail(nb_mod.load_nrn, resolved) if resolved else _run_or_fail(state.session.ensure_open)
    info = nb_mod.get_notebook_info(data)
    if resolved:
        info["path"] = str(Path(resolved).resolve())
    state.emit(info)


@notebook.command("validate")
@click.argument("path", required=False)
@click.pass_obj
def notebook_validate(state: State, path: str | None) -> None:
    """Validate .nrn envelope, docs, pages, items, and geometry schema."""
    resolved = str(backend.resolve_cli_nrn_path(path, for_create=False)) if path else None
    data = _run_or_fail(nb_mod.load_nrn, resolved) if resolved else _run_or_fail(state.session.ensure_open)
    res = validate_envelope(data)
    state.emit(res)
    if not res["valid"]:
        sys.exit(1)


@notebook.command("paper")
@click.option("--paper", type=click.Choice(PAPER_TYPES), default=None)
@click.option("--spacing", type=int, default=None)
@click.option("--paper-color", default=None, help="Hex color or '' to reset.")
@click.option("--dot-size", type=int, default=None)
@click.option("--title-box/--no-title-box", default=None)
@click.option("--names/--no-names", default=None)
@click.option("--infinite/--no-infinite", default=None)
@click.pass_obj
def notebook_paper(
    state: State,
    paper: str | None,
    spacing: int | None,
    paper_color: str | None,
    dot_size: int | None,
    title_box: bool | None,
    names: bool | None,
    infinite: bool | None,
) -> None:
    """Configure paper style, grid spacing, and background color for the target sheet."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("notebook paper")
    res = _run_or_fail(
        nb_mod.set_paper,
        doc,
        paper=paper,
        spacing=spacing,
        paper_color=paper_color,
        dot_size=dot_size,
        title_box=title_box,
        names=names,
        infinite=infinite,
    )
    state.finish_mutation(res)


# ── sheet ─────────────────────────────────────────────────────────────


@cli.group()
def sheet() -> None:
    """Manage sheets inside a NoteRenderer notebook."""


@sheet.command("list")
@click.pass_obj
def sheet_list(state: State) -> None:
    """List all sheets in the notebook."""
    data = _run_or_fail(state.session.ensure_open)
    sheets = nb_mod.list_sheets(data)
    state.emit({"sheets": sheets})


@sheet.command("add")
@click.argument("name")
@click.option("--paper", type=click.Choice(PAPER_TYPES), default=None)
@click.option("--spacing", type=int, default=None)
@click.option("--pages", type=int, default=1, show_default=True)
@click.option("--paper-color", default=None)
@click.pass_obj
def sheet_add(state: State, name: str, paper: str | None, spacing: int | None, pages: int, paper_color: str | None) -> None:
    """Add a new sheet tab to the notebook."""
    data = _run_or_fail(state.session.ensure_open)
    state.session.snapshot(f"sheet add {name}")
    res = _run_or_fail(nb_mod.add_sheet, data, name, paper=paper, spacing=spacing, page_count=pages, paper_color=paper_color)
    state.finish_mutation(res)


@sheet.command("rename")
@click.argument("target")
@click.argument("new_name")
@click.pass_obj
def sheet_rename(state: State, target: str, new_name: str) -> None:
    """Rename an existing sheet (by index, name, or ID)."""
    data = _run_or_fail(state.session.ensure_open)
    state.session.snapshot(f"sheet rename {target} -> {new_name}")
    res = _run_or_fail(nb_mod.rename_sheet, data, target, new_name)
    state.finish_mutation(res)


@sheet.command("remove")
@click.argument("target")
@click.pass_obj
def sheet_remove(state: State, target: str) -> None:
    """Remove a secondary sheet (index >= 1, name, or ID)."""
    data = _run_or_fail(state.session.ensure_open)
    state.session.snapshot(f"sheet remove {target}")
    res = _run_or_fail(nb_mod.remove_sheet, data, target)
    state.finish_mutation(res)


# ── page ──────────────────────────────────────────────────────────────


@cli.group()
def page() -> None:
    """Manage pages in the active sheet."""


@page.command("list")
@click.pass_obj
def page_list(state: State) -> None:
    """List pages and element counts."""
    doc = _run_or_fail(state.target_doc)
    state.emit({"pages": nb_mod.list_pages(doc)})


@page.command("add")
@click.option("--index", type=int, default=None, help="0-based insert index (default append).")
@click.option("--height", type=float, default=None, help="Optional custom page height.")
@click.pass_obj
def page_add(state: State, index: int | None, height: float | None) -> None:
    """Add a blank page to the sheet."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("page add")
    res = _run_or_fail(nb_mod.add_page, doc, index=index, height=height)
    state.finish_mutation(res)


@page.command("remove")
@click.argument("page_index", type=int)
@click.pass_obj
def page_remove(state: State, page_index: int) -> None:
    """Remove a page by 0-based index."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"page remove {page_index}")
    res = _run_or_fail(nb_mod.remove_page, doc, page_index)
    state.finish_mutation(res)


@page.command("clear")
@click.argument("page_index", type=int)
@click.pass_obj
def page_clear(state: State, page_index: int) -> None:
    """Clear all strokes, items, and geometry on a page."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"page clear {page_index}")
    res = _run_or_fail(nb_mod.clear_page, doc, page_index)
    state.finish_mutation(res)


@page.command("resize")
@click.argument("page_index", type=int)
@click.option("--height", type=float, required=True, help="Page height in px (0 to reset).")
@click.pass_obj
def page_resize(state: State, page_index: int, height: float) -> None:
    """Set explicit height for a page."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"page resize {page_index}")
    res = _run_or_fail(nb_mod.resize_page, doc, page_index, height)
    state.finish_mutation(res)


# ── problem ───────────────────────────────────────────────────────────


@cli.group()
def problem() -> None:
    """Create, import, update, and remove LaTeX problem cards."""


@problem.command("list")
@click.option("--page", "page_index", type=int, default=None)
@click.pass_obj
def problem_list(state: State, page_index: int | None) -> None:
    """List problem items in the sheet."""
    doc = _run_or_fail(state.target_doc)
    res = _run_or_fail(items_mod.list_items, doc, page_index=page_index, item_type="problem")
    state.emit({"problems": res})


@problem.command("add")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("--tex", default=None, help="LaTeX string for the problem.")
@click.option("--tex-file", default=None, help="Read LaTeX content from a UTF-8 file.")
@click.option("--title", default="", help="Card title (e.g. 'Problem 1').")
@click.option("--x", type=float, default=120.0, show_default=True)
@click.option("--y", type=float, default=None, help="Y position (auto-stacked if omitted).")
@click.option("--w", type=float, default=1000.0, show_default=True)
@click.option("--h", type=float, default=None, help="Height (auto-estimated if omitted).")
@click.option("--frame", default="boxed", show_default=True)
@click.option("--color", default="#650f12", show_default=True)
@click.option("--size", type=int, default=26, show_default=True)
@click.option("--fig", "figs", multiple=True, help="Optional figure image path (repeatable).")
@click.pass_obj
def problem_add(
    state: State,
    page_index: int,
    tex: str | None,
    tex_file: str | None,
    title: str,
    x: float,
    y: float | None,
    w: float,
    h: float | None,
    frame: str,
    color: str,
    size: int,
    figs: tuple[str, ...],
) -> None:
    """Add a LaTeX problem card to a page."""
    if tex_file:
        tex_content = Path(tex_file).read_text(encoding="utf-8")
    elif tex is not None:
        tex_content = tex
    else:
        raise click.ClickException("Provide --tex or --tex-file")

    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"problem add {title or 'untitled'}")
    res = _run_or_fail(
        items_mod.add_problem,
        doc,
        page_index=page_index,
        tex=tex_content,
        title=title,
        x=x,
        y=y,
        w=w,
        h=h,
        frame=frame,
        color=color,
        size=size,
        figs=list(figs),
    )
    state.finish_mutation(res)


@problem.command("import-tex")
@click.argument("tex_file")
@click.option("--start-page", type=int, default=0, show_default=True)
@click.option("--per-page", type=int, default=2, show_default=True)
@click.option("--title-prefix", default="Problem", show_default=True)
@click.option("--start-number", type=int, default=1, show_default=True)
@click.option("--frame", default="boxed", show_default=True)
@click.option("--color", default="#650f12", show_default=True)
@click.option("--size", type=int, default=26, show_default=True)
@click.pass_obj
def problem_import_tex(
    state: State,
    tex_file: str,
    start_page: int,
    per_page: int,
    title_prefix: str,
    start_number: int,
    frame: str,
    color: str,
    size: int,
) -> None:
    """Batch-import \\begin{ex}...\\end{ex} blocks from a .tex file across pages."""
    p = Path(tex_file)
    if not p.is_file():
        raise click.ClickException(f"TeX file not found: {p}")
    tex_text = p.read_text(encoding="utf-8")
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"problem import-tex {p.name}")
    res = _run_or_fail(
        items_mod.import_tex_problems,
        doc,
        tex_text=tex_text,
        start_page=start_page,
        per_page=per_page,
        title_prefix=title_prefix,
        frame=frame,
        color=color,
        size=size,
        start_number=start_number,
    )
    state.finish_mutation(res)


@problem.command("update")
@click.argument("item_id")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("--tex", default=None)
@click.option("--title", default=None)
@click.option("--frame", default=None)
@click.option("--color", default=None)
@click.option("--size", type=int, default=None)
@click.option("--x", type=float, default=None)
@click.option("--y", type=float, default=None)
@click.option("--w", type=float, default=None)
@click.option("--h", type=float, default=None)
@click.pass_obj
def problem_update(state: State, item_id: str, page_index: int, **kwargs: Any) -> None:
    """Update fields of an existing problem card."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"problem update {item_id}")
    res = _run_or_fail(items_mod.update_problem, doc, page_index=page_index, item_id=item_id, **kwargs)
    state.finish_mutation(res)


@problem.command("remove")
@click.argument("item_id")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.pass_obj
def problem_remove(state: State, item_id: str, page_index: int) -> None:
    """Remove a problem card by ID."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"problem remove {item_id}")
    res = _run_or_fail(items_mod.remove_item, doc, page_index=page_index, item_id=item_id)
    state.finish_mutation(res)


# ── graph ─────────────────────────────────────────────────────────────


@cli.group()
def graph() -> None:
    """Plot and manage interactive function graphs."""


@graph.command("list")
@click.option("--page", "page_index", type=int, default=None)
@click.pass_obj
def graph_list(state: State, page_index: int | None) -> None:
    """List graph widgets in the sheet."""
    doc = _run_or_fail(state.target_doc)
    res = _run_or_fail(items_mod.list_items, doc, page_index=page_index, item_type="graph")
    state.emit({"graphs": res})


@graph.command("add")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("--fn", "fns", multiple=True, required=True, help="Expression (e.g. 'x^2-2x-3' or 'sin(x):#1565c0').")
@click.option("--x", type=float, default=None)
@click.option("--y", type=float, default=None)
@click.option("--w", type=float, default=420.0, show_default=True)
@click.option("--h", type=float, default=320.0, show_default=True)
@click.option("--xmin", type=float, default=-10.0, show_default=True)
@click.option("--xmax", type=float, default=10.0, show_default=True)
@click.option("--ymin", type=float, default=-10.0, show_default=True)
@click.option("--ymax", type=float, default=10.0, show_default=True)
@click.option("--grid/--no-grid", default=True, show_default=True)
@click.option("--step-x", type=float, default=2.0, show_default=True)
@click.option("--step-y", type=float, default=2.0, show_default=True)
@click.option("--equal/--no-equal", default=True, show_default=True)
@click.option("--legend/--no-legend", default=False, show_default=True)
@click.pass_obj
def graph_add(
    state: State,
    page_index: int,
    fns: tuple[str, ...],
    x: float | None,
    y: float | None,
    w: float,
    h: float,
    xmin: float,
    xmax: float,
    ymin: float,
    ymax: float,
    grid: bool,
    step_x: float,
    step_y: float,
    equal: bool,
    legend: bool,
) -> None:
    """Add a function graph item to a page."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("graph add")
    res = _run_or_fail(
        items_mod.add_graph,
        doc,
        page_index=page_index,
        fns=list(fns),
        x=x,
        y=y,
        w=w,
        h=h,
        xmin=xmin,
        xmax=xmax,
        ymin=ymin,
        ymax=ymax,
        grid=grid,
        step_x=step_x,
        step_y=step_y,
        equal=equal,
        legend=legend,
    )
    state.finish_mutation(res)


@graph.command("remove")
@click.argument("item_id")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.pass_obj
def graph_remove(state: State, item_id: str, page_index: int) -> None:
    """Remove a graph item by ID."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"graph remove {item_id}")
    res = _run_or_fail(items_mod.remove_item, doc, page_index=page_index, item_id=item_id)
    state.finish_mutation(res)


# ── image ─────────────────────────────────────────────────────────────


@cli.group()
def image() -> None:
    """Embed and manage image items on notebook pages."""


@image.command("list")
@click.option("--page", "page_index", type=int, default=None)
@click.pass_obj
def image_list(state: State, page_index: int | None) -> None:
    """List image items in the sheet."""
    doc = _run_or_fail(state.target_doc)
    res = _run_or_fail(items_mod.list_items, doc, page_index=page_index, item_type="image")
    state.emit({"images": res})


@image.command("add")
@click.argument("image_path")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("--x", type=float, default=120.0, show_default=True)
@click.option("--y", type=float, default=None)
@click.option("--w", type=float, default=None)
@click.option("--h", type=float, default=None)
@click.option("--bg/--no-bg", default=False, show_default=True)
@click.option("--fill/--no-fill", default=False, show_default=True)
@click.pass_obj
def image_add(
    state: State,
    image_path: str,
    page_index: int,
    x: float,
    y: float | None,
    w: float | None,
    h: float | None,
    bg: bool,
    fill: bool,
) -> None:
    """Embed a PNG/JPG/BMP/WebP image onto a page."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"image add {Path(image_path).name}")
    res = _run_or_fail(
        items_mod.add_image,
        doc,
        page_index=page_index,
        image_path=image_path,
        x=x,
        y=y,
        w=w,
        h=h,
        bg=bg,
        fill=fill,
    )
    state.finish_mutation(res)


@image.command("remove")
@click.argument("item_id")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.pass_obj
def image_remove(state: State, item_id: str, page_index: int) -> None:
    """Remove an image item by ID."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"image remove {item_id}")
    res = _run_or_fail(items_mod.remove_item, doc, page_index=page_index, item_id=item_id)
    state.finish_mutation(res)


# ── pdf ───────────────────────────────────────────────────────────────


@cli.group()
def pdf() -> None:
    """Import and inspect embedded PDF documents."""


@pdf.command("list")
@click.pass_obj
def pdf_list(state: State) -> None:
    """List embedded PDFs in the sheet."""
    doc = _run_or_fail(state.target_doc)
    state.emit({"pdfs": items_mod.list_pdfs(doc)})


@pdf.command("import")
@click.argument("pdf_path")
@click.option("--dpi", type=int, default=150, show_default=True)
@click.option("--pages", "page_range", default=None, help="1-based range like '1-3,5' or 'all'.")
@click.option("--append/--replace-empty", default=True, show_default=True)
@click.pass_obj
def pdf_import(state: State, pdf_path: str, dpi: int, page_range: str | None, append: bool) -> None:
    """Import PDF pages as NoteRenderer background pages + embedded PDF payload."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"pdf import {Path(pdf_path).name}")
    res = _run_or_fail(
        items_mod.import_pdf,
        doc,
        pdf_path=pdf_path,
        dpi=dpi,
        page_range=page_range,
        append=append,
    )
    state.finish_mutation(res)


# ── geo ───────────────────────────────────────────────────────────────


def _parse_coords(spec: str) -> list[tuple[float, float]]:
    text = spec.strip()
    if text.startswith("["):
        arr = json.loads(text)
        return [(float(p[0]), float(p[1])) for p in arr]
    coords: list[tuple[float, float]] = []
    for part in text.split(";"):
        p = part.strip()
        if not p:
            continue
        x_s, y_s = p.split(",", 1)
        coords.append((float(x_s), float(y_s)))
    return coords


@cli.group()
def geo() -> None:
    """Construct dynamic geometry points, vectors, segments, circles, and polygons."""


@geo.command("list")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.pass_obj
def geo_list(state: State, page_index: int) -> None:
    """List geometry points and shapes on a page."""
    doc = _run_or_fail(state.target_doc)
    state.emit(_run_or_fail(geo_mod.list_geo, doc, page_index))


@geo.command("add-point")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("--x", type=float, required=True)
@click.option("--y", type=float, required=True)
@click.option("--label", default="")
@click.option("--show/--hide", default=True, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def geo_add_point(state: State, page_index: int, x: float, y: float, label: str, show: bool, group: str | None) -> None:
    """Add a free geometry point."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo add-point {label}")
    res = _run_or_fail(geo_mod.add_free_point, doc, page_index, x, y, label=label, show=show, group=group)
    state.finish_mutation(res)


@geo.command("add-vec-point")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("--origin", "origin_id", required=True)
@click.option("--a", "a_id", required=True)
@click.option("--b", "b_id", required=True)
@click.option("--k", type=float, default=1.0, show_default=True)
@click.option("--perp/--no-perp", default=False, show_default=True)
@click.option("--label", default="")
@click.option("--show/--hide", default=True, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def geo_add_vec_point(
    state: State,
    page_index: int,
    origin_id: str,
    a_id: str,
    b_id: str,
    k: float,
    perp: bool,
    label: str,
    show: bool,
    group: str | None,
) -> None:
    """Add a vector-defined geometry point relative to existing point IDs."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo add-vec-point {label}")
    res = _run_or_fail(
        geo_mod.add_vec_point,
        doc,
        page_index,
        origin_id=origin_id,
        a_id=a_id,
        b_id=b_id,
        k=k,
        perp=perp,
        label=label,
        show=show,
        group=group,
    )
    state.finish_mutation(res)


@geo.command("add-segment")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("p1_id")
@click.argument("p2_id")
@click.option("--color", default="#000000", show_default=True)
@click.option("--width", type=float, default=2.2, show_default=True)
@click.option("--dashed/--solid", default=False, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def geo_add_segment(
    state: State, page_index: int, p1_id: str, p2_id: str, color: str, width: float, dashed: bool, group: str | None
) -> None:
    """Connect two point IDs with a segment."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("geo add-segment")
    res = _run_or_fail(
        geo_mod.add_segment, doc, page_index, p1_id, p2_id, color=color, width=width, dashed=dashed, group=group
    )
    state.finish_mutation(res)


@geo.command("add-circle")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("center_id")
@click.argument("radius_pt_id")
@click.option("--color", default="#000000", show_default=True)
@click.option("--width", type=float, default=2.2, show_default=True)
@click.option("--dashed/--solid", default=False, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def geo_add_circle(
    state: State, page_index: int, center_id: str, radius_pt_id: str, color: str, width: float, dashed: bool, group: str | None
) -> None:
    """Create a circle from center point ID and radius point ID."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("geo add-circle")
    res = _run_or_fail(
        geo_mod.add_circle, doc, page_index, center_id, radius_pt_id, color=color, width=width, dashed=dashed, group=group
    )
    state.finish_mutation(res)


@geo.command("add-cap")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("o_id")
@click.argument("r_id")
@click.argument("t_id")
@click.option("--color", default="#000000", show_default=True)
@click.option("--width", type=float, default=2.2, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def geo_add_cap(
    state: State, page_index: int, o_id: str, r_id: str, t_id: str, color: str, width: float, group: str | None
) -> None:
    """Create a 3-point cap/arc construction shape."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("geo add-cap")
    res = _run_or_fail(geo_mod.add_cap, doc, page_index, o_id, r_id, t_id, color=color, width=width, group=group)
    state.finish_mutation(res)


@geo.command("add-polygon")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("--points", "points_spec", required=True, help="Coords 'x1,y1;x2,y2;...' or JSON [[x,y],...].")
@click.option("--labels", default="", help="Comma-separated labels (e.g. 'A,B,C').")
@click.option("--color", default="#000000", show_default=True)
@click.option("--width", type=float, default=2.2, show_default=True)
@click.option("--dashed/--solid", default=False, show_default=True)
@click.option("--close/--open", default=True, show_default=True)
@click.pass_obj
def geo_add_polygon(
    state: State,
    page_index: int,
    points_spec: str,
    labels: str,
    color: str,
    width: float,
    dashed: bool,
    close: bool,
) -> None:
    """Create a grouped polygon/polyline from coordinates and labels."""
    coords = _run_or_fail(_parse_coords, points_spec)
    lbl_list = [s.strip() for s in labels.split(",")] if labels else None
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("geo add-polygon")
    res = _run_or_fail(
        geo_mod.add_polygon,
        doc,
        page_index,
        coords=coords,
        labels=lbl_list,
        color=color,
        width=width,
        dashed=dashed,
        close=close,
    )
    state.finish_mutation(res)


@geo.command("add-right-angle")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("vertex_id")
@click.argument("p1_id")
@click.argument("p2_id")
@click.option("--size", type=float, default=18.0, show_default=True)
@click.option("--color", default="#000000", show_default=True)
@click.option("--width", type=float, default=1.6, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def geo_add_right_angle(
    state: State,
    page_index: int,
    vertex_id: str,
    p1_id: str,
    p2_id: str,
    size: float,
    color: str,
    width: float,
    group: str | None,
) -> None:
    """Add a right-angle square symbol at vertex along rays (vertex->p1, vertex->p2)."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("geo add-right-angle")
    res = _run_or_fail(
        geo_mod.add_right_angle,
        doc,
        page_index,
        vertex_id,
        p1_id,
        p2_id,
        size=size,
        color=color,
        width=width,
        group=group,
    )
    state.finish_mutation(res)


@geo.command("add-tick")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("p1_id")
@click.argument("p2_id")
@click.option("--count", type=int, default=1, show_default=True)
@click.option("--size", type=float, default=12.0, show_default=True)
@click.option("--gap", type=float, default=6.0, show_default=True)
@click.option("--color", default="#000000", show_default=True)
@click.option("--width", type=float, default=1.8, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def geo_add_tick(
    state: State,
    page_index: int,
    p1_id: str,
    p2_id: str,
    count: int,
    size: float,
    gap: float,
    color: str,
    width: float,
    group: str | None,
) -> None:
    """Add equal-segment tick mark(s) on segment (p1, p2)."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("geo add-tick")
    res = _run_or_fail(
        geo_mod.add_tick,
        doc,
        page_index,
        p1_id,
        p2_id,
        count=count,
        size=size,
        gap=gap,
        color=color,
        width=width,
        group=group,
    )
    state.finish_mutation(res)


@geo.command("add-midpoint")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("p1_id")
@click.argument("p2_id")
@click.option("--label", default="M", show_default=True)
@click.option("--ticks", type=int, default=0, show_default=True)
@click.option("--tick-color", default="#000000", show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def geo_add_midpoint(
    state: State,
    page_index: int,
    p1_id: str,
    p2_id: str,
    label: str,
    ticks: int,
    tick_color: str,
    group: str | None,
) -> None:
    """Create a dynamic midpoint of (p1, p2) with optional equal-segment ticks."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo add-midpoint {label}")
    res = _run_or_fail(
        geo_mod.add_midpoint,
        doc,
        page_index,
        p1_id,
        p2_id,
        label=label,
        ticks=ticks,
        tick_color=tick_color,
        group=group,
    )
    state.finish_mutation(res)


@geo.command("add-median")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("vertex_id")
@click.argument("p1_id")
@click.argument("p2_id")
@click.option("--mid-label", default="M", show_default=True)
@click.option("--color", default="#000000", show_default=True)
@click.option("--width", type=float, default=2.0, show_default=True)
@click.option("--dashed/--solid", default=False, show_default=True)
@click.option("--ticks", type=int, default=1, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def geo_add_median(
    state: State,
    page_index: int,
    vertex_id: str,
    p1_id: str,
    p2_id: str,
    mid_label: str,
    color: str,
    width: float,
    dashed: bool,
    ticks: int,
    group: str | None,
) -> None:
    """Construct a median from vertex to the midpoint of (p1, p2) with equal-segment ticks."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo add-median {mid_label}")
    res = _run_or_fail(
        geo_mod.add_median,
        doc,
        page_index,
        vertex_id,
        p1_id,
        p2_id,
        mid_label=mid_label,
        color=color,
        width=width,
        dashed=dashed,
        ticks=ticks,
        group=group,
    )
    state.finish_mutation(res)


@geo.command("add-angle-arc")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("vertex_id")
@click.argument("p1_id")
@click.argument("p2_id")
@click.option("--radius", type=float, default=34.0, show_default=True)
@click.option("--arcs", type=int, default=1, show_default=True)
@click.option("--color", default="#1565c0", show_default=True)
@click.option("--width", type=float, default=1.8, show_default=True)
@click.pass_obj
def geo_add_angle_arc(
    state: State,
    page_index: int,
    vertex_id: str,
    p1_id: str,
    p2_id: str,
    radius: float,
    arcs: int,
    color: str,
    width: float,
) -> None:
    """Draw smooth arc(s) marking angle p1-vertex-p2."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("geo add-angle-arc")
    res = _run_or_fail(
        geo_mod.add_angle_arc,
        doc,
        page_index,
        vertex_id,
        p1_id,
        p2_id,
        radius=radius,
        arcs=arcs,
        color=color,
        width=width,
    )
    state.finish_mutation(res)


@geo.command("build-scene")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("--spec-file", required=True, help="JSON scene specification file.")
@click.pass_obj
def geo_build_scene(state: State, page_index: int, spec_file: str) -> None:
    """Build a metric-accurate 2D/3D projected geometry scene from a JSON spec file."""
    p = Path(spec_file)
    if not p.is_file():
        raise click.ClickException(f"Scene spec file not found: {p}")
    spec = json.loads(p.read_text(encoding="utf-8"))
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo build-scene {p.name}")
    res = _run_or_fail(geo3d_mod.build_scene, doc, page_index, spec)
    state.finish_mutation(res)


@geo.command("clear")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.pass_obj
def geo_clear(state: State, page_index: int) -> None:
    """Clear all geometry points and shapes on a page."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo clear {page_index}")
    res = _run_or_fail(geo_mod.clear_geo, doc, page_index)
    state.finish_mutation(res)


@geo.command("preset-list")
@click.option("--category", type=click.Choice(["lines", "plane", "solid"]), default=None)
@click.pass_obj
def geo_preset_list(state: State, category: str | None) -> None:
    """List all 45 NoteRenderer quick-draw toolbar presets."""
    rows = _run_or_fail(presets_mod.list_presets, category=category)
    if state.json_mode:
        state.emit({"count": len(rows), "presets": rows})
    else:
        for r in rows:
            click.echo(f"{r['preset']:26s} [{r['category']:5s} | {r['mode']:16s}] {r['name']}")


@geo.command("draw")
@click.argument("preset")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("--x", type=float, default=320.0, show_default=True)
@click.option("--y", type=float, default=540.0, show_default=True)
@click.option("--w", type=float, default=420.0, show_default=True)
@click.option("--h", type=float, default=340.0, show_default=True)
@click.option("--sides", type=int, default=5, show_default=True, help="Side count for regular-polygon.")
@click.option("--ratio", type=float, default=None, help="Optional aspect/height ratio.")
@click.option("--labels", default="", help="Optional comma-separated custom vertex labels.")
@click.option("--color", default="#000000", show_default=True)
@click.option("--width", type=float, default=2.2, show_default=True)
@click.option("--dashed/--solid", default=False, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def geo_draw(
    state: State,
    preset: str,
    page_index: int,
    x: float,
    y: float,
    w: float,
    h: float,
    sides: int,
    ratio: float | None,
    labels: str,
    color: str,
    width: float,
    dashed: bool,
    group: str | None,
) -> None:
    """Draw a quick-draw toolbar preset (line, 2D plane shape, or 3D solid)."""
    lbl_list = [s.strip() for s in labels.split(",")] if labels else None
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo draw {preset}")
    res = _run_or_fail(
        presets_mod.draw_preset,
        doc,
        page_index,
        preset,
        x=x,
        y=y,
        w=w,
        h=h,
        sides=sides,
        ratio=ratio,
        labels=lbl_list,
        color=color,
        width=width,
        dashed=dashed,
        group=group,
    )
    state.finish_mutation(res)


@geo.command("inspect-schema")
@click.argument("path", required=False)
@click.pass_obj
def geo_inspect_schema(state: State, path: str | None) -> None:
    """Inspect native geo point types and shape kinds in a .nrn file."""
    resolved = str(backend.resolve_cli_nrn_path(path, for_create=False)) if path else None
    data = _run_or_fail(nb_mod.load_nrn, resolved) if resolved else _run_or_fail(state.session.ensure_open)
    res = _run_or_fail(geo_mod.inspect_geo_schema, data)
    if resolved:
        res["path"] = str(Path(resolved).resolve())
    state.emit(res)


@geo.group("construct")
def geo_construct() -> None:
    """Dynamic geometric constructions (accepts point IDs or unique labels)."""


@geo_construct.command("divide-segment")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("p1")
@click.argument("p2")
@click.option("--n", type=int, default=3, show_default=True)
@click.option("--label-prefix", default="M", show_default=True)
@click.option("--ticks", type=int, default=0, show_default=True)
@click.option("--tick-color", default="#000000", show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def construct_divide_segment(
    state: State, page_index: int, p1: str, p2: str, n: int, label_prefix: str, ticks: int, tick_color: str, group: str | None
) -> None:
    """Divide segment (p1, p2) into n equal parts."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct divide-segment {p1} {p2}")
    res = _run_or_fail(
        geo_mod.add_divide_segment,
        doc,
        page_index,
        p1,
        p2,
        n=n,
        label_prefix=label_prefix,
        ticks=ticks,
        tick_color=tick_color,
        group=group,
    )
    state.finish_mutation(res)


@geo_construct.command("parallel")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("through")
@click.argument("a")
@click.argument("b")
@click.option("--scale", "length_scale", type=float, default=1.0, show_default=True)
@click.option("--both/--one-side", "extend_both", default=True, show_default=True)
@click.option("--color", default="#1565c0", show_default=True)
@click.option("--width", type=float, default=2.0, show_default=True)
@click.option("--dashed/--solid", default=False, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def construct_parallel(
    state: State,
    page_index: int,
    through: str,
    a: str,
    b: str,
    length_scale: float,
    extend_both: bool,
    color: str,
    width: float,
    dashed: bool,
    group: str | None,
) -> None:
    """Construct a line through `through` parallel to (a, b)."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct parallel {through}")
    res = _run_or_fail(
        geo_mod.add_parallel,
        doc,
        page_index,
        through,
        a,
        b,
        length_scale=length_scale,
        extend_both=extend_both,
        color=color,
        width=width,
        dashed=dashed,
        group=group,
    )
    state.finish_mutation(res)


@geo_construct.command("perpendicular")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("through")
@click.argument("a")
@click.argument("b")
@click.option("--scale", "length_scale", type=float, default=0.6, show_default=True)
@click.option("--both/--one-side", "extend_both", default=True, show_default=True)
@click.option("--color", default="#1565c0", show_default=True)
@click.option("--width", type=float, default=2.0, show_default=True)
@click.option("--dashed/--solid", default=False, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def construct_perpendicular(
    state: State,
    page_index: int,
    through: str,
    a: str,
    b: str,
    length_scale: float,
    extend_both: bool,
    color: str,
    width: float,
    dashed: bool,
    group: str | None,
) -> None:
    """Construct a line through `through` perpendicular to (a, b)."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct perpendicular {through}")
    res = _run_or_fail(
        geo_mod.add_perpendicular,
        doc,
        page_index,
        through,
        a,
        b,
        length_scale=length_scale,
        extend_both=extend_both,
        color=color,
        width=width,
        dashed=dashed,
        group=group,
    )
    state.finish_mutation(res)


@geo_construct.command("altitude")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("vertex")
@click.argument("p1")
@click.argument("p2")
@click.option("--foot-label", default="H", show_default=True)
@click.option("--color", default="#d32f2f", show_default=True)
@click.option("--width", type=float, default=2.0, show_default=True)
@click.option("--dashed/--solid", default=True, show_default=True)
@click.option("--right-angle/--no-right-angle", default=True, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def construct_altitude(
    state: State,
    page_index: int,
    vertex: str,
    p1: str,
    p2: str,
    foot_label: str,
    color: str,
    width: float,
    dashed: bool,
    right_angle: bool,
    group: str | None,
) -> None:
    """Construct altitude from vertex onto line (p1, p2) with dynamic foot."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct altitude {vertex}")
    res = _run_or_fail(
        geo_mod.add_altitude,
        doc,
        page_index,
        vertex,
        p1,
        p2,
        foot_label=foot_label,
        color=color,
        width=width,
        dashed=dashed,
        right_angle=right_angle,
        group=group,
    )
    state.finish_mutation(res)


@geo_construct.command("bisector")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("vertex")
@click.argument("p1")
@click.argument("p2")
@click.option("--label", default="D", show_default=True)
@click.option("--to-opposite/--ray", default=True, show_default=True)
@click.option("--length", type=float, default=None)
@click.option("--color", default="#1565c0", show_default=True)
@click.option("--width", type=float, default=2.0, show_default=True)
@click.option("--dashed/--solid", default=True, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def construct_bisector(
    state: State,
    page_index: int,
    vertex: str,
    p1: str,
    p2: str,
    label: str,
    to_opposite: bool,
    length: float | None,
    color: str,
    width: float,
    dashed: bool,
    group: str | None,
) -> None:
    """Construct interior angle bisector of p1-vertex-p2."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct bisector {vertex}")
    res = _run_or_fail(
        geo_mod.add_angle_bisector,
        doc,
        page_index,
        vertex,
        p1,
        p2,
        label=label,
        to_opposite=to_opposite,
        length=length,
        color=color,
        width=width,
        dashed=dashed,
        group=group,
    )
    state.finish_mutation(res)


@geo_construct.command("intersection")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("a1")
@click.argument("a2")
@click.argument("b1")
@click.argument("b2")
@click.option("--label", default="I", show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def construct_intersection(
    state: State, page_index: int, a1: str, a2: str, b1: str, b2: str, label: str, group: str | None
) -> None:
    """Construct intersection point of lines (a1, a2) and (b1, b2)."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct intersection {label}")
    res = _run_or_fail(geo_mod.add_intersection, doc, page_index, a1, a2, b1, b2, label=label, group=group)
    state.finish_mutation(res)


def _register_triangle_center_cmd(cmd_name: str, center_kind: str, default_lbl: str, default_circle: bool, help_text: str) -> None:
    @geo_construct.command(cmd_name, help=help_text)
    @click.option("--page", "page_index", type=int, default=0, show_default=True)
    @click.argument("a")
    @click.argument("b")
    @click.argument("c")
    @click.option("--label", default=default_lbl, show_default=True)
    @click.option("--circle/--no-circle", "draw_circle", default=default_circle, show_default=True)
    @click.option("--color", default="#1565c0", show_default=True)
    @click.option("--width", type=float, default=2.0, show_default=True)
    @click.option("--dashed/--solid", default=False, show_default=True)
    @click.option("--group", default=None)
    @click.pass_obj
    def _cmd(
        state: State,
        page_index: int,
        a: str,
        b: str,
        c: str,
        label: str,
        draw_circle: bool,
        color: str,
        width: float,
        dashed: bool,
        group: str | None,
    ) -> None:
        doc = _run_or_fail(state.target_doc)
        state.session.snapshot(f"geo construct {cmd_name}")
        res = _run_or_fail(
            geo_mod.add_triangle_center,
            doc,
            page_index,
            a,
            b,
            c,
            center_kind,
            label=label,
            draw_circle=draw_circle,
            color=color,
            width=width,
            dashed=dashed,
            group=group,
        )
        state.finish_mutation(res)


_register_triangle_center_cmd("centroid", "centroid", "G", False, "Construct triangle centroid.")
_register_triangle_center_cmd("orthocenter", "orthocenter", "H", False, "Construct triangle orthocenter.")
_register_triangle_center_cmd("circumcenter", "circumcenter", "O", False, "Construct circumcenter.")
_register_triangle_center_cmd("incenter", "incenter", "I", False, "Construct incenter.")
_register_triangle_center_cmd("circumcircle", "circumcircle", "O", True, "Construct circumcircle through 3 vertices.")
_register_triangle_center_cmd("incircle", "incircle", "I", True, "Construct incircle tangent to 3 sides.")


@geo_construct.command("reflect-point")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("pt")
@click.argument("center")
@click.option("--label", default="")
@click.option("--group", default=None)
@click.pass_obj
def construct_reflect_point(state: State, page_index: int, pt: str, center: str, label: str, group: str | None) -> None:
    """Point reflection of pt across center."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct reflect-point {pt}")
    res = _run_or_fail(geo_mod.add_reflect_point, doc, page_index, pt, center, label=label, group=group)
    state.finish_mutation(res)


@geo_construct.command("reflect-line")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("pt")
@click.argument("a")
@click.argument("b")
@click.option("--label", default="")
@click.option("--group", default=None)
@click.pass_obj
def construct_reflect_line(state: State, page_index: int, pt: str, a: str, b: str, label: str, group: str | None) -> None:
    """Axial reflection of pt across line (a, b)."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct reflect-line {pt}")
    res = _run_or_fail(geo_mod.add_reflect_line, doc, page_index, pt, a, b, label=label, group=group)
    state.finish_mutation(res)


@geo_construct.command("translate")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("pt")
@click.argument("from_pt")
@click.argument("to_pt")
@click.option("--label", default="")
@click.option("--group", default=None)
@click.pass_obj
def construct_translate(state: State, page_index: int, pt: str, from_pt: str, to_pt: str, label: str, group: str | None) -> None:
    """Translate pt by vector (from_pt -> to_pt)."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct translate {pt}")
    res = _run_or_fail(geo_mod.add_translate_point, doc, page_index, pt, from_pt, to_pt, label=label, group=group)
    state.finish_mutation(res)


@geo_construct.command("rotate")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("pt")
@click.argument("center")
@click.option("--deg", type=float, default=90.0, show_default=True)
@click.option("--label", default="")
@click.option("--group", default=None)
@click.pass_obj
def construct_rotate(state: State, page_index: int, pt: str, center: str, deg: float, label: str, group: str | None) -> None:
    """Rotate pt around center by deg degrees CCW."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct rotate {pt}")
    res = _run_or_fail(geo_mod.add_rotate_point, doc, page_index, pt, center, deg=deg, label=label, group=group)
    state.finish_mutation(res)


@geo_construct.command("homothety")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("pt")
@click.argument("center")
@click.option("--k", type=float, default=2.0, show_default=True)
@click.option("--label", default="")
@click.option("--group", default=None)
@click.pass_obj
def construct_homothety(state: State, page_index: int, pt: str, center: str, k: float, label: str, group: str | None) -> None:
    """Homothety of pt from center by scale factor k."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct homothety {pt}")
    res = _run_or_fail(geo_mod.add_homothety_point, doc, page_index, pt, center, k=k, label=label, group=group)
    state.finish_mutation(res)


@geo_construct.command("tangents")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.argument("ext_pt")
@click.argument("center")
@click.argument("radius_pt")
@click.option("--labels", default="T1,T2", show_default=True)
@click.option("--color", default="#1565c0", show_default=True)
@click.option("--width", type=float, default=2.0, show_default=True)
@click.option("--dashed/--solid", default=False, show_default=True)
@click.option("--group", default=None)
@click.pass_obj
def construct_tangents(
    state: State,
    page_index: int,
    ext_pt: str,
    center: str,
    radius_pt: str,
    labels: str,
    color: str,
    width: float,
    dashed: bool,
    group: str | None,
) -> None:
    """Construct tangent segment(s) from ext_pt to circle (center, radius_pt)."""
    parts = [s.strip() for s in labels.split(",") if s.strip()]
    lbl_pair = (parts[0] if len(parts) > 0 else "T1", parts[1] if len(parts) > 1 else "T2")
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"geo construct tangents {ext_pt}")
    res = _run_or_fail(
        geo_mod.add_circle_tangents,
        doc,
        page_index,
        ext_pt,
        center,
        radius_pt,
        color=color,
        width=width,
        dashed=dashed,
        labels=lbl_pair,
        group=group,
    )
    state.finish_mutation(res)


# ── stroke ────────────────────────────────────────────────────────────


@cli.group()
def stroke() -> None:
    """Inspect and draw ink strokes."""


@stroke.command("list")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.pass_obj
def stroke_list(state: State, page_index: int) -> None:
    """List strokes on a page."""
    doc = _run_or_fail(state.target_doc)
    state.emit({"strokes": _run_or_fail(items_mod.list_strokes, doc, page_index)})


@stroke.command("add")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("--pts", "pts_spec", required=True, help="Points 'x1,y1;x2,y2;...' or JSON array.")
@click.option("--kind", type=click.Choice(["pen", "highlighter"]), default="pen", show_default=True)
@click.option("--color", default="#000000", show_default=True)
@click.option("--width", type=float, default=2.75, show_default=True)
@click.pass_obj
def stroke_add(state: State, page_index: int, pts_spec: str, kind: str, color: str, width: float) -> None:
    """Add an ink stroke to a page."""
    coords = _run_or_fail(_parse_coords, pts_spec)
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot("stroke add")
    res = _run_or_fail(items_mod.add_stroke, doc, page_index, coords, kind=kind, color=color, width=width)
    state.finish_mutation(res)


@stroke.command("clear")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.pass_obj
def stroke_clear(state: State, page_index: int) -> None:
    """Clear all strokes on a page."""
    doc = _run_or_fail(state.target_doc)
    state.session.snapshot(f"stroke clear {page_index}")
    res = _run_or_fail(items_mod.clear_strokes, doc, page_index)
    state.finish_mutation(res)


# ── export ────────────────────────────────────────────────────────────


@cli.group()
def export() -> None:
    """Export previews, LaTeX/Markdown problems, assets, and JSON."""


@export.command("preview")
@click.option("--page", "page_index", type=int, default=0, show_default=True)
@click.option("-o", "--output", required=True, help="Output PNG file path.")
@click.option("--scale", type=float, default=1.0, show_default=True)
@click.pass_obj
def export_preview(state: State, page_index: int, output: str, scale: float) -> None:
    """Render a visual PNG preview of a notebook page."""
    doc = _run_or_fail(state.target_doc)
    res = _run_or_fail(export_mod.render_page_preview, doc, page_index, output, scale=scale)
    state.emit(res)


@export.command("problems")
@click.option("-o", "--output", required=True, help="Output .tex or .md file path.")
@click.option("--format", "fmt", type=click.Choice(["tex", "md"]), default="tex", show_default=True)
@click.option("--figs-dir", default=None, help="Optional folder to extract embedded problem figures.")
@click.pass_obj
def export_problems_cmd(state: State, output: str, fmt: str, figs_dir: str | None) -> None:
    """Export all LaTeX problem cards across the notebook."""
    data = _run_or_fail(state.session.ensure_open)
    res = _run_or_fail(export_mod.export_problems, data, output, fmt=fmt, extract_figs_dir=figs_dir)
    state.emit(res)


@export.command("assets")
@click.option("-o", "--output-dir", required=True, help="Directory to write extracted PDFs/images.")
@click.pass_obj
def export_assets_cmd(state: State, output_dir: str) -> None:
    """Extract embedded PDFs and images from the notebook."""
    data = _run_or_fail(state.session.ensure_open)
    res = _run_or_fail(export_mod.export_assets, data, output_dir)
    state.emit(res)


@export.command("json")
@click.option("-o", "--output", default=None, help="Output JSON path (stdout if omitted).")
@click.option("--strip-media/--include-media", default=False, show_default=True)
@click.pass_obj
def export_json_cmd(state: State, output: str | None, strip_media: bool) -> None:
    """Export raw or media-stripped notebook JSON."""
    data = _run_or_fail(state.session.ensure_open)
    res = _run_or_fail(export_mod.export_json, data, out_path=output, strip_media=strip_media)
    if output is not None:
        state.emit(res)
    else:
        click.echo(json.dumps(res, ensure_ascii=False, indent=2))


# ── config & library & app & session ──────────────────────────────────


@cli.group()
def config() -> None:
    """View and manage per-machine NoteRenderer storage and executable settings."""


@config.command("show")
@click.pass_obj
def config_show(state: State) -> None:
    """Show the resolved configuration values, sources, and config file path."""
    cfg = _run_or_fail(backend.get_resolved_config)
    if state.json_mode:
        state.emit(cfg)
    else:
        click.echo(f"Config file: {cfg['config_file']} ({'exists' if cfg['config_exists'] else 'not created'})")
        for k, meta in cfg["settings"].items():
            click.echo(f"  {k:18s} = {meta['value']}  [{meta['source']}]")


@config.command("set")
@click.argument("key")
@click.argument("value")
@click.pass_obj
def config_set(state: State, key: str, value: str) -> None:
    """Persist a setting (library-dir, output-dir, save-mode, filename-template, exe-path)."""
    cfg = _run_or_fail(backend.set_config_value, key, value)
    if state.json_mode:
        state.emit(cfg)
    else:
        norm = backend.normalize_config_key(key)
        meta = cfg["settings"][norm]
        click.echo(f"Updated {norm} = {meta['value']} ({cfg['config_file']})")


@config.command("unset")
@click.argument("key")
@click.pass_obj
def config_unset(state: State, key: str) -> None:
    """Remove a persisted setting so it falls back to env/default."""
    cfg = _run_or_fail(backend.unset_config_value, key)
    if state.json_mode:
        state.emit(cfg)
    else:
        norm = backend.normalize_config_key(key)
        meta = cfg["settings"][norm]
        click.echo(f"Unset {norm}; resolved value = {meta['value']} [{meta['source']}]")


@config.command("reset")
@click.pass_obj
def config_reset(state: State) -> None:
    """Clear all persisted configuration overrides."""
    cfg = _run_or_fail(backend.reset_config)
    if state.json_mode:
        state.emit(cfg)
    else:
        click.echo(f"Reset configuration at {cfg['config_file']}")


@cli.group()
def library() -> None:
    """Browse and search your local NoteRenderer notebook library (read-only)."""


@library.command("list")
@click.option("--dir", "lib_dir", default=None, help="Override library directory.")
@click.pass_obj
def library_list(state: State, lib_dir: str | None) -> None:
    """List .nrn notebooks in the NoteRenderer folder."""
    entries = _run_or_fail(backend.list_library, lib_dir)
    state.emit({"directory": str(lib_dir or backend.get_default_library_dir()), "notebooks": entries})


@library.command("search")
@click.argument("query")
@click.option("--dir", "lib_dir", default=None, help="Override library directory.")
@click.pass_obj
def library_search(state: State, query: str, lib_dir: str | None) -> None:
    """Search .nrn notebooks by filename or problem LaTeX content."""
    matches = _run_or_fail(backend.search_library, query, lib_dir)
    state.emit({"query": query, "matches": matches})


@cli.group()
def app() -> None:
    """Inspect and launch the installed NoteRenderer desktop application."""


@app.command("status")
@click.pass_obj
def app_status(state: State) -> None:
    """Check whether NoteRenderer.exe and the notebook library are available."""
    state.emit(backend.get_app_status())


@app.command("open")
@click.argument("path", required=False)
@click.pass_obj
def app_open(state: State, path: str | None) -> None:
    """Open a .nrn notebook in NoteRenderer.exe."""
    if path:
        target = str(backend.resolve_cli_nrn_path(path, for_create=False))
    else:
        target = str(state.session.project_path) if state.session.project_path else None
    if not target:
        raise click.ClickException("Specify a .nrn file path or pass --project <file.nrn>")
    res = _run_or_fail(backend.open_in_noterenderer, target)
    state.emit(res)


@cli.group()
def session() -> None:
    """Inspect session status and undo/redo history."""


@session.command("status")
@click.pass_obj
def session_status(state: State) -> None:
    """Show active project, modified flag, and undo/redo depth."""
    state.emit(state.session.status())


@session.command("undo")
@click.pass_obj
def session_undo(state: State) -> None:
    """Undo the last mutation in the active session."""
    res = _run_or_fail(state.session.undo)
    state.finish_mutation(res)


@session.command("redo")
@click.pass_obj
def session_redo(state: State) -> None:
    """Redo the last undone mutation in the active session."""
    res = _run_or_fail(state.session.redo)
    state.finish_mutation(res)


@session.command("history")
@click.pass_obj
def session_history(state: State) -> None:
    """Show recent session operations."""
    state.emit({"history": state.session.history_log})


# ── repl ──────────────────────────────────────────────────────────────


@cli.command("repl")
@click.argument("project_path", required=False)
@click.pass_obj
def repl(state: State, project_path: str | None) -> None:
    """Start the interactive NoteRenderer REPL."""
    if project_path:
        resolved = str(backend.resolve_cli_nrn_path(project_path, for_create=False))
        _run_or_fail(state.session.open, resolved)

    state.in_repl = True
    skin = ReplSkin("noterenderer", version=__version__)
    skin.print_banner()
    pt_session = skin.create_prompt_session()

    commands_help = {
        "config show | set <key> <val>": "View or configure per-machine library/output paths and filename template",
        "notebook new [-o <file.nrn>]": "Create a new notebook (uses configured output_dir or cwd)",
        "notebook open <file.nrn>": "Open an existing notebook",
        "notebook save [-o file.nrn]": "Save current notebook",
        "notebook info / validate": "Inspect or validate active notebook",
        "sheet list | add <name>": "Manage notebook sheets",
        "page list | add | clear <idx>": "Manage pages",
        "problem add --tex '...' --title '...'": "Add LaTeX problem card",
        "problem import-tex <file.tex>": "Batch-import LaTeX problems",
        "graph add --fn 'x^2-2x-3'": "Plot function graph",
        "geo preset-list [--category ...]": "List all 45 quick-draw toolbar presets",
        "geo draw <preset>": "Draw a quick-draw shape (triangle, cube, pyramid-parallelogram-sa, ...)",
        "geo construct <tool> ...": "Dynamic constructions (altitude, circumcircle, bisector, ...)",
        "geo inspect-schema [file.nrn]": "Inspect native geo types/shapes in a .nrn file",
        "geo add-polygon --points '100,100;300,100;200,250' --labels 'A,B,C'": "Add custom geometry",
        "pdf import <file.pdf>": "Import PDF pages as background",
        "export preview -o out.png": "Render PNG preview of current page",
        "app open [file.nrn]": "Open notebook in NoteRenderer.exe",
        "session undo | redo | status": "Undo/redo or inspect session",
        "help | quit | exit": "Show help or exit REPL",
    }

    while True:
        proj_name = state.session.project_path.name if state.session.project_path else ""
        try:
            line = skin.get_input(pt_session, project_name=proj_name, modified=state.session.modified)
        except (EOFError, KeyboardInterrupt):
            skin.print_goodbye()
            break

        if not line:
            continue
        lower = line.lower()
        if lower in ("quit", "exit", "q"):
            skin.print_goodbye()
            break
        if lower in ("help", "?"):
            skin.help(commands_help)
            continue

        try:
            args = shlex.split(line)
        except ValueError as exc:
            skin.error(f"Parse error: {exc}")
            continue

        try:
            cli.main(args=args, prog_name="noterender", obj=state, standalone_mode=False)
        except click.ClickException as exc:
            skin.error(exc.format_message())
        except SystemExit:
            pass
        except Exception as exc:
            skin.error(str(exc))


def main() -> None:
    cli(prog_name="noterender")


if __name__ == "__main__":
    main()
