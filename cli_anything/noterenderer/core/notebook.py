"""Notebook, sheet, and page operations for NoteRenderer .nrn files."""

from __future__ import annotations

import gzip
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from cli_anything.noterenderer.core.schema import (
    make_empty_doc,
    make_empty_page,
    make_envelope,
    new_id,
    validate_envelope,
)


def load_nrn(path: str | Path) -> dict[str, Any]:
    """Load a .nrn file (GZIP UTF-8 JSON, with fallback for plain JSON)."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Notebook not found: {p}")

    raw = p.read_bytes()
    if raw[:2] == b"\x1f\x8b":
        text = gzip.decompress(raw).decode("utf-8")
    else:
        text = raw.decode("utf-8")

    data = json.loads(text)
    if not isinstance(data, dict) or "doc" not in data:
        raise ValueError(f"Invalid NoteRenderer notebook structure: {p}")
    return data


def save_nrn(data: dict[str, Any], path: str | Path) -> str:
    """Atomically save a .nrn envelope as GZIP-compressed UTF-8 JSON."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    fd, tmp_path = tempfile.mkstemp(prefix=".nrn_tmp_", suffix=".nrn", dir=str(p.parent))
    try:
        with os.fdopen(fd, "wb") as raw_fp:
            with gzip.GzipFile(fileobj=raw_fp, mode="wb", mtime=0) as gz:
                gz.write(payload)
        os.replace(tmp_path, p)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
    return str(p.resolve())


def create_notebook(
    paper: str = "grid",
    spacing: int = 28,
    title_box: bool = True,
    names: bool = False,
    dot_size: int = 3,
    infinite: bool = False,
    sheet_name: str = "Sheet 1",
    paper_color: str | None = None,
    page_count: int = 1,
) -> dict[str, Any]:
    """Create a fresh NoteRenderer notebook envelope."""
    doc = make_empty_doc(
        paper=paper,
        spacing=spacing,
        title_box=title_box,
        names=names,
        dot_size=dot_size,
        infinite=infinite,
        sheet_name=sheet_name,
        paper_color=paper_color,
        page_count=page_count,
    )
    return make_envelope(doc)


def get_sheet_doc(data: dict[str, Any], sheet: str | int | None = None) -> dict[str, Any]:
    """Resolve a target sheet (None/0/'Sheet 1'/index/id/name) to its doc dict."""
    primary = data["doc"]
    if sheet is None or sheet == "" or sheet == 0 or str(sheet) == "0":
        return primary

    primary_name = primary.get("sheetName", "Sheet 1")
    if isinstance(sheet, str) and sheet == primary_name:
        return primary

    sheets = primary.get("sheets") or []
    # Try numeric 1-based sheet index
    try:
        idx = int(sheet)
        if 1 <= idx <= len(sheets):
            return sheets[idx - 1]["doc"]
        raise IndexError(f"Sheet index {idx} out of range (0..{len(sheets)})")
    except (ValueError, TypeError):
        pass

    # Match by name or id
    for sh in sheets:
        if sh.get("name") == sheet or sh.get("id") == sheet:
            return sh["doc"]

    raise KeyError(f"Sheet not found: {sheet!r}")


