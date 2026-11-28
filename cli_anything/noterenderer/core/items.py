"""Items (problems, graphs, images, PDFs) and ink strokes for NoteRenderer."""

from __future__ import annotations

import base64
import io
import re
from pathlib import Path
from typing import Any

from PIL import Image

from cli_anything.noterenderer.core.notebook import _ensure_page, add_page
from cli_anything.noterenderer.core.schema import (
    DEFAULT_PAGE_WIDTH,
    GRAPH_COLORS,
    new_id,
)


def _next_y(page: dict[str, Any], top_margin: float = 24.0, gap: float = 24.0) -> float:
    """Compute a non-overlapping Y coordinate below existing foreground items."""
    bottom = 0.0
    for it in page.get("items", []):
        if it.get("bg"):
            continue
        iy = float(it.get("y", 0.0))
        ih = float(it.get("h", 0.0))
        if iy + ih > bottom:
            bottom = iy + ih
    return top_margin if bottom <= 0.0 else bottom + gap


def _estimate_problem_height(tex: str, width: float = 1000.0, size: int = 26) -> float:
    """Estimate a reasonable bounding height for a problem card from its LaTeX lines."""
    lines = tex.splitlines() or [tex]
    chars_per_line = max(28, int((width - 48) / max(10, size * 0.52)))
    visual_lines = 0
    for line in lines:
        stripped = line.strip()
        if not stripped:
            visual_lines += 1
        else:
            visual_lines += max(1, (len(stripped) + chars_per_line - 1) // chars_per_line)
    return float(max(140, min(1400, 64 + visual_lines * (size * 1.45))))


def _encode_image_file(image_path: str | Path) -> tuple[str, int, int]:
    """Read an image file and return (data_uri, width, height)."""
    p = Path(image_path)
    if not p.is_file():
        raise FileNotFoundError(f"Image file not found: {p}")

    ext = p.suffix.lower()
    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"
    raw = p.read_bytes()
    with Image.open(io.BytesIO(raw)) as img:
        w, h = img.size
        if ext not in (".jpg", ".jpeg", ".png"):
            buf = io.BytesIO()
            img.convert("RGBA" if "A" in img.mode else "RGB").save(buf, format="PNG")
            raw = buf.getvalue()
            mime = "image/png"
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}", int(w), int(h)


def add_problem(
    doc: dict[str, Any],
    page_index: int,
    tex: str,
    title: str = "",
    x: float = 120.0,
    y: float | None = None,
    w: float = 1000.0,
    h: float | None = None,
    frame: str = "boxed",
    color: str = "#650f12",
    size: int = 26,
    figs: list[str] | None = None,
) -> dict[str, Any]:
    """Add a LaTeX problem card to the given page."""
    page = _ensure_page(doc, page_index)
    pos_y = float(y) if y is not None else _next_y(page)
    box_h = float(h) if h is not None else _estimate_problem_height(tex, width=w, size=size)

    fig_entries: list[dict[str, Any]] = []
    for fpath in figs or []:
        uri, fw, fh = _encode_image_file(fpath)
        scale = min(1.0, 400.0 / max(1, fw))
        fig_entries.append({"src": uri, "w": round(fw * scale, 2), "h": round(fh * scale, 2)})

    item: dict[str, Any] = {
        "id": new_id("", 12),
        "type": "problem",
        "x": float(x),
        "y": pos_y,
        "w": float(w),
        "h": box_h,
        "tex": tex,
        "frame": frame,
        "title": title,
        "color": color,
        "size": int(size),
        "figs": fig_entries,
    }
    page["items"].append(item)
    return {
        "id": item["id"],
        "page_index": page_index,
        "title": title,
        "x": item["x"],
        "y": item["y"],
        "w": item["w"],
        "h": item["h"],
        "figs": len(fig_entries),
    }


