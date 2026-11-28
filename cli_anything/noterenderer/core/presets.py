"""Quick-draw shape presets matching NoteRenderer's toolbar tools."""

from __future__ import annotations

import math
from typing import Any

from cli_anything.noterenderer.core import geometry as geo_mod
from cli_anything.noterenderer.core.schema import new_id


PRESET_CATALOG: dict[str, dict[str, Any]] = {
    # ── LINES (4) ───────────────────────────────────────────────────────
    "segment": {
        "name": "Line Segment",
        "category": "lines",
        "mode": "native_dynamic",
        "default_labels": ["A", "B"],
        "description": "Line segment connecting two points A and B",
    },
    "vector": {
        "name": "Vector",
        "category": "lines",
        "mode": "hybrid_curve",
        "default_labels": ["A", "B"],
        "description": "Directed vector with arrowhead from A to B",
    },
    "line": {
        "name": "Line",
        "category": "lines",
        "mode": "native_dynamic",
        "default_labels": ["A", "B"],
        "description": "Infinite line passing through two points A and B",
    },
    "ray": {
        "name": "Ray",
        "category": "lines",
        "mode": "native_dynamic",
        "default_labels": ["A", "B"],
        "description": "Ray starting at A and passing through B",
    },
    # ── PLANE GEOMETRY (19) ─────────────────────────────────────────────
    "triangle": {
        "name": "Triangle",
        "category": "plane",
        "mode": "native_composite",
        "default_labels": ["A", "B", "C"],
        "description": "Scalene triangle ABC",
    },
    "right-triangle": {
        "name": "Right Triangle",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C"],
        "description": "Right triangle at A with dynamic right-angle marker",
    },
    "isosceles-triangle": {
        "name": "Isosceles Triangle",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C"],
        "description": "Isosceles triangle with apex at C",
    },
    "equilateral-triangle": {
        "name": "Equilateral Triangle",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C"],
        "description": "Equilateral triangle ABC",
    },
    "triangle-altitude": {
        "name": "Triangle with Altitude",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "H"],
        "description": "Triangle ABC with altitude CH and right-angle marker at H",
    },
    "square": {
        "name": "Square",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "D"],
        "description": "Square ABCD constructed dynamically with perpendicular vectors",
    },
    "rectangle": {
        "name": "Rectangle",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "D"],
        "description": "Rectangle ABCD constructed dynamically with perpendicular vectors",
    },
    "parallelogram": {
        "name": "Parallelogram",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "D"],
        "description": "Parallelogram ABCD with vertex D derived dynamically",
    },
    "rhombus": {
        "name": "Rhombus",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "D"],
        "description": "Symmetric rhombus ABCD with four equal sides",
    },
    "trapezoid": {
        "name": "Trapezoid",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "D"],
        "description": "Trapezoid ABCD with parallel bases AB and CD",
    },
    "regular-polygon": {
        "name": "Regular Polygon",
        "category": "plane",
        "mode": "native_composite",
        "default_labels": ["A", "B", "C", "D", "E"],
        "description": "Regular n-sided polygon (default 5; customize with --sides)",
    },
    "circle": {
        "name": "Circle",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["O", "R"],
        "description": "Circle centered at O passing through radius point R",
    },
    "arc": {
        "name": "Circular Arc",
        "category": "plane",
        "mode": "hybrid_curve",
        "default_labels": ["O", "A", "B"],
        "description": "Circular arc centered at O from A to B",
    },
    "semicircle": {
        "name": "Semicircle",
        "category": "plane",
        "mode": "hybrid_curve",
        "default_labels": ["O", "A", "B"],
        "description": "Semicircle with diameter AB and center O",
    },
    "sector": {
        "name": "Circular Sector",
        "category": "plane",
        "mode": "hybrid_curve",
        "default_labels": ["O", "A", "B"],
        "description": "Circular sector OAB",
    },
    "ellipse": {
        "name": "Ellipse",
        "category": "plane",
        "mode": "hybrid_curve",
        "default_labels": ["O", "A", "B"],
        "description": "Ellipse centered at O with semi-axes OA and OB",
    },
    "hyperbola": {
        "name": "Hyperbola",
        "category": "plane",
        "mode": "hybrid_curve",
        "default_labels": ["O"],
        "description": "Two-branch hyperbola centered at O",
    },
    "parabola": {
        "name": "Parabola",
        "category": "plane",
        "mode": "hybrid_curve",
        "default_labels": ["I"],
        "description": "Parabola with vertex I",
    },
    "annulus": {
        "name": "Annulus",
        "category": "plane",
        "mode": "native_dynamic",
        "default_labels": ["O", "R1", "R2"],
        "description": "Two concentric circles forming an annulus",
    },
    # ── SOLID GEOMETRY (22) ─────────────────────────────────────────────
    "pyramid-parallelogram": {
        "name": "Parallelogram-Base Pyramid",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["S", "A", "B", "C", "D"],
        "description": "Pyramid S.ABCD with parallelogram base and dashed hidden edges",
    },
    "pyramid-parallelogram-sa": {
        "name": "Parallelogram-Base Pyramid (SA ⊥ Base)",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["S", "A", "B", "C", "D"],
        "description": "Pyramid S.ABCD with parallelogram base and SA perpendicular to base",
    },
    "pyramid-quad": {
        "name": "Quadrilateral Pyramid",
        "category": "solid",
        "mode": "native_composite",
        "default_labels": ["S", "A", "B", "C", "D"],
        "description": "Pyramid S.ABCD with convex quadrilateral base",
    },
    "pyramid-trapezoid": {
        "name": "Trapezoid-Base Pyramid",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["S", "A", "B", "C", "D"],
        "description": "Pyramid S.ABCD with trapezoid base (AB // CD)",
    },
    "pyramid-tri": {
        "name": "Triangular Pyramid (Tetrahedron)",
        "category": "solid",
        "mode": "native_composite",
        "default_labels": ["S", "A", "B", "C"],
        "description": "Triangular pyramid (tetrahedron) S.ABC",
    },
    "pyramid-tri-sa": {
        "name": "Triangular Pyramid (SA ⊥ Base)",
        "category": "solid",
        "mode": "native_composite",
        "default_labels": ["S", "A", "B", "C"],
        "description": "Triangular pyramid S.ABC with SA perpendicular to base",
    },
    "box": {
        "name": "Rectangular Box",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "description": "Rectangular cuboid ABCD.A'B'C'D'",
    },
    "cube": {
        "name": "Cube",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "description": "Cube ABCD.A'B'C'D'",
    },
    "prism-tri": {
        "name": "Right Triangular Prism",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "A'", "B'", "C'"],
        "description": "Right triangular prism ABC.A'B'C'",
    },
    "prism-oblique": {
        "name": "Oblique Triangular Prism",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "A'", "B'", "C'"],
        "description": "Oblique triangular prism ABC.A'B'C'",
    },
    "parallelepiped": {
        "name": "Parallelepiped",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "description": "Oblique parallelepiped ABCD.A'B'C'D'",
    },
    "octahedron": {
        "name": "Regular Octahedron",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["S", "S'", "A", "B", "C", "D"],
        "description": "Regular octahedron S.ABCD.S'",
    },
    "frustum-pyramid": {
        "name": "Frustum of Pyramid",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "description": "Quadrilateral pyramid frustum ABCD.A'B'C'D'",
    },
    "cone": {
        "name": "Cone",
        "category": "solid",
        "mode": "hybrid_curve",
        "default_labels": ["S", "O", "R"],
        "description": "Right circular cone with apex S, base center O, and radius OR",
    },
    "cylinder": {
        "name": "Cylinder",
        "category": "solid",
        "mode": "hybrid_curve",
        "default_labels": ["O", "O'", "R"],
        "description": "Right circular cylinder with axis OO' and radius OR",
    },
    "sphere": {
        "name": "Sphere",
        "category": "solid",
        "mode": "hybrid_curve",
        "default_labels": ["O", "R"],
        "description": "Sphere centered at O with radius R and equator curve",
    },
    "frustum-cone": {
        "name": "Frustum of Cone",
        "category": "solid",
        "mode": "hybrid_curve",
        "default_labels": ["O", "O'", "R", "R'"],
        "description": "Conical frustum with base centers O and O'",
    },
    "frustum-cylinder": {
        "name": "Truncated Cylinder",
        "category": "solid",
        "mode": "hybrid_curve",
        "default_labels": ["O", "O'", "R"],
        "description": "Truncated cylinder with circular bottom base and tilted top ellipse",
    },
    "wedge-1": {
        "name": "Wedge (Type 1)",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "A'", "B'", "C'"],
        "description": "Horizontal triangular prism wedge",
    },
    "wedge-2": {
        "name": "Wedge (Type 2)",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["A", "B", "C", "A'", "B'", "C'"],
        "description": "Vertical right-angled wedge",
    },
    "spherical-cap": {
        "name": "Spherical Cap",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["O", "R", "T"],
        "description": "Native NoteRenderer spherical cap (kind: cap)",
    },
    "plane": {
        "name": "Plane",
        "category": "solid",
        "mode": "native_dynamic",
        "default_labels": ["P"],
        "description": "Parallelogram representing plane (P)",
    },
}


