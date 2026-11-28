"""Export and visual preview rendering for NoteRenderer notebooks."""

from __future__ import annotations

import base64
import copy
import io
import json
import math
import re
import textwrap
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cli_anything.noterenderer.core.geometry import resolve_point_xy
from cli_anything.noterenderer.core.notebook import _ensure_page
from cli_anything.noterenderer.core.schema import DEFAULT_PAGE_HEIGHT, DEFAULT_PAGE_WIDTH


def _strip_media_in_doc(doc: dict[str, Any]) -> None:
    if isinstance(doc.get("pdfs"), dict):
        doc["pdfs"] = {k: f"<base64 len={len(v)}>" for k, v in doc["pdfs"].items()}
    for p in doc.get("pages", []):
        for it in p.get("items", []):
            if isinstance(it.get("src"), str) and it["src"].startswith("data:"):
                it["src"] = f"<data-uri len={len(it['src'])}>"
            if isinstance(it.get("figs"), list):
                for fg in it["figs"]:
                    if isinstance(fg, dict) and isinstance(fg.get("src"), str):
                        fg["src"] = f"<data-uri len={len(fg['src'])}>"
    for sh in doc.get("sheets") or []:
        if isinstance(sh, dict) and isinstance(sh.get("doc"), dict):
            _strip_media_in_doc(sh["doc"])


def export_json(
    data: dict[str, Any],
    out_path: str | Path | None = None,
    strip_media: bool = False,
) -> dict[str, Any]:
    """Export the notebook envelope as formatted JSON."""
    payload = copy.deepcopy(data) if strip_media else data
    if strip_media and isinstance(payload.get("doc"), dict):
        _strip_media_in_doc(payload["doc"])

    if out_path is not None:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"exported": True, "path": str(p.resolve()), "strip_media": strip_media}
    return payload