def _split_tex_problems(tex_text: str) -> list[str]:
    """Extract problem blocks from LaTeX text."""
    ex_blocks = re.findall(r"(\\begin\{ex\}.*?\\end\{ex\})", tex_text, flags=re.DOTALL)
    if ex_blocks:
        return [b.strip() for b in ex_blocks if b.strip()]

    bt_blocks = re.findall(r"(\\begin\{bt\}.*?\\end\{bt\})", tex_text, flags=re.DOTALL)
    if bt_blocks:
        return [b.strip() for b in bt_blocks if b.strip()]

    parts = [p.strip() for p in re.split(r"\n\s*\n+", tex_text) if p.strip()]
    return parts if parts else ([tex_text.strip()] if tex_text.strip() else [])


def import_tex_problems(
    doc: dict[str, Any],
    tex_text: str,
    start_page: int = 0,
    per_page: int = 2,
    title_prefix: str = "Problem",
    frame: str = "boxed",
    color: str = "#650f12",
    size: int = 26,
    start_number: int = 1,
) -> dict[str, Any]:
    """Split a LaTeX source into problem cards across pages."""
    if per_page < 1:
        raise ValueError("per_page must be >= 1")
    blocks = _split_tex_problems(tex_text)
    if not blocks:
        raise ValueError("No problem blocks found in input LaTeX text")

    created: list[dict[str, Any]] = []
    for idx, block in enumerate(blocks):
        target_page = start_page + (idx // per_page)
        while len(doc.get("pages", [])) <= target_page:
            add_page(doc)
        title = f"{title_prefix} {start_number + idx}".strip() if title_prefix else f"{start_number + idx}"
        res = add_problem(
            doc,
            page_index=target_page,
            tex=block,
            title=title,
            frame=frame,
            color=color,
            size=size,
        )
        created.append(res)

    return {
        "imported": len(created),
        "start_page": start_page,
        "end_page": start_page + ((len(blocks) - 1) // per_page),
        "items": created,
    }


def update_problem(
    doc: dict[str, Any],
    page_index: int,
    item_id: str,
    tex: str | None = None,
    title: str | None = None,
    frame: str | None = None,
    color: str | None = None,
    size: int | None = None,
    x: float | None = None,
    y: float | None = None,
    w: float | None = None,
    h: float | None = None,
) -> dict[str, Any]:
    """Update fields of an existing problem item."""
    page = _ensure_page(doc, page_index)
    for it in page["items"]:
        if it.get("id") == item_id and it.get("type") == "problem":
            if tex is not None:
                it["tex"] = tex
            if title is not None:
                it["title"] = title
            if frame is not None:
                it["frame"] = frame
            if color is not None:
                it["color"] = color
            if size is not None:
                it["size"] = int(size)
            if x is not None:
                it["x"] = float(x)
            if y is not None:
                it["y"] = float(y)
            if w is not None:
                it["w"] = float(w)
            if h is not None:
                it["h"] = float(h)
            return {"updated": True, "id": item_id, "page_index": page_index, "title": it.get("title")}
    raise KeyError(f"Problem item not found on page {page_index}: {item_id}")


def _parse_fn_spec(spec: str, idx: int) -> dict[str, Any]:
    """Parse 'expr' or 'expr:#hexcolor' into a NoteRenderer graph function entry."""
    if ":" in spec:
        expr_part, color_part = spec.rsplit(":", 1)
        if re.fullmatch(r"#[0-9a-fA-F]{3,8}", color_part.strip()):
            return {"expr": expr_part.strip(), "color": color_part.strip()}
    return {"expr": spec.strip(), "color": GRAPH_COLORS[idx % len(GRAPH_COLORS)]}


def add_graph(
    doc: dict[str, Any],
    page_index: int,
    fns: list[str | dict[str, Any]],
    x: float | None = None,
    y: float | None = None,
    w: float = 420.0,
    h: float = 320.0,
    xmin: float = -10.0,
    xmax: float = 10.0,
    ymin: float = -10.0,
    ymax: float = 10.0,
    grid: bool = True,
    step_x: float = 2.0,
    step_y: float = 2.0,
    equal: bool = True,
    legend: bool = False,
    points: list[dict[str, Any]] | None = None,
    ineqs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Add an interactive function graph item to the specified page."""
    if xmin >= xmax or ymin >= ymax:
        raise ValueError("Graph bounds must satisfy xmin < xmax and ymin < ymax")
    page = _ensure_page(doc, page_index)
    pos_x = float(x) if x is not None else 120.0
    pos_y = float(y) if y is not None else _next_y(page)

    parsed_fns: list[dict[str, Any]] = []
    for i, fn in enumerate(fns):
        if isinstance(fn, dict):
            parsed_fns.append(
                {
                    "expr": str(fn.get("expr", "")),
                    "color": str(fn.get("color", GRAPH_COLORS[i % len(GRAPH_COLORS)])),
                }
            )
        else:
            parsed_fns.append(_parse_fn_spec(str(fn), i))

    item: dict[str, Any] = {
        "id": new_id("", 12),
        "type": "graph",
        "x": pos_x,
        "y": pos_y,
        "w": float(w),
        "h": float(h),
        "xmin": float(xmin),
        "xmax": float(xmax),
        "ymin": float(ymin),
        "ymax": float(ymax),
        "fns": parsed_fns,
        "grid": bool(grid),
        "stepX": float(step_x),
        "stepY": float(step_y),
        "equal": bool(equal),
        "legend": bool(legend),
        "points": list(points or []),
        "ineqs": list(ineqs or []),
    }
    page["items"].append(item)
    return {
        "id": item["id"],
        "page_index": page_index,
        "x": item["x"],
        "y": item["y"],
        "w": item["w"],
        "h": item["h"],
        "fns": parsed_fns,
    }


def add_image(
    doc: dict[str, Any],
    page_index: int,
    image_path: str | Path,
    x: float = 120.0,
    y: float | None = None,
    w: float | None = None,
    h: float | None = None,
    bg: bool = False,
    fill: bool = False,
) -> dict[str, Any]:
    """Embed a local image file onto a NoteRenderer page."""
    page = _ensure_page(doc, page_index)
    uri, nat_w, nat_h = _encode_image_file(image_path)

    if w is None and h is None:
        max_w = DEFAULT_PAGE_WIDTH if bg else 1000.0
        scale = min(1.0, max_w / max(1, nat_w))
        out_w = float(nat_w) * scale
        out_h = float(nat_h) * scale
    elif w is not None and h is None:
        out_w = float(w)
        out_h = out_w * (nat_h / max(1, nat_w))
    elif h is not None and w is None:
        out_h = float(h)
        out_w = out_h * (nat_w / max(1, nat_h))
    else:
        out_w = float(w)
        out_h = float(h)

    pos_y = float(y) if y is not None else (0.0 if bg else _next_y(page))
    item: dict[str, Any] = {
        "id": new_id("", 12),
        "type": "image",
        "x": float(x),
        "y": pos_y,
        "w": out_w,
        "h": out_h,
        "src": uri,
    }
    if bg:
        item["bg"] = True
    if fill:
        item["fill"] = True

    page["items"].append(item)
    return {
        "id": item["id"],
        "page_index": page_index,
        "x": item["x"],
        "y": item["y"],
        "w": out_w,
        "h": out_h,
        "bg": bg,
    }


def _parse_page_range(spec: str | None, total_pages: int) -> list[int]:
    """Parse 1-based page range like '1-3,5' into 0-based sorted unique indices."""
    if not spec or spec.strip().lower() == "all":
        return list(range(total_pages))
    indices: set[int] = set()
    for part in spec.split(","):
        p = part.strip()
        if not p:
            continue
        if "-" in p:
            a_str, b_str = p.split("-", 1)
            a = max(1, int(a_str))
            b = min(total_pages, int(b_str))
            for k in range(a, b + 1):
                indices.add(k - 1)
        else:
            k = int(p)
            if 1 <= k <= total_pages:
                indices.add(k - 1)
    return sorted(indices)


def import_pdf(
    doc: dict[str, Any],
    pdf_path: str | Path,
    dpi: int = 150,
    page_range: str | None = None,
    append: bool = True,
) -> dict[str, Any]:
    """Import a PDF into doc.pdfs and render pages as background images."""
    import pymupdf  # PyMuPDF (avoid deprecated fitz alias)

    p = Path(pdf_path)
    if not p.is_file():
        raise FileNotFoundError(f"PDF file not found: {p}")

    pdf_bytes = p.read_bytes()
    pdf_id = new_id("", 12)
    pdfs = doc.setdefault("pdfs", {})
    pdfs[pdf_id] = base64.b64encode(pdf_bytes).decode("ascii")

    imported_pages: list[dict[str, Any]] = []
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as pdf_doc:
        selected = _parse_page_range(page_range, len(pdf_doc))
        if not selected:
            raise ValueError(f"No valid PDF pages selected from {p} (total {len(pdf_doc)})")

        zoom = float(dpi) / 72.0
        mat = pymupdf.Matrix(zoom, zoom)

        for idx_in_sel, pdf_pidx in enumerate(selected):
            pdf_page = pdf_doc[pdf_pidx]
            pix = pdf_page.get_pixmap(matrix=mat, alpha=False)
            img_bytes = pix.tobytes("jpeg", jpg_quality=88)
            uri = "data:image/jpeg;base64," + base64.b64encode(img_bytes).decode("ascii")

            scaled_w = DEFAULT_PAGE_WIDTH
            scaled_h = round(DEFAULT_PAGE_WIDTH * (pix.height / max(1, pix.width)), 6)

            if (
                not append
                and idx_in_sel == 0
                and len(doc.get("pages", [])) == 1
                and not doc["pages"][0].get("items")
                and not doc["pages"][0].get("strokes")
            ):
                target_idx = 0
                doc["pages"][0]["height"] = scaled_h
            else:
                res = add_page(doc, height=scaled_h)
                target_idx = res["index"]

            page = _ensure_page(doc, target_idx)
            bg_item = {
                "id": new_id("", 12),
                "type": "image",
                "x": 0,
                "y": 0,
                "w": scaled_w,
                "h": scaled_h,
                "src": uri,
                "bg": True,
                "pdf": {"id": pdf_id, "page": pdf_pidx + 1},
            }
            page["items"].insert(0, bg_item)
            imported_pages.append(
                {
                    "page_index": target_idx,
                    "pdf_page": pdf_pidx + 1,
                    "w": scaled_w,
                    "h": scaled_h,
                    "item_id": bg_item["id"],
                }
            )

    return {
        "pdf_id": pdf_id,
        "source": str(p.name),
        "pages_imported": len(imported_pages),
        "pages": imported_pages,
    }


def list_pdfs(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """List embedded PDFs in a sheet doc."""
    pdfs = doc.get("pdfs") or {}
    out: list[dict[str, Any]] = []
    for pid, b64 in pdfs.items():
        approx_bytes = int(len(b64) * 3 / 4) if isinstance(b64, str) else 0
        out.append({"pdf_id": pid, "approx_bytes": approx_bytes})
    return out


def list_items(
    doc: dict[str, Any],
    page_index: int | None = None,
    item_type: str | None = None,
) -> list[dict[str, Any]]:
    """List items on a single page or across all pages in the sheet."""
    pages = doc.get("pages", [])
    indices = [page_index] if page_index is not None else list(range(len(pages)))
    out: list[dict[str, Any]] = []
    for pidx in indices:
        page = _ensure_page(doc, pidx)
        for it in page.get("items", []):
            t = it.get("type")
            if item_type and t != item_type:
                continue
            summary: dict[str, Any] = {
                "page_index": pidx,
                "id": it.get("id"),
                "type": t,
                "x": it.get("x"),
                "y": it.get("y"),
                "w": it.get("w"),
                "h": it.get("h"),
            }
            if t == "problem":
                summary["title"] = it.get("title", "")
                summary["frame"] = it.get("frame", "")
                summary["tex_preview"] = str(it.get("tex", ""))[:100].replace("\n", " ")
                summary["figs"] = len(it.get("figs") or [])
            elif t == "graph":
                summary["fns"] = it.get("fns", [])
                summary["bounds"] = [it.get("xmin"), it.get("xmax"), it.get("ymin"), it.get("ymax")]
            elif t == "image":
                summary["bg"] = bool(it.get("bg", False))
                summary["pdf"] = it.get("pdf")
            out.append(summary)
    return out


def remove_item(doc: dict[str, Any], page_index: int, item_id: str) -> dict[str, Any]:
    """Remove an item by ID from the given page."""
    page = _ensure_page(doc, page_index)
    items = page["items"]
    for i, it in enumerate(items):
        if it.get("id") == item_id:
            removed = items.pop(i)
            return {"removed": True, "id": item_id, "type": removed.get("type"), "page_index": page_index}
    raise KeyError(f"Item not found on page {page_index}: {item_id}")


def add_stroke(
    doc: dict[str, Any],
    page_index: int,
    pts: list[tuple[float, ...]] | list[float],
    kind: str = "pen",
    color: str = "#000000",
    width: float = 2.75,
    alpha: float | None = None,
    pen: str | None = None,
    smooth: bool | None = None,
) -> dict[str, Any]:
    """Add an ink stroke to a page. Accepts [(x, y), ...] or flat [x, y, p, ...]."""
    page = _ensure_page(doc, page_index)
    flat: list[float] = []
    if pts and isinstance(pts[0], (list, tuple)):
        for pt in pts:  # type: ignore[union-attr]
            x = float(pt[0])
            y = float(pt[1])
            p = float(pt[2]) if len(pt) > 2 else 0.5
            flat.extend([x, y, p])
    else:
        raw_nums = [float(v) for v in pts]  # type: ignore[arg-type]
        if len(raw_nums) % 3 == 0 and len(raw_nums) >= 3:
            flat = raw_nums
        elif len(raw_nums) % 2 == 0 and len(raw_nums) >= 2:
            for i in range(0, len(raw_nums), 2):
                flat.extend([raw_nums[i], raw_nums[i + 1], 0.5])
        else:
            raise ValueError("Stroke points must be (x, y[, p]) pairs/triplets")

    if len(flat) < 3:
        raise ValueError("Stroke requires at least 1 point")

    stroke: dict[str, Any] = {
        "id": new_id("", 12),
        "kind": kind,
        "color": color,
        "width": float(width),
        "pts": flat,
    }
    if alpha is not None:
        stroke["alpha"] = float(alpha)
    if pen is not None:
        stroke["pen"] = pen
    if smooth is not None:
        stroke["smooth"] = bool(smooth)

    page["strokes"].append(stroke)
    return {
        "id": stroke["id"],
        "page_index": page_index,
        "kind": kind,
        "color": color,
        "width": stroke["width"],
        "point_count": len(flat) // 3,
    }


def list_strokes(doc: dict[str, Any], page_index: int) -> list[dict[str, Any]]:
    """Summarize ink strokes on a page."""
    page = _ensure_page(doc, page_index)
    out: list[dict[str, Any]] = []
    for s in page.get("strokes", []):
        out.append(
            {
                "id": s.get("id"),
                "kind": s.get("kind"),
                "color": s.get("color"),
                "width": s.get("width"),
                "point_count": len(s.get("pts") or []) // 3,
            }
        )
    return out


def clear_strokes(doc: dict[str, Any], page_index: int) -> dict[str, Any]:
    """Remove all ink strokes from a page."""
    page = _ensure_page(doc, page_index)
    count = len(page.get("strokes", []))
    page["strokes"] = []
    return {"page_index": page_index, "cleared_strokes": count}