def normalize_preset_name(name: str) -> str:
    key = name.strip().lower().replace("_", "-")
    if key not in PRESET_CATALOG:
        raise ValueError(f"Unknown preset {name!r}. Run 'geo preset-list' to inspect all 45 presets.")
    return key


def list_presets(category: str | None = None) -> list[dict[str, Any]]:
    """Return metadata for quick-draw presets, optionally filtered by category."""
    cat = category.strip().lower() if category else None
    if cat and cat not in ("lines", "plane", "solid"):
        raise ValueError("Category must be one of: lines, plane, solid")
    rows: list[dict[str, Any]] = []
    for slug, info in PRESET_CATALOG.items():
        if cat and info["category"] != cat:
            continue
        rows.append({"preset": slug, **info})
    return rows


def _ellipse_arc_pts(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    a_start: float,
    a_end: float,
    steps: int = 40,
    tilt_rad: float = 0.0,
) -> list[tuple[float, float]]:
    cos_t = math.cos(tilt_rad)
    sin_t = math.sin(tilt_rad)
    pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        ang = a_start + (a_end - a_start) * (i / steps)
        lx = rx * math.cos(ang)
        ly = ry * math.sin(ang)
        pts.append((cx + lx * cos_t - ly * sin_t, cy + lx * sin_t + ly * cos_t))
    return pts