def list_sheets(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Return summary info for the primary sheet and all secondary sheets."""
    primary = data["doc"]
    result = [
        {
            "index": 0,
            "id": "primary",
            "name": primary.get("sheetName", "Sheet 1"),
            "pages": len(primary.get("pages", [])),
            "paper": primary.get("paper", "grid"),
        }
    ]
    for idx, sh in enumerate(primary.get("sheets") or [], start=1):
        sdoc = sh.get("doc", {})
        result.append(
            {
                "index": idx,
                "id": sh.get("id", ""),
                "name": sh.get("name", f"Sheet {idx + 1}"),
                "pages": len(sdoc.get("pages", [])),
                "paper": sdoc.get("paper", "grid"),
            }
        )
    return result


def add_sheet(
    data: dict[str, Any],
    name: str,
    paper: str | None = None,
    spacing: int | None = None,
    page_count: int = 1,
    paper_color: str | None = None,
) -> dict[str, Any]:
    """Add a secondary sheet to doc.sheets."""
    primary = data["doc"]
    sheets = primary.setdefault("sheets", [])
    sheet_id = new_id("s", 5)
    sdoc = make_empty_doc(
        paper=paper or primary.get("paper", "grid"),
        spacing=spacing if spacing is not None else int(primary.get("spacing", 28)),
        title_box=bool(primary.get("titleBox", True)),
        names=bool(primary.get("names", False)),
        dot_size=int(primary.get("dotSize", 3)),
        infinite=bool(primary.get("infinite", False)),
        sheet_name=name,
        paper_color=paper_color if paper_color is not None else primary.get("paperColor"),
        page_count=page_count,
    )
    entry = {"id": sheet_id, "name": name, "doc": sdoc}
    sheets.append(entry)
    return {
        "index": len(sheets),
        "id": sheet_id,
        "name": name,
        "pages": len(sdoc["pages"]),
    }


def rename_sheet(data: dict[str, Any], sheet: str | int, new_name: str) -> dict[str, Any]:
    """Rename the primary sheet or a secondary sheet."""
    primary = data["doc"]
    if sheet in (None, 0, "0") or sheet == primary.get("sheetName", "Sheet 1"):
        old_name = primary.get("sheetName", "Sheet 1")
        primary["sheetName"] = new_name
        return {"index": 0, "old_name": old_name, "new_name": new_name}

    sheets = primary.get("sheets") or []
    target_idx = None
    try:
        idx = int(sheet)
        if 1 <= idx <= len(sheets):
            target_idx = idx - 1
    except (ValueError, TypeError):
        for i, sh in enumerate(sheets):
            if sh.get("name") == sheet or sh.get("id") == sheet:
                target_idx = i
                break

    if target_idx is None:
        raise KeyError(f"Sheet not found: {sheet!r}")

    sh = sheets[target_idx]
    old_name = sh.get("name", "")
    sh["name"] = new_name
    if isinstance(sh.get("doc"), dict):
        sh["doc"]["sheetName"] = new_name
    return {"index": target_idx + 1, "id": sh.get("id"), "old_name": old_name, "new_name": new_name}


def remove_sheet(data: dict[str, Any], sheet: str | int) -> dict[str, Any]:
    """Remove a secondary sheet (index >= 1, name, or id)."""
    primary = data["doc"]
    if sheet in (None, 0, "0"):
        raise ValueError("Cannot remove primary sheet (index 0)")

    sheets = primary.get("sheets") or []
    target_idx = None
    try:
        idx = int(sheet)
        if 1 <= idx <= len(sheets):
            target_idx = idx - 1
    except (ValueError, TypeError):
        for i, sh in enumerate(sheets):
            if sh.get("name") == sheet or sh.get("id") == sheet:
                target_idx = i
                break

    if target_idx is None:
        raise KeyError(f"Sheet not found: {sheet!r}")

    removed = sheets.pop(target_idx)
    return {"removed_index": target_idx + 1, "id": removed.get("id"), "name": removed.get("name")}


def set_paper(
    doc: dict[str, Any],
    paper: str | None = None,
    spacing: int | None = None,
    paper_color: str | None = None,
    dot_size: int | None = None,
    title_box: bool | None = None,
    names: bool | None = None,
    infinite: bool | None = None,
) -> dict[str, Any]:
    """Update paper and display settings on a sheet doc."""
    if paper is not None:
        doc["paper"] = paper
    if spacing is not None:
        doc["spacing"] = int(spacing)
    if paper_color is not None:
        if paper_color == "":
            doc.pop("paperColor", None)
        else:
            doc["paperColor"] = paper_color
    if dot_size is not None:
        doc["dotSize"] = int(dot_size)
    if title_box is not None:
        doc["titleBox"] = bool(title_box)
    if names is not None:
        doc["names"] = bool(names)
    if infinite is not None:
        doc["infinite"] = bool(infinite)
    return {
        "paper": doc.get("paper"),
        "spacing": doc.get("spacing"),
        "paperColor": doc.get("paperColor"),
        "dotSize": doc.get("dotSize"),
        "titleBox": doc.get("titleBox"),
        "names": doc.get("names"),
        "infinite": doc.get("infinite"),
    }


def _ensure_page(doc: dict[str, Any], page_index: int) -> dict[str, Any]:
    pages = doc.get("pages", [])
    if page_index < 0 or page_index >= len(pages):
        raise IndexError(f"Page index {page_index} out of range (0..{max(0, len(pages) - 1)})")
    page = pages[page_index]
    page.setdefault("strokes", [])
    page.setdefault("items", [])
    page.setdefault("geo", {"points": {}, "shapes": []})
    page["geo"].setdefault("points", {})
    page["geo"].setdefault("shapes", [])
    return page


def list_pages(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Summarize all pages in a sheet doc."""
    out: list[dict[str, Any]] = []
    for idx, p in enumerate(doc.get("pages", [])):
        items = p.get("items", [])
        geo = p.get("geo") or {}
        type_counts: dict[str, int] = {}
        for it in items:
            t = it.get("type", "unknown")
            type_counts[t] = type_counts.get(t, 0) + 1
        out.append(
            {
                "index": idx,
                "id": p.get("id", ""),
                "height": p.get("height"),
                "strokes": len(p.get("strokes", [])),
                "items": len(items),
                "item_types": type_counts,
                "geo_points": len(geo.get("points") or {}),
                "geo_shapes": len(geo.get("shapes") or []),
            }
        )
    return out


def add_page(doc: dict[str, Any], index: int | None = None, height: float | None = None) -> dict[str, Any]:
    """Append or insert a blank page into a sheet doc."""
    pages = doc.setdefault("pages", [])
    page = make_empty_page(height=height)
    if index is None or index >= len(pages):
        pages.append(page)
        final_idx = len(pages) - 1
    else:
        idx = max(0, index)
        pages.insert(idx, page)
        final_idx = idx
    return {"index": final_idx, "id": page["id"], "height": page.get("height"), "total_pages": len(pages)}


def remove_page(doc: dict[str, Any], page_index: int) -> dict[str, Any]:
    """Remove a page from a sheet doc (keeps at least 1 page)."""
    pages = doc.get("pages", [])
    if len(pages) <= 1:
        raise ValueError("Cannot remove the only remaining page in a sheet")
    _ensure_page(doc, page_index)
    removed = pages.pop(page_index)
    return {"removed_index": page_index, "id": removed.get("id"), "total_pages": len(pages)}


def clear_page(doc: dict[str, Any], page_index: int) -> dict[str, Any]:
    """Clear strokes, items, and geo objects on a page."""
    page = _ensure_page(doc, page_index)
    cleared = {
        "strokes": len(page.get("strokes", [])),
        "items": len(page.get("items", [])),
        "geo_points": len((page.get("geo") or {}).get("points") or {}),
        "geo_shapes": len((page.get("geo") or {}).get("shapes") or []),
    }
    page["strokes"] = []
    page["items"] = []
    page["geo"] = {"points": {}, "shapes": []}
    return {"page_index": page_index, "cleared": cleared}


def resize_page(doc: dict[str, Any], page_index: int, height: float | None) -> dict[str, Any]:
    """Set or clear explicit page height."""
    page = _ensure_page(doc, page_index)
    if height is None or height <= 0:
        page.pop("height", None)
    else:
        page["height"] = float(height)
    return {"page_index": page_index, "id": page.get("id"), "height": page.get("height")}


def _doc_stats(doc: dict[str, Any]) -> dict[str, Any]:
    pages = doc.get("pages", [])
    strokes = 0
    problems = 0
    graphs = 0
    images = 0
    geo_points = 0
    geo_shapes = 0
    for p in pages:
        strokes += len(p.get("strokes", []))
        for it in p.get("items", []):
            t = it.get("type")
            if t == "problem":
                problems += 1
            elif t == "graph":
                graphs += 1
            elif t == "image":
                images += 1
        geo = p.get("geo") or {}
        geo_points += len(geo.get("points") or {})
        geo_shapes += len(geo.get("shapes") or [])
    return {
        "sheet_name": doc.get("sheetName", "Sheet 1"),
        "paper": doc.get("paper", "grid"),
        "paper_color": doc.get("paperColor"),
        "spacing": doc.get("spacing", 28),
        "pages": len(pages),
        "strokes": strokes,
        "problems": problems,
        "graphs": graphs,
        "images": images,
        "geo_points": geo_points,
        "geo_shapes": geo_shapes,
        "pdfs": len(doc.get("pdfs") or {}),
    }


def get_notebook_info(data: dict[str, Any]) -> dict[str, Any]:
    """Return comprehensive metadata and counts for a .nrn notebook."""
    primary = data["doc"]
    validation = validate_envelope(data)
    sheets_info = [_doc_stats(primary)]
    for sh in primary.get("sheets") or []:
        if isinstance(sh, dict) and isinstance(sh.get("doc"), dict):
            st = _doc_stats(sh["doc"])
            st["sheet_id"] = sh.get("id")
            st["sheet_name"] = sh.get("name", st["sheet_name"])
            sheets_info.append(st)

    totals = {
        "sheets": len(sheets_info),
        "pages": sum(s["pages"] for s in sheets_info),
        "strokes": sum(s["strokes"] for s in sheets_info),
        "problems": sum(s["problems"] for s in sheets_info),
        "graphs": sum(s["graphs"] for s in sheets_info),
        "images": sum(s["images"] for s in sheets_info),
        "geo_points": sum(s["geo_points"] for s in sheets_info),
        "geo_shapes": sum(s["geo_shapes"] for s in sheets_info),
        "pdfs": sum(s["pdfs"] for s in sheets_info),
    }
    return {
        "format": data.get("format"),
        "version": data.get("version"),
        "valid": validation["valid"],
        "totals": totals,
        "sheets": sheets_info,
    }