def export_problems(
    data: dict[str, Any],
    out_path: str | Path,
    fmt: str = "tex",
    extract_figs_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Export all problem items across sheets and pages into a .tex or .md file."""
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    figs_dir = Path(extract_figs_dir) if extract_figs_dir else None
    if figs_dir:
        figs_dir.mkdir(parents=True, exist_ok=True)

    docs: list[tuple[str, dict[str, Any]]] = [(data["doc"].get("sheetName", "Sheet 1"), data["doc"])]
    for sh in data["doc"].get("sheets") or []:
        if isinstance(sh, dict) and isinstance(sh.get("doc"), dict):
            docs.append((sh.get("name", "Sheet"), sh["doc"]))

    chunks: list[str] = []
    problem_count = 0
    fig_count = 0

    for sheet_name, sdoc in docs:
        for p_idx, page in enumerate(sdoc.get("pages", [])):
            for it in page.get("items", []):
                if it.get("type") != "problem":
                    continue
                problem_count += 1
                title = it.get("title") or f"Problem {problem_count}"
                tex = str(it.get("tex", "")).strip()
                fig_links: list[str] = []
                if figs_dir:
                    for fi, fg in enumerate(it.get("figs") or []):
                        src = str(fg.get("src", ""))
                        if src.startswith("data:image/") and ";base64," in src:
                            header, b64 = src.split(";base64,", 1)
                            ext = "jpg" if "jpeg" in header else "png"
                            fname = f"{it.get('id', 'prob')}_fig{fi + 1}.{ext}"
                            (figs_dir / fname).write_bytes(base64.b64decode(b64))
                            fig_count += 1
                            fig_links.append(fname)

                if fmt.lower() == "md":
                    header_line = f"## {title} ({sheet_name} - Page {p_idx + 1})"
                    body = f"```latex\n{tex}\n```"
                    if fig_links:
                        body += "\nFigures: " + ", ".join(fig_links)
                    chunks.append(f"{header_line}\n\n{body}\n")
                else:
                    header_line = f"% === {title} | {sheet_name} | Page {p_idx + 1} ==="
                    extra = f"\n% Figures: {', '.join(fig_links)}" if fig_links else ""
                    chunks.append(f"{header_line}{extra}\n{tex}\n")

    p.write_text("\n".join(chunks), encoding="utf-8")
    return {
        "exported": True,
        "path": str(p.resolve()),
        "format": fmt,
        "problems": problem_count,
        "figures": fig_count,
    }


def export_assets(data: dict[str, Any], out_dir: str | Path) -> dict[str, Any]:
    """Extract all embedded PDFs and non-background images/figures to disk."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    docs: list[tuple[str, dict[str, Any]]] = [("sheet0", data["doc"])]
    for i, sh in enumerate(data["doc"].get("sheets") or [], start=1):
        if isinstance(sh, dict) and isinstance(sh.get("doc"), dict):
            docs.append((f"sheet{i}", sh["doc"]))

    written_pdfs: list[str] = []
    written_images: list[str] = []

    for slug, sdoc in docs:
        for pid, b64 in (sdoc.get("pdfs") or {}).items():
            pdf_file = out / f"{slug}_{pid}.pdf"
            pdf_file.write_bytes(base64.b64decode(b64))
            written_pdfs.append(str(pdf_file.resolve()))

        for p_idx, page in enumerate(sdoc.get("pages", [])):
            for it in page.get("items", []):
                if it.get("type") == "image" and not it.get("bg"):
                    src = str(it.get("src", ""))
                    if src.startswith("data:image/") and ";base64," in src:
                        header, b64 = src.split(";base64,", 1)
                        ext = "jpg" if "jpeg" in header else "png"
                        img_file = out / f"{slug}_p{p_idx}_{it.get('id', 'img')}.{ext}"
                        img_file.write_bytes(base64.b64decode(b64))
                        written_images.append(str(img_file.resolve()))
                elif it.get("type") == "problem":
                    for fi, fg in enumerate(it.get("figs") or []):
                        src = str(fg.get("src", ""))
                        if src.startswith("data:image/") and ";base64," in src:
                            header, b64 = src.split(";base64,", 1)
                            ext = "jpg" if "jpeg" in header else "png"
                            img_file = out / f"{slug}_p{p_idx}_{it.get('id', 'prob')}_fig{fi}.{ext}"
                            img_file.write_bytes(base64.b64decode(b64))
                            written_images.append(str(img_file.resolve()))

    return {
        "out_dir": str(out.resolve()),
        "pdfs": written_pdfs,
        "images": written_images,
    }


def _decode_data_uri_image(src: str) -> Image.Image | None:
    if not src.startswith("data:image/") or ";base64," not in src:
        return None
    _, b64 = src.split(";base64,", 1)
    raw = base64.b64decode(b64)
    return Image.open(io.BytesIO(raw)).convert("RGBA")


def _prepare_math_expr(expr: str) -> str:
    """Normalize human math syntax like 'x^2-2x-3' or '-1/2 X +2' into Python/numpy syntax."""
    s = expr.strip()
    s = re.sub(r"\bX\b", "x", s)
    s = s.replace("^", "**")
    # Insert implicit multiplication: 2x -> 2*x, 2(x) -> 2*(x), )x -> )*x, x( -> x*(
    s = re.sub(r"(\d)\s*([a-zA-Z(])", r"\1*\2", s)
    s = re.sub(r"(\))\s*([a-zA-Z0-9(])", r"\1*\2", s)
    return s


def _eval_math_expr(expr: str, xs: np.ndarray) -> np.ndarray | None:
    prepared = _prepare_math_expr(expr)
    safe_ns: dict[str, Any] = {
        "__builtins__": {},
        "x": xs,
        "np": np,
        "sin": np.sin,
        "cos": np.cos,
        "tan": np.tan,
        "arcsin": np.arcsin,
        "arccos": np.arccos,
        "arctan": np.arctan,
        "sqrt": np.sqrt,
        "abs": np.abs,
        "exp": np.exp,
        "log": np.log,
        "ln": np.log,
        "log10": np.log10,
        "pi": math.pi,
        "e": math.e,
    }
    try:
        with np.errstate(all="ignore"):
            ys = eval(prepared, safe_ns, {})
        arr = np.asarray(ys, dtype=float)
        if arr.ndim == 0:
            arr = np.full_like(xs, float(arr), dtype=float)
        arr[~np.isfinite(arr)] = np.nan
        return arr
    except Exception:
        return None


def _render_graph_item(item: dict[str, Any], target_w: int, target_h: int) -> Image.Image:
    dpi = 100
    fig = plt.figure(figsize=(max(1.0, target_w / dpi), max(1.0, target_h / dpi)), dpi=dpi)
    ax = fig.add_subplot(111)
    xmin = float(item.get("xmin", -10))
    xmax = float(item.get("xmax", 10))
    ymin = float(item.get("ymin", -10))
    ymax = float(item.get("ymax", 10))
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    if item.get("equal"):
        ax.set_aspect("equal", adjustable="box")
    if item.get("grid", True):
        ax.grid(True, linestyle=":", linewidth=0.6, alpha=0.6)
    ax.axhline(0, color="#333333", linewidth=1.0)
    ax.axvline(0, color="#333333", linewidth=1.0)

    xs = np.linspace(xmin, xmax, 500)
    for fn in item.get("fns", []):
        expr = str(fn.get("expr", ""))
        color = str(fn.get("color", "#d32f2f"))
        ys = _eval_math_expr(expr, xs)
        if ys is not None:
            ax.plot(xs, ys, color=color, linewidth=2.0, label=expr)

    if item.get("legend") and item.get("fns"):
        ax.legend(fontsize=8, loc="upper right")

    buf = io.BytesIO()
    fig.tight_layout(pad=0.3)
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGBA").resize((target_w, target_h), Image.Resampling.LANCZOS)


def _draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    p1: tuple[float, float],
    p2: tuple[float, float],
    fill: str,
    width: int,
    dash_len: float = 10.0,
    gap_len: float = 7.0,
) -> None:
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    if dist < 1e-3:
        return
    ux = dx / dist
    uy = dy / dist
    pos = 0.0
    step = dash_len + gap_len
    while pos < dist:
        end = min(dist, pos + dash_len)
        draw.line(
            [(p1[0] + ux * pos, p1[1] + uy * pos), (p1[0] + ux * end, p1[1] + uy * end)],
            fill=fill,
            width=width,
        )
        pos += step


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\times.ttf",
    ):
        if Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def render_page_preview(
    doc: dict[str, Any],
    page_index: int,
    out_png: str | Path,
    scale: float = 1.0,
) -> dict[str, Any]:
    """Render a NoteRenderer page to a PNG preview image."""
    page = _ensure_page(doc, page_index)
    w_px = max(100, int(round(DEFAULT_PAGE_WIDTH * scale)))
    raw_h = float(page.get("height") or DEFAULT_PAGE_HEIGHT)
    h_px = max(100, int(round(raw_h * scale)))

    bg_color = doc.get("paperColor") or "#ffffff"
    canvas = Image.new("RGBA", (w_px, h_px), bg_color)
    draw = ImageDraw.Draw(canvas)

    # Paper pattern
    paper = doc.get("paper", "grid")
    spacing = max(8, int(round(float(doc.get("spacing", 28)) * scale)))
    line_col = "#e6ebf0"
    if paper == "grid":
        for gx in range(0, w_px, spacing):
            draw.line([(gx, 0), (gx, h_px)], fill=line_col, width=1)
        for gy in range(0, h_px, spacing):
            draw.line([(0, gy), (w_px, gy)], fill=line_col, width=1)
    elif paper in ("lined", "cornell"):
        for gy in range(spacing, h_px, spacing):
            draw.line([(0, gy), (w_px, gy)], fill=line_col, width=1)
        if paper == "cornell":
            draw.line([(int(220 * scale), 0), (int(220 * scale), h_px)], fill="#e8b4b8", width=2)
    elif paper == "dotted":
        r = max(1, int(round(float(doc.get("dotSize", 3)) * 0.4 * scale)))
        for gx in range(spacing, w_px, spacing):
            for gy in range(spacing, h_px, spacing):
                draw.ellipse([gx - r, gy - r, gx + r, gy + r], fill="#c8d0d8")

    # Sort items so bg images render first
    items = sorted(page.get("items", []), key=lambda it: 0 if it.get("bg") else 1)
    title_font = _load_font(max(12, int(round(20 * scale))))
    body_font = _load_font(max(10, int(round(16 * scale))))

    for it in items:
        t = it.get("type")
        ix = int(round(float(it.get("x", 0)) * scale))
        iy = int(round(float(it.get("y", 0)) * scale))
        iw = max(10, int(round(float(it.get("w", 200)) * scale)))
        ih = max(10, int(round(float(it.get("h", 200)) * scale)))

        if t == "image":
            img = _decode_data_uri_image(str(it.get("src", "")))
            if img is not None:
                resized = img.resize((iw, ih), Image.Resampling.LANCZOS)
                canvas.alpha_composite(resized, (ix, iy))
        elif t == "graph":
            gimg = _render_graph_item(it, iw, ih)
            canvas.alpha_composite(gimg, (ix, iy))
            draw.rectangle([ix, iy, ix + iw, iy + ih], outline="#90a4ae", width=1)
        elif t == "problem":
            outline = str(it.get("color") or "#650f12")
            draw.rounded_rectangle(
                [ix, iy, ix + iw, iy + ih],
                radius=max(4, int(round(8 * scale))),
                fill=(255, 252, 248, 240),
                outline=outline,
                width=max(1, int(round(2 * scale))),
            )
            title = str(it.get("title") or "")
            cursor_y = iy + int(round(12 * scale))
            if title:
                draw.text((ix + int(round(16 * scale)), cursor_y), title, fill=outline, font=title_font)
                cursor_y += int(round(32 * scale))
            tex_lines = str(it.get("tex", "")).splitlines()
            wrapped_lines: list[str] = []
            for raw_line in tex_lines:
                if not raw_line.strip():
                    wrapped_lines.append("")
                else:
                    wrapped_lines.extend(textwrap.wrap(raw_line, width=82) or [""])
            for line in wrapped_lines[:20]:
                if cursor_y > iy + ih - int(round(22 * scale)):
                    break
                draw.text((ix + int(round(16 * scale)), cursor_y), line, fill="#222222", font=body_font)
                cursor_y += int(round(22 * scale))

    # Dynamic geometry
    geo = page.get("geo") or {}
    pts_dict = geo.get("points") or {}
    for sh in geo.get("shapes") or []:
        kind = sh.get("kind")
        scol = str(sh.get("color") or "#000000")
        sw = max(1, int(round(float(sh.get("width", 2.2)) * scale)))
        pt_ids = sh.get("pts") or []
        if kind == "segment" and len(pt_ids) >= 2:
            p1 = resolve_point_xy(pts_dict, pt_ids[0])
            p2 = resolve_point_xy(pts_dict, pt_ids[1])
            if p1 and p2:
                sp1 = (p1[0] * scale, p1[1] * scale)
                sp2 = (p2[0] * scale, p2[1] * scale)
                if sh.get("dashed"):
                    _draw_dashed_line(draw, sp1, sp2, fill=scol, width=sw, dash_len=10.0 * scale, gap_len=7.0 * scale)
                else:
                    draw.line([sp1, sp2], fill=scol, width=sw)
        elif kind == "circle" and len(pt_ids) >= 2:
            c = resolve_point_xy(pts_dict, pt_ids[0])
            r_pt = resolve_point_xy(pts_dict, pt_ids[1])
            if c and r_pt:
                rad = math.hypot(r_pt[0] - c[0], r_pt[1] - c[1]) * scale
                cx, cy = c[0] * scale, c[1] * scale
                if sh.get("dashed"):
                    steps = 72
                    for i in range(0, steps, 2):
                        a0 = 2.0 * math.pi * (i / steps)
                        a1 = 2.0 * math.pi * ((i + 1) / steps)
                        draw.line(
                            [(cx + rad * math.cos(a0), cy + rad * math.sin(a0)),
                             (cx + rad * math.cos(a1), cy + rad * math.sin(a1))],
                            fill=scol,
                            width=sw,
                        )
                else:
                    draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=scol, width=sw)
        elif kind == "cap" and len(pt_ids) >= 3:
            o = resolve_point_xy(pts_dict, pt_ids[0])
            r_pt = resolve_point_xy(pts_dict, pt_ids[1])
            t_pt = resolve_point_xy(pts_dict, pt_ids[2])
            if o and r_pt and t_pt:
                rx = math.hypot(r_pt[0] - o[0], r_pt[1] - o[1]) * scale
                h_cap = math.hypot(t_pt[0] - o[0], t_pt[1] - o[1]) * scale
                cx, cy = o[0] * scale, o[1] * scale
                ry_base = max(4.0, rx * 0.3)
                # Base ellipse: solid front half, dashed back half
                front_pts = [
                    (cx + rx * math.cos(math.pi * s / 24), cy + ry_base * math.sin(math.pi * s / 24))
                    for s in range(25)
                ]
                draw.line(front_pts, fill=scol, width=sw)
                for s in range(0, 24, 2):
                    a0 = math.pi + math.pi * (s / 24)
                    a1 = math.pi + math.pi * ((s + 1) / 24)
                    draw.line(
                        [(cx + rx * math.cos(a0), cy + ry_base * math.sin(a0)),
                         (cx + rx * math.cos(a1), cy + ry_base * math.sin(a1))],
                        fill=scol,
                        width=max(1, sw - 1),
                    )
                # Dome arch from (-rx, 0) through (0, -h_cap) to (+rx, 0)
                if rx > 1e-3 and h_cap > 1e-3:
                    dome_pts = [
                        (
                            cx + rx * math.cos(math.pi - math.pi * s / 32),
                            cy - h_cap * math.sin(math.pi * s / 32),
                        )
                        for s in range(33)
                    ]
                    draw.line(dome_pts, fill=scol, width=sw)

    for pid, pt in pts_dict.items():
        if not pt.get("show", True):
            continue
        xy = resolve_point_xy(pts_dict, pid)
        if xy:
            px, py = xy[0] * scale, xy[1] * scale
            r = max(3, int(round(4 * scale)))
            draw.ellipse([px - r, py - r, px + r, py + r], fill="#1565c0", outline="#ffffff", width=1)
            lbl = pt.get("label") or ""
            if lbl:
                draw.text((px + r + 3, py - r - 6), lbl, fill="#111111", font=body_font)

    # Ink strokes
    for s in page.get("strokes", []):
        flat = s.get("pts") or []
        coords = [(flat[i] * scale, flat[i + 1] * scale) for i in range(0, len(flat) - 2, 3)]
        if not coords:
            continue
        scol = str(s.get("color") or "#000000")
        sw = max(1, int(round(float(s.get("width", 2.75)) * scale)))
        if len(coords) == 1:
            x0, y0 = coords[0]
            rad = max(1, sw / 2)
            draw.ellipse([x0 - rad, y0 - rad, x0 + rad, y0 + rad], fill=scol)
        else:
            draw.line(coords, fill=scol, width=sw, joint="curve")

    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out, format="PNG")
    return {
        "rendered": True,
        "path": str(out.resolve()),
        "page_index": page_index,
        "width": w_px,
        "height": h_px,
        "size_bytes": out.stat().st_size,
    }