def draw_preset(
    doc: dict[str, Any],
    page_index: int,
    preset: str,
    x: float = 320.0,
    y: float = 540.0,
    w: float = 420.0,
    h: float = 340.0,
    sides: int = 5,
    ratio: float | None = None,
    labels: list[str] | None = None,
    color: str = "#000000",
    width: float = 2.2,
    dashed: bool = False,
    group: str | None = None,
) -> dict[str, Any]:
    """Draw a quick-draw toolbar shape preset onto a NoteRenderer page."""
    key = normalize_preset_name(preset)
    meta = PRESET_CATALOG[key]
    grp = group or new_id("g", 10)

    pts_map: dict[str, dict[str, Any]] = {}
    visible_order: list[str] = []
    shape_count = 0
    stroke_count = 0

    def _lbl(idx: int, default: str) -> str:
        if labels and idx < len(labels) and labels[idx]:
            return labels[idx]
        return default

    def _pt(slot: str, px: float, py: float, default_lbl: str = "", show: bool = True) -> str:
        lbl = _lbl(len(visible_order), default_lbl) if show else default_lbl
        res = geo_mod.add_free_point(doc, page_index, px, py, label=lbl, show=show, group=grp)
        pts_map[slot] = res
        if show:
            visible_order.append(slot)
        return res["id"]

    def _vec(
        slot: str,
        o_slot: str,
        a_slot: str,
        b_slot: str,
        k: float = 1.0,
        perp: bool = False,
        default_lbl: str = "",
        show: bool = True,
    ) -> str:
        lbl = _lbl(len(visible_order), default_lbl) if show else default_lbl
        res = geo_mod.add_vec_point(
            doc,
            page_index,
            pts_map[o_slot]["id"],
            pts_map[a_slot]["id"],
            pts_map[b_slot]["id"],
            k=k,
            perp=perp,
            label=lbl,
            show=show,
            group=grp,
        )
        pts_map[slot] = res
        if show:
            visible_order.append(slot)
        return res["id"]

    def _seg(s1: str, s2: str, is_dashed: bool | None = None, col: str | None = None, sw: float | None = None) -> None:
        nonlocal shape_count
        geo_mod.add_segment(
            doc,
            page_index,
            pts_map[s1]["id"],
            pts_map[s2]["id"],
            color=col or color,
            width=sw if sw is not None else width,
            dashed=dashed if is_dashed is None else is_dashed,
            group=grp,
        )
        shape_count += 1

    def _circle(c_slot: str, r_slot: str, is_dashed: bool | None = None) -> None:
        nonlocal shape_count
        geo_mod.add_circle(
            doc,
            page_index,
            pts_map[c_slot]["id"],
            pts_map[r_slot]["id"],
            color=color,
            width=width,
            dashed=dashed if is_dashed is None else is_dashed,
            group=grp,
        )
        shape_count += 1

    def _stroke(coords: list[tuple[float, float]], is_dashed: bool = False, sw: float | None = None) -> None:
        nonlocal stroke_count
        sids = geo_mod.add_polyline_stroke(
            doc,
            page_index,
            coords,
            color=color,
            width=sw if sw is not None else width,
            dashed=is_dashed,
        )
        stroke_count += len(sids)

    cx = x + w / 2.0
    cy = y + h / 2.0

    # ── ĐƯỜNG ───────────────────────────────────────────────────────────
    if key == "segment":
        _pt("A", x, cy, "A")
        _pt("B", x + w, cy, "B")
        _seg("A", "B")

    elif key == "vector":
        _pt("A", x, cy, "A")
        _pt("B", x + w, cy, "B")
        _seg("A", "B")
        tip = min(18.0, w * 0.12)
        _pt("w1", x + w - tip, cy - tip * 0.45, "", show=False)
        _pt("w2", x + w - tip, cy + tip * 0.45, "", show=False)
        _seg("B", "w1")
        _seg("B", "w2")

    elif key == "line":
        _pt("A", x + w * 0.25, cy, "A")
        _pt("B", x + w * 0.75, cy, "B")
        _vec("E1", "A", "A", "B", k=-0.5, show=False)
        _vec("E2", "A", "A", "B", k=1.5, show=False)
        _seg("E1", "E2")

    elif key == "ray":
        _pt("A", x + w * 0.15, cy, "A")
        _pt("B", x + w * 0.65, cy, "B")
        _vec("E2", "A", "A", "B", k=1.6, show=False)
        _seg("A", "E2")

    # ── HÌNH PHẲNG ──────────────────────────────────────────────────────
    elif key == "triangle":
        _pt("A", x, y + h, "A")
        _pt("B", x + w, y + h, "B")
        _pt("C", x + w * 0.36, y, "C")
        _seg("A", "B")
        _seg("B", "C")
        _seg("C", "A")

    elif key == "right-triangle":
        r = float(ratio) if ratio is not None else min(0.85, h / max(1.0, w))
        _pt("A", x, y + h, "A")
        _pt("B", x + w, y + h, "B")
        _vec("C", "A", "B", "A", k=r, perp=True, default_lbl="C")
        _seg("A", "B")
        _seg("B", "C")
        _seg("C", "A")
        geo_mod.add_right_angle(doc, page_index, pts_map["A"]["id"], pts_map["B"]["id"], pts_map["C"]["id"], size=18.0, color=color, group=grp)
        shape_count += 2

    elif key == "isosceles-triangle":
        r = float(ratio) if ratio is not None else max(0.5, h / max(1.0, w))
        _pt("A", x, y + h, "A")
        _pt("B", x + w, y + h, "B")
        _vec("M", "A", "A", "B", k=0.5, show=False)
        _vec("C", "M", "B", "A", k=r, perp=True, default_lbl="C")
        _seg("A", "B")
        _seg("B", "C")
        _seg("C", "A")
        geo_mod.add_tick(doc, page_index, pts_map["C"]["id"], pts_map["A"]["id"], count=1, color=color, group=grp)
        geo_mod.add_tick(doc, page_index, pts_map["C"]["id"], pts_map["B"]["id"], count=1, color=color, group=grp)
        shape_count += 2

    elif key == "equilateral-triangle":
        side = min(w, h / (math.sqrt(3) / 2.0))
        x0 = cx - side / 2.0
        yb = y + h
        _pt("A", x0, yb, "A")
        _pt("B", x0 + side, yb, "B")
        _vec("M", "A", "A", "B", k=0.5, show=False)
        _vec("C", "M", "B", "A", k=math.sqrt(3) / 2.0, perp=True, default_lbl="C")
        _seg("A", "B")
        _seg("B", "C")
        _seg("C", "A")

    elif key == "triangle-altitude":
        _pt("B", x, y + h, "B")
        _pt("C", x + w, y + h, "C")
        _pt("A", x + w * 0.34, y, "A")
        _seg("B", "C")
        _seg("C", "A")
        _seg("A", "B")
        h_lbl = _lbl(3, "H")
        alt = geo_mod.add_altitude(
            doc, page_index, pts_map["A"]["id"], pts_map["B"]["id"], pts_map["C"]["id"],
            foot_label=h_lbl, color=color, width=max(1.8, width * 0.9), dashed=True, right_angle=True, group=grp,
        )
        pts_map["H"] = alt["foot"]
        visible_order.append("H")
        shape_count += 3

    elif key == "square":
        side = min(w, h)
        x0 = cx - side / 2.0
        yb = cy + side / 2.0
        _pt("A", x0, yb, "A")
        _pt("B", x0 + side, yb, "B")
        _vec("C", "B", "B", "A", k=1.0, perp=True, default_lbl="C")
        _vec("D", "A", "B", "A", k=1.0, perp=True, default_lbl="D")
        _seg("A", "B")
        _seg("B", "C")
        _seg("C", "D")
        _seg("D", "A")

    elif key == "rectangle":
        r = float(ratio) if ratio is not None else (h / max(1.0, w))
        _pt("A", x, y + h, "A")
        _pt("B", x + w, y + h, "B")
        _vec("C", "B", "B", "A", k=r, perp=True, default_lbl="C")
        _vec("D", "A", "B", "A", k=r, perp=True, default_lbl="D")
        _seg("A", "B")
        _seg("B", "C")
        _seg("C", "D")
        _seg("D", "A")

    elif key == "parallelogram":
        skew = w * 0.22
        _pt("A", x, y + h, "A")
        _pt("B", x + w - skew, y + h, "B")
        _pt("C", x + w, y, "C")
        _vec("D", "C", "B", "A", k=1.0, default_lbl="D")
        _seg("A", "B")
        _seg("B", "C")
        _seg("C", "D")
        _seg("D", "A")

    elif key == "rhombus":
        _pt("A", cx, y, "A")
        _pt("B", x + w, cy, "B")
        _pt("C", cx, y + h, "C")
        _vec("D", "C", "B", "A", k=1.0, default_lbl="D")
        _seg("A", "B")
        _seg("B", "C")
        _seg("C", "D")
        _seg("D", "A")

    elif key == "trapezoid":
        r = float(ratio) if ratio is not None else 0.54
        _pt("A", x, y + h, "A")
        _pt("B", x + w, y + h, "B")
        _pt("D", x + w * 0.2, y, "D")
        _vec("C", "D", "A", "B", k=r, default_lbl="C")
        _seg("A", "B")
        _seg("B", "C")
        _seg("C", "D")
        _seg("D", "A")

    elif key == "regular-polygon":
        n_sides = max(3, int(sides))
        rad = min(w, h) / 2.0
        slot_names: list[str] = []
        for i in range(n_sides):
            ang = -math.pi / 2.0 + 2.0 * math.pi * (i / n_sides)
            sname = f"P{i}"
            default_lbl = chr(ord("A") + i) if i < 26 else f"P{i + 1}"
            _pt(sname, cx + rad * math.cos(ang), cy + rad * math.sin(ang), default_lbl)
            slot_names.append(sname)
        for i in range(n_sides):
            _seg(slot_names[i], slot_names[(i + 1) % n_sides])

    elif key == "circle":
        rad = min(w, h) / 2.0
        _pt("O", cx, cy, "O")
        _pt("R", cx + rad, cy, "R")
        _circle("O", "R")

    elif key == "arc":
        rad = min(w, h) / 2.0
        a1, a2 = -math.pi * 0.85, -math.pi * 0.15
        _pt("O", cx, cy + rad * 0.35, "O")
        _pt("A", cx + rad * math.cos(a1), cy + rad * 0.35 + rad * math.sin(a1), "A")
        _pt("B", cx + rad * math.cos(a2), cy + rad * 0.35 + rad * math.sin(a2), "B")
        _stroke(_ellipse_arc_pts(cx, cy + rad * 0.35, rad, rad, a1, a2, steps=40), is_dashed=dashed)

    elif key == "semicircle":
        rad = min(w / 2.0, h * 0.85)
        y_base = cy + rad * 0.45
        _pt("O", cx, y_base, "O")
        _pt("A", cx - rad, y_base, "A")
        _pt("B", cx + rad, y_base, "B")
        _seg("A", "B")
        _stroke(_ellipse_arc_pts(cx, y_base, rad, rad, -math.pi, 0.0, steps=48), is_dashed=dashed)

    elif key == "sector":
        rad = min(w, h) * 0.55
        a1, a2 = -math.pi * 0.78, -math.pi * 0.22
        oy = y + h * 0.85
        _pt("O", cx, oy, "O")
        _pt("A", cx + rad * math.cos(a1), oy + rad * math.sin(a1), "A")
        _pt("B", cx + rad * math.cos(a2), oy + rad * math.sin(a2), "B")
        _seg("O", "A")
        _seg("O", "B")
        _stroke(_ellipse_arc_pts(cx, oy, rad, rad, a1, a2, steps=36), is_dashed=dashed)

    elif key == "ellipse":
        rx, ry = w / 2.0, h * 0.35
        _pt("O", cx, cy, "O")
        _pt("A", cx + rx, cy, "A")
        _pt("B", cx, cy - ry, "B")
        _stroke(_ellipse_arc_pts(cx, cy, rx, ry, 0.0, 2.0 * math.pi, steps=64), is_dashed=dashed)

    elif key == "hyperbola":
        _pt("O", cx, cy, "O")
        a = w * 0.16
        b = h * 0.26
        tmax = 1.25
        right_pts = [(cx + a * math.cosh(t), cy - b * math.sinh(t)) for t in [(-tmax + 2 * tmax * i / 36) for i in range(37)]]
        left_pts = [(cx - a * math.cosh(t), cy - b * math.sinh(t)) for t in [(-tmax + 2 * tmax * i / 36) for i in range(37)]]
        _stroke(right_pts, is_dashed=dashed)
        _stroke(left_pts, is_dashed=dashed)

    elif key == "parabola":
        _pt("I", cx, y + h * 0.88, "I")
        half_w = w * 0.42
        pts_p = [
            (cx + half_w * s, (y + h * 0.88) - (h * 0.8) * (s * s))
            for s in [(-1.0 + 2.0 * i / 40) for i in range(41)]
        ]
        _stroke(pts_p, is_dashed=dashed)

    elif key == "annulus":
        r_out = min(w, h) / 2.0
        r_in = r_out * (float(ratio) if ratio is not None else 0.55)
        _pt("O", cx, cy, "O")
        _pt("R1", cx + r_in, cy, "R1")
        _pt("R2", cx + r_out, cy, "R2")
        _circle("O", "R1")
        _circle("O", "R2")

    # ── HÌNH KHÔNG GIAN ─────────────────────────────────────────────────
    elif key in ("pyramid-parallelogram", "pyramid-parallelogram-sa"):
        skew = w * 0.24
        dy_b = h * 0.34
        _pt("A", x + skew, y + h - dy_b, "A")
        _pt("B", x, y + h, "B")
        _pt("C", x + w - skew, y + h, "C")
        _vec("D", "C", "B", "A", k=1.0, default_lbl="D")
        sx = (x + skew) if key == "pyramid-parallelogram-sa" else (x + w * 0.46)
        _pt("S", sx, y, "S")
        for s1, s2 in (("A", "B"), ("A", "D"), ("S", "A")):
            _seg(s1, s2, is_dashed=True)
        for s1, s2 in (("B", "C"), ("C", "D"), ("S", "B"), ("S", "C"), ("S", "D")):
            _seg(s1, s2)
        if key == "pyramid-parallelogram-sa":
            geo_mod.add_right_angle(doc, page_index, pts_map["A"]["id"], pts_map["S"]["id"], pts_map["B"]["id"], size=15.0, color=color, group=grp)
            geo_mod.add_right_angle(doc, page_index, pts_map["A"]["id"], pts_map["S"]["id"], pts_map["D"]["id"], size=15.0, color=color, group=grp)
            shape_count += 4

    elif key == "pyramid-quad":
        _pt("A", x + w * 0.18, y + h * 0.68, "A")
        _pt("B", x + w * 0.06, y + h * 0.92, "B")
        _pt("C", x + w * 0.72, y + h, "C")
        _pt("D", x + w, y + h * 0.72, "D")
        _pt("S", x + w * 0.48, y, "S")
        _seg("A", "D", is_dashed=True)
        for s1, s2 in (("A", "B"), ("B", "C"), ("C", "D"), ("S", "A"), ("S", "B"), ("S", "C"), ("S", "D")):
            _seg(s1, s2)

    elif key == "pyramid-trapezoid":
        _pt("A", x + w * 0.22, y + h * 0.66, "A")
        _pt("B", x + w * 0.72, y + h * 0.66, "B")
        _pt("D", x, y + h, "D")
        _vec("C", "D", "A", "B", k=1.55, default_lbl="C")
        _pt("S", x + w * 0.44, y, "S")
        for s1, s2 in (("A", "B"), ("A", "D"), ("S", "A")):
            _seg(s1, s2, is_dashed=True)
        for s1, s2 in (("B", "C"), ("C", "D"), ("S", "B"), ("S", "C"), ("S", "D")):
            _seg(s1, s2)

    elif key in ("pyramid-tri", "pyramid-tri-sa"):
        _pt("A", x, y + h * 0.76, "A")
        _pt("B", x + w * 0.38, y + h, "B")
        _pt("C", x + w, y + h * 0.72, "C")
        sx = x if key == "pyramid-tri-sa" else (x + w * 0.45)
        _pt("S", sx, y, "S")
        _seg("A", "C", is_dashed=True)
        for s1, s2 in (("A", "B"), ("B", "C"), ("S", "A"), ("S", "B"), ("S", "C")):
            _seg(s1, s2)
        if key == "pyramid-tri-sa":
            geo_mod.add_right_angle(doc, page_index, pts_map["A"]["id"], pts_map["S"]["id"], pts_map["B"]["id"], size=15.0, color=color, group=grp)
            shape_count += 2

    elif key in ("box", "cube"):
        bw, bh = (min(w, h), min(w, h)) if key == "cube" else (w, h)
        x0 = cx - bw / 2.0
        y0 = cy - bh / 2.0
        skew_x = bw * 0.24
        skew_y = bh * 0.22
        top_h = bh * 0.58
        _pt("A", x0 + skew_x, y0 + bh - skew_y, "A")
        _pt("B", x0, y0 + bh, "B")
        _pt("C", x0 + bw - skew_x, y0 + bh, "C")
        _vec("D", "C", "B", "A", k=1.0, default_lbl="D")
        _pt("A'", x0 + skew_x, y0 + bh - skew_y - top_h, "A'")
        _vec("B'", "B", "A", "A'", k=1.0, default_lbl="B'")
        _vec("C'", "C", "A", "A'", k=1.0, default_lbl="C'")
        _vec("D'", "D", "A", "A'", k=1.0, default_lbl="D'")
        for s1, s2 in (("A", "B"), ("A", "D"), ("A", "A'")):
            _seg(s1, s2, is_dashed=True)
        for s1, s2 in (
            ("B", "C"), ("C", "D"),
            ("A'", "B'"), ("B'", "C'"), ("C'", "D'"), ("D'", "A'"),
            ("B", "B'"), ("C", "C'"), ("D", "D'"),
        ):
            _seg(s1, s2)

    elif key in ("prism-tri", "prism-oblique"):
        dx_top = w * 0.16 if key == "prism-oblique" else 0.0
        yb = y + h * 0.78
        yt = y + h * 0.08
        _pt("A", x, yb, "A")
        _pt("B", x + w * 0.42, y + h, "B")
        _pt("C", x + w * 0.84, yb - h * 0.06, "C")
        _pt("A'", x + dx_top, yt, "A'")
        _vec("B'", "B", "A", "A'", k=1.0, default_lbl="B'")
        _vec("C'", "C", "A", "A'", k=1.0, default_lbl="C'")
        _seg("A", "C", is_dashed=True)
        for s1, s2 in (("A", "B"), ("B", "C"), ("A'", "B'"), ("B'", "C'"), ("C'", "A'"), ("A", "A'"), ("B", "B'"), ("C", "C'")):
            _seg(s1, s2)

    elif key == "parallelepiped":
        skew_x = w * 0.20
        skew_y = h * 0.22
        top_dx = w * 0.14
        _pt("A", x + skew_x, y + h - skew_y, "A")
        _pt("B", x, y + h, "B")
        _pt("C", x + w - skew_x - top_dx, y + h, "C")
        _vec("D", "C", "B", "A", k=1.0, default_lbl="D")
        _pt("A'", x + skew_x + top_dx, y, "A'")
        _vec("B'", "B", "A", "A'", k=1.0, default_lbl="B'")
        _vec("C'", "C", "A", "A'", k=1.0, default_lbl="C'")
        _vec("D'", "D", "A", "A'", k=1.0, default_lbl="D'")
        for s1, s2 in (("A", "B"), ("A", "D"), ("A", "A'")):
            _seg(s1, s2, is_dashed=True)
        for s1, s2 in (
            ("B", "C"), ("C", "D"),
            ("A'", "B'"), ("B'", "C'"), ("C'", "D'"), ("D'", "A'"),
            ("B", "B'"), ("C", "C'"), ("D", "D'"),
        ):
            _seg(s1, s2)

    elif key == "octahedron":
        skew = w * 0.24
        dy_e = h * 0.14
        _pt("S", cx, y, "S")
        _pt("S'", cx, y + h, "S'")
        _pt("A", x + skew, cy - dy_e, "A")
        _pt("B", x, cy + dy_e, "B")
        _pt("C", x + w - skew, cy + dy_e, "C")
        _vec("D", "C", "B", "A", k=1.0, default_lbl="D")
        for s1, s2 in (("A", "B"), ("A", "D"), ("S", "A"), ("S'", "A")):
            _seg(s1, s2, is_dashed=True)
        for s1, s2 in (("B", "C"), ("C", "D"), ("S", "B"), ("S", "C"), ("S", "D"), ("S'", "B"), ("S'", "C"), ("S'", "D")):
            _seg(s1, s2)

    elif key == "frustum-pyramid":
        skew = w * 0.22
        sc = float(ratio) if ratio is not None else 0.56
        _pt("A", x + skew, y + h * 0.72, "A")
        _pt("B", x, y + h, "B")
        _pt("C", x + w - skew, y + h, "C")
        _vec("D", "C", "B", "A", k=1.0, default_lbl="D")
        tx0 = cx - (w * sc) / 2.0
        tsk = skew * sc
        _pt("A'", tx0 + tsk, y, "A'")
        _pt("B'", tx0, y + h * 0.22, "B'")
        _pt("C'", tx0 + (w - skew) * sc, y + h * 0.22, "C'")
        _vec("D'", "C'", "B'", "A'", k=1.0, default_lbl="D'")
        for s1, s2 in (("A", "B"), ("A", "D"), ("A", "A'")):
            _seg(s1, s2, is_dashed=True)
        for s1, s2 in (
            ("B", "C"), ("C", "D"),
            ("A'", "B'"), ("B'", "C'"), ("C'", "D'"), ("D'", "A'"),
            ("B", "B'"), ("C", "C'"), ("D", "D'"),
        ):
            _seg(s1, s2)

    elif key == "cone":
        rx = w * 0.40
        ry = h * 0.14
        yb = y + h - ry
        _pt("S", cx, y, "S")
        _pt("O", cx, yb, "O")
        _pt("R", cx + rx, yb, "R")
        _vec("L", "O", "R", "O", k=1.0, show=False)
        _seg("S", "O", is_dashed=True)
        _seg("O", "R", is_dashed=True)
        _seg("S", "L")
        _seg("S", "R")
        _stroke(_ellipse_arc_pts(cx, yb, rx, ry, 0.0, math.pi, steps=36), is_dashed=dashed)
        _stroke(_ellipse_arc_pts(cx, yb, rx, ry, math.pi, 2.0 * math.pi, steps=36), is_dashed=True)

    elif key == "cylinder":
        rx = w * 0.36
        ry = h * 0.12
        yb = y + h - ry
        yt = y + ry
        _pt("O", cx, yb, "O")
        _pt("O'", cx, yt, "O'")
        _pt("R", cx + rx, yb, "R")
        _vec("R'", "O'", "O", "R", k=1.0, show=False)
        _vec("L", "O", "R", "O", k=1.0, show=False)
        _vec("L'", "O'", "R", "O", k=1.0, show=False)
        _seg("O", "O'", is_dashed=True)
        _seg("O", "R", is_dashed=True)
        _seg("L", "L'")
        _seg("R", "R'")
        _stroke(_ellipse_arc_pts(cx, yt, rx, ry, 0.0, 2.0 * math.pi, steps=48), is_dashed=dashed)
        _stroke(_ellipse_arc_pts(cx, yb, rx, ry, 0.0, math.pi, steps=36), is_dashed=dashed)
        _stroke(_ellipse_arc_pts(cx, yb, rx, ry, math.pi, 2.0 * math.pi, steps=36), is_dashed=True)

    elif key == "sphere":
        rad = min(w, h) / 2.0
        _pt("O", cx, cy, "O")
        _pt("R", cx + rad, cy, "R")
        _circle("O", "R")
        _seg("O", "R", is_dashed=True)
        _stroke(_ellipse_arc_pts(cx, cy, rad, rad * 0.30, 0.0, math.pi, steps=36), is_dashed=dashed)
        _stroke(_ellipse_arc_pts(cx, cy, rad, rad * 0.30, math.pi, 2.0 * math.pi, steps=36), is_dashed=True)

    elif key == "frustum-cone":
        rx_b = w * 0.42
        rx_t = rx_b * (float(ratio) if ratio is not None else 0.56)
        ry_b = h * 0.13
        ry_t = ry_b * 0.75
        yb = y + h - ry_b
        yt = y + ry_t
        _pt("O", cx, yb, "O")
        _pt("O'", cx, yt, "O'")
        _pt("R", cx + rx_b, yb, "R")
        _pt("R'", cx + rx_t, yt, "R'")
        _vec("L", "O", "R", "O", k=1.0, show=False)
        _vec("L'", "O'", "R'", "O'", k=1.0, show=False)
        _seg("O", "O'", is_dashed=True)
        _seg("L", "L'")
        _seg("R", "R'")
        _stroke(_ellipse_arc_pts(cx, yt, rx_t, ry_t, 0.0, 2.0 * math.pi, steps=44), is_dashed=dashed)
        _stroke(_ellipse_arc_pts(cx, yb, rx_b, ry_b, 0.0, math.pi, steps=36), is_dashed=dashed)
        _stroke(_ellipse_arc_pts(cx, yb, rx_b, ry_b, math.pi, 2.0 * math.pi, steps=36), is_dashed=True)

    elif key == "frustum-cylinder":
        rx = w * 0.34
        ry = h * 0.11
        yb = y + h - ry
        yt_c = y + h * 0.24
        tilt = -0.30
        _pt("O", cx, yb, "O")
        _pt("O'", cx, yt_c, "O'")
        _pt("R", cx + rx, yb, "R")
        _vec("L", "O", "R", "O", k=1.0, show=False)
        top_pts = _ellipse_arc_pts(cx, yt_c, rx / math.cos(tilt), ry, 0.0, 2.0 * math.pi, steps=48, tilt_rad=tilt)
        # Leftmost and rightmost points on tilted top ellipse correspond to angle pi and 0
        _pt("L'", cx - rx, yt_c - rx * math.tan(tilt), "", show=False)
        _pt("R'", cx + rx, yt_c + rx * math.tan(tilt), "", show=False)
        _seg("O", "O'", is_dashed=True)
        _seg("L", "L'")
        _seg("R", "R'")
        _stroke(top_pts, is_dashed=dashed)
        _stroke(_ellipse_arc_pts(cx, yb, rx, ry, 0.0, math.pi, steps=36), is_dashed=dashed)
        _stroke(_ellipse_arc_pts(cx, yb, rx, ry, math.pi, 2.0 * math.pi, steps=36), is_dashed=True)

    elif key == "wedge-1":
        skew = w * 0.24
        _pt("A", x + skew, y + h * 0.65, "A")
        _pt("B", x, y + h, "B")
        _pt("C", x + w * 0.16, y, "C")
        _pt("A'", x + w, y + h * 0.65, "A'")
        _vec("B'", "B", "A", "A'", k=1.0, default_lbl="B'")
        _vec("C'", "C", "A", "A'", k=1.0, default_lbl="C'")
        for s1, s2 in (("A", "B"), ("A", "C"), ("A", "A'")):
            _seg(s1, s2, is_dashed=True)
        for s1, s2 in (("B", "C"), ("B", "B'"), ("C", "C'"), ("A'", "B'"), ("B'", "C'"), ("C'", "A'")):
            _seg(s1, s2)

    elif key == "wedge-2":
        skew = w * 0.22
        _pt("A", x + skew, y + h * 0.65, "A")
        _pt("B", x, y + h, "B")
        _pt("C", x + skew, y, "C")
        _pt("A'", x + w, y + h * 0.65, "A'")
        _vec("B'", "B", "A", "A'", k=1.0, default_lbl="B'")
        _vec("C'", "C", "A", "A'", k=1.0, default_lbl="C'")
        for s1, s2 in (("A", "B"), ("A", "C"), ("A", "A'")):
            _seg(s1, s2, is_dashed=True)
        for s1, s2 in (("B", "C"), ("B", "B'"), ("C", "C'"), ("A'", "B'"), ("B'", "C'"), ("C'", "A'")):
            _seg(s1, s2)

    elif key == "spherical-cap":
        rad = min(w * 0.45, h * 0.65)
        r = float(ratio) if ratio is not None else 0.9
        oy = y + h * 0.75
        _pt("O", cx, oy, "O")
        _pt("R", cx + rad, oy, "R")
        _vec("T", "O", "O", "R", k=r, perp=True, default_lbl="T")
        geo_mod.add_cap(doc, page_index, pts_map["O"]["id"], pts_map["R"]["id"], pts_map["T"]["id"], color=color, width=width, group=grp)
        shape_count += 1
        _seg("O", "R", is_dashed=True)
        _seg("O", "T", is_dashed=True)

    elif key == "plane":
        skew = w * 0.26
        _pt("A", x, y + h, "", show=False)
        _pt("B", x + w - skew, y + h, "", show=False)
        _pt("C", x + w, y, "", show=False)
        _vec("D", "C", "B", "A", k=1.0, default_lbl="", show=False)
        _seg("A", "B")
        _seg("B", "C")
        _seg("C", "D")
        _seg("D", "A")
        _pt("P", x + skew * 0.45, y + h - 26.0, "P", show=True)

    points_summary = {}
    for slot, pt_res in pts_map.items():
        if not pt_res.get("label") and slot not in visible_order:
            continue
        xy = geo_mod.resolve_point_xy(doc["pages"][page_index]["geo"]["points"], pt_res["id"])
        points_summary[pt_res.get("label") or slot] = {
            "id": pt_res["id"],
            "xy": [round(xy[0], 2), round(xy[1], 2)] if xy else None,
        }

    return {
        "preset": key,
        "name": meta["name"],
        "category": meta["category"],
        "mode": meta["mode"],
        "group": grp,
        "page_index": page_index,
        "points": points_summary,
        "shape_count": shape_count,
        "stroke_count": stroke_count,
    }
