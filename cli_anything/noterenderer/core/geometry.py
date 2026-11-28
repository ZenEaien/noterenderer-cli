"""Dynamic geometry (points, vectors, segments, circles, caps, polygons) for NoteRenderer."""

from __future__ import annotations

import math
from typing import Any

from cli_anything.noterenderer.core import items as items_mod
from cli_anything.noterenderer.core.notebook import _ensure_page
from cli_anything.noterenderer.core.schema import new_id


def add_free_point(
    doc: dict[str, Any],
    page_index: int,
    x: float,
    y: float,
    label: str = "",
    show: bool = True,
    group: str | None = None,
) -> dict[str, Any]:
    """Add a free geometry point to page.geo.points."""
    page = _ensure_page(doc, page_index)
    pid = new_id("", 14)
    entry: dict[str, Any] = {
        "id": pid,
        "def": {"t": "free", "x": float(x), "y": float(y)},
        "label": label,
        "show": bool(show),
    }
    if group:
        entry["group"] = group
    page["geo"]["points"][pid] = entry
    return {"id": pid, "label": label, "x": float(x), "y": float(y), "page_index": page_index}


def resolve_point_ref(page: dict[str, Any], page_index: int, ref: str) -> str:
    """Resolve a point ID or unique label on a page to its point ID."""
    pts = page["geo"]["points"]
    if ref in pts:
        return ref
    matches = [pid for pid, pt in pts.items() if pt.get("label") == ref]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError(f"Ambiguous point label {ref!r} on page {page_index}; pass exact point ID")
    raise KeyError(f"Point ID or label not found on page {page_index}: {ref}")


def _resolve_points(page: dict[str, Any], page_index: int, refs: list[str]) -> list[str]:
    return [resolve_point_ref(page, page_index, ref) for ref in refs]


def add_vec_point(
    doc: dict[str, Any],
    page_index: int,
    origin_id: str,
    a_id: str,
    b_id: str,
    k: float = 1.0,
    perp: bool = False,
    label: str = "",
    show: bool = True,
    group: str | None = None,
) -> dict[str, Any]:
    """Add a vector-defined geometry point (o + k * (b - a), rotated 90 deg if perp=True)."""
    page = _ensure_page(doc, page_index)
    pts = page["geo"]["points"]
    o_pid, a_pid, b_pid = _resolve_points(page, page_index, [origin_id, a_id, b_id])

    pid = new_id("", 14)
    entry: dict[str, Any] = {
        "id": pid,
        "def": {
            "t": "vec",
            "o": o_pid,
            "a": a_pid,
            "b": b_pid,
            "k": float(k),
            "perp": bool(perp),
        },
        "label": label,
        "show": bool(show),
    }
    if group:
        entry["group"] = group
    pts[pid] = entry
    return {"id": pid, "label": label, "def": entry["def"], "page_index": page_index}


def _require_points(page: dict[str, Any], page_index: int, ids: list[str]) -> None:
    _resolve_points(page, page_index, ids)


def add_segment(
    doc: dict[str, Any],
    page_index: int,
    p1_id: str,
    p2_id: str,
    color: str = "#000000",
    width: float = 2.2,
    dashed: bool = False,
    group: str | None = None,
) -> dict[str, Any]:
    """Add a segment shape connecting two point IDs or unique labels."""
    page = _ensure_page(doc, page_index)
    pid1, pid2 = _resolve_points(page, page_index, [p1_id, p2_id])
    sid = new_id("", 14)
    shape: dict[str, Any] = {
        "id": sid,
        "kind": "segment",
        "pts": [pid1, pid2],
        "color": color,
        "width": float(width),
    }
    if dashed:
        shape["dashed"] = True
    if group:
        shape["group"] = group
    page["geo"]["shapes"].append(shape)
    return shape


def add_circle(
    doc: dict[str, Any],
    page_index: int,
    center_id: str,
    radius_pt_id: str,
    color: str = "#000000",
    width: float = 2.2,
    dashed: bool = False,
    group: str | None = None,
) -> dict[str, Any]:
    """Add a circle defined by center point and a point on the circumference."""
    page = _ensure_page(doc, page_index)
    c_pid, r_pid = _resolve_points(page, page_index, [center_id, radius_pt_id])
    sid = new_id("", 14)
    shape: dict[str, Any] = {
        "id": sid,
        "kind": "circle",
        "pts": [c_pid, r_pid],
        "color": color,
        "width": float(width),
    }
    if dashed:
        shape["dashed"] = True
    if group:
        shape["group"] = group
    page["geo"]["shapes"].append(shape)
    return shape


def add_cap(
    doc: dict[str, Any],
    page_index: int,
    o_id: str,
    r_id: str,
    t_id: str,
    color: str = "#000000",
    width: float = 2.2,
    group: str | None = None,
) -> dict[str, Any]:
    """Add a cap/spherical-cap construction shape referencing 3 points."""
    page = _ensure_page(doc, page_index)
    o_pid, r_pid, t_pid = _resolve_points(page, page_index, [o_id, r_id, t_id])
    sid = new_id("", 14)
    shape: dict[str, Any] = {
        "id": sid,
        "kind": "cap",
        "pts": [o_pid, r_pid, t_pid],
        "color": color,
        "width": float(width),
    }
    if group:
        shape["group"] = group
    page["geo"]["shapes"].append(shape)
    return shape


def add_polygon(
    doc: dict[str, Any],
    page_index: int,
    coords: list[tuple[float, float]],
    labels: list[str] | None = None,
    color: str = "#000000",
    width: float = 2.2,
    dashed: bool = False,
    close: bool = True,
) -> dict[str, Any]:
    """Create grouped free points and connecting segments in one operation."""
    if len(coords) < 2:
        raise ValueError("Polygon/polyline requires at least 2 vertices")
    group_id = new_id("", 14)
    point_ids: list[str] = []
    point_objs: list[dict[str, Any]] = []
    for i, (x, y) in enumerate(coords):
        lbl = labels[i] if labels and i < len(labels) else ""
        pt = add_free_point(doc, page_index, x, y, label=lbl, show=True, group=group_id)
        point_ids.append(pt["id"])
        point_objs.append(pt)

    segments: list[dict[str, Any]] = []
    limit = len(point_ids) if close and len(point_ids) >= 3 else len(point_ids) - 1
    for i in range(limit):
        p1 = point_ids[i]
        p2 = point_ids[(i + 1) % len(point_ids)]
        segments.append(
            add_segment(
                doc,
                page_index,
                p1,
                p2,
                color=color,
                width=width,
                dashed=dashed,
                group=group_id,
            )
        )
    return {
        "group": group_id,
        "page_index": page_index,
        "points": point_objs,
        "segments": segments,
    }


def resolve_point_xy(
    points_dict: dict[str, Any],
    pid: str,
    _seen: set[str] | None = None,
) -> tuple[float, float] | None:
    """Resolve a free or vector-defined geometry point to canvas (x, y)."""
    if pid not in points_dict:
        return None
    seen = set(_seen or set())
    if pid in seen:
        return None
    seen.add(pid)

    defn = points_dict[pid].get("def") or {}
    t = defn.get("t")
    if t == "free":
        return float(defn.get("x", 0.0)), float(defn.get("y", 0.0))
    if t == "vec":
        o = resolve_point_xy(points_dict, defn.get("o", ""), seen)
        a = resolve_point_xy(points_dict, defn.get("a", ""), seen)
        b = resolve_point_xy(points_dict, defn.get("b", ""), seen)
        if o is None or a is None or b is None:
            return None
        dx = b[0] - a[0]
        dy = b[1] - a[1]
        if defn.get("perp"):
            dx, dy = -dy, dx
        k = float(defn.get("k", 1.0))
        return o[0] + k * dx, o[1] + k * dy
    return None


def add_right_angle(
    doc: dict[str, Any],
    page_index: int,
    vertex_id: str,
    p1_id: str,
    p2_id: str,
    size: float = 18.0,
    color: str = "#000000",
    width: float = 1.6,
    group: str | None = None,
) -> dict[str, Any]:
    """Add a perspective/2D right-angle square symbol at vertex along rays (vertex->p1, vertex->p2)."""
    page = _ensure_page(doc, page_index)
    pts_dict = page["geo"]["points"]
    vertex_id, p1_id, p2_id = _resolve_points(page, page_index, [vertex_id, p1_id, p2_id])

    v = resolve_point_xy(pts_dict, vertex_id)
    p1 = resolve_point_xy(pts_dict, p1_id)
    p2 = resolve_point_xy(pts_dict, p2_id)
    if v is None or p1 is None or p2 is None:
        raise ValueError("Unable to resolve coordinates for right-angle points")

    d1 = math.hypot(p1[0] - v[0], p1[1] - v[1])
    d2 = math.hypot(p2[0] - v[0], p2[1] - v[1])
    if d1 < 1e-6 or d2 < 1e-6:
        raise ValueError("Right-angle rays must have non-zero length")

    u1 = ((p1[0] - v[0]) / d1, (p1[1] - v[1]) / d1)
    u2 = ((p2[0] - v[0]) / d2, (p2[1] - v[1]) / d2)

    s = float(size)
    q1 = add_free_point(doc, page_index, v[0] + s * u1[0], v[1] + s * u1[1], label="", show=False, group=group)
    q2 = add_free_point(doc, page_index, v[0] + s * u2[0], v[1] + s * u2[1], label="", show=False, group=group)
    q3 = add_free_point(
        doc,
        page_index,
        v[0] + s * (u1[0] + u2[0]),
        v[1] + s * (u1[1] + u2[1]),
        label="",
        show=False,
        group=group,
    )

    s1 = add_segment(doc, page_index, q1["id"], q3["id"], color=color, width=width, dashed=False, group=group)
    s2 = add_segment(doc, page_index, q2["id"], q3["id"], color=color, width=width, dashed=False, group=group)
    return {
        "vertex": vertex_id,
        "points": [q1["id"], q2["id"], q3["id"]],
        "segments": [s1["id"], s2["id"]],
    }


def add_tick(
    doc: dict[str, Any],
    page_index: int,
    p1_id: str,
    p2_id: str,
    count: int = 1,
    size: float = 12.0,
    gap: float = 6.0,
    color: str = "#000000",
    width: float = 1.8,
    group: str | None = None,
) -> dict[str, Any]:
    """Add equal-length tick mark(s) at the midpoint of segment (p1, p2)."""
    if count < 1:
        raise ValueError("Tick count must be >= 1")
    page = _ensure_page(doc, page_index)
    pts_dict = page["geo"]["points"]
    p1_id, p2_id = _resolve_points(page, page_index, [p1_id, p2_id])

    a = resolve_point_xy(pts_dict, p1_id)
    b = resolve_point_xy(pts_dict, p2_id)
    if a is None or b is None:
        raise ValueError("Unable to resolve segment endpoints for tick mark")

    length = math.hypot(b[0] - a[0], b[1] - a[1])
    if length < 1e-6:
        raise ValueError("Cannot place tick mark on zero-length segment")

    mx = (a[0] + b[0]) / 2.0
    my = (a[1] + b[1]) / 2.0
    tx = (b[0] - a[0]) / length
    ty = (b[1] - a[1]) / length
    nx = -ty
    ny = tx
    half = float(size) / 2.0

    seg_ids: list[str] = []
    for k in range(count):
        offset = (k - (count - 1) / 2.0) * float(gap)
        cx = mx + offset * tx
        cy = my + offset * ty
        t1 = add_free_point(doc, page_index, cx - half * nx, cy - half * ny, label="", show=False, group=group)
        t2 = add_free_point(doc, page_index, cx + half * nx, cy + half * ny, label="", show=False, group=group)
        seg = add_segment(doc, page_index, t1["id"], t2["id"], color=color, width=width, dashed=False, group=group)
        seg_ids.append(seg["id"])

    return {"pts": [p1_id, p2_id], "count": count, "segments": seg_ids}


def add_midpoint(
    doc: dict[str, Any],
    page_index: int,
    p1_id: str,
    p2_id: str,
    label: str = "M",
    show: bool = True,
    ticks: int = 0,
    tick_size: float = 12.0,
    tick_color: str = "#000000",
    group: str | None = None,
) -> dict[str, Any]:
    """Create a dynamic midpoint of (p1, p2) with optional equal-segment tick marks."""
    page = _ensure_page(doc, page_index)
    p1_id, p2_id = _resolve_points(page, page_index, [p1_id, p2_id])
    pt = add_vec_point(
        doc,
        page_index,
        origin_id=p1_id,
        a_id=p1_id,
        b_id=p2_id,
        k=0.5,
        perp=False,
        label=label,
        show=show,
        group=group,
    )
    xy = resolve_point_xy(page["geo"]["points"], pt["id"])
    pt["xy"] = [round(xy[0], 4), round(xy[1], 4)] if xy else None
    if ticks > 0:
        add_tick(doc, page_index, p1_id, pt["id"], count=ticks, size=tick_size, color=tick_color, group=group)
        add_tick(doc, page_index, pt["id"], p2_id, count=ticks, size=tick_size, color=tick_color, group=group)
    pt["ticks"] = ticks
    return pt


def add_median(
    doc: dict[str, Any],
    page_index: int,
    vertex_id: str,
    p1_id: str,
    p2_id: str,
    mid_label: str = "M",
    color: str = "#000000",
    width: float = 2.0,
    dashed: bool = False,
    ticks: int = 1,
    tick_color: str = "#000000",
    group: str | None = None,
) -> dict[str, Any]:
    """Construct a median from vertex to the midpoint of (p1, p2) with equal-segment ticks."""
    page = _ensure_page(doc, page_index)
    vertex_id, p1_id, p2_id = _resolve_points(page, page_index, [vertex_id, p1_id, p2_id])
    mid = add_midpoint(
        doc,
        page_index,
        p1_id=p1_id,
        p2_id=p2_id,
        label=mid_label,
        show=True,
        ticks=ticks,
        tick_color=tick_color,
        group=group,
    )
    seg = add_segment(doc, page_index, vertex_id, mid["id"], color=color, width=width, dashed=dashed, group=group)
    return {"midpoint": mid, "segment": seg}


def add_angle_arc(
    doc: dict[str, Any],
    page_index: int,
    vertex_id: str,
    p1_id: str,
    p2_id: str,
    radius: float = 34.0,
    arcs: int = 1,
    arc_gap: float = 7.0,
    color: str = "#1565c0",
    width: float = 1.8,
    steps: int = 24,
) -> dict[str, Any]:
    """Draw smooth arc(s) marking angle p1-vertex-p2 as ink stroke(s)."""
    if arcs < 1:
        raise ValueError("arcs must be >= 1")
    page = _ensure_page(doc, page_index)
    pts_dict = page["geo"]["points"]
    vertex_id, p1_id, p2_id = _resolve_points(page, page_index, [vertex_id, p1_id, p2_id])

    v = resolve_point_xy(pts_dict, vertex_id)
    p1 = resolve_point_xy(pts_dict, p1_id)
    p2 = resolve_point_xy(pts_dict, p2_id)
    if v is None or p1 is None or p2 is None:
        raise ValueError("Unable to resolve angle vertices")

    a1 = math.atan2(p1[1] - v[1], p1[0] - v[0])
    a2 = math.atan2(p2[1] - v[1], p2[0] - v[0])
    delta = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi

    stroke_ids: list[str] = []
    for i in range(arcs):
        r = float(radius) + i * float(arc_gap)
        pts_arc = [
            (
                v[0] + r * math.cos(a1 + delta * (s / steps)),
                v[1] + r * math.sin(a1 + delta * (s / steps)),
                0.5,
            )
            for s in range(steps + 1)
        ]
        st = items_mod.add_stroke(doc, page_index, pts_arc, kind="pen", color=color, width=width)
        stroke_ids.append(st["id"])

    return {"vertex": vertex_id, "arcs": arcs, "strokes": stroke_ids}


def list_geo(doc: dict[str, Any], page_index: int) -> dict[str, Any]:
    """List geometry points (with resolved coordinates) and shapes on a page."""
    page = _ensure_page(doc, page_index)
    geo = page.get("geo") or {"points": {}, "shapes": []}
    pts_dict = geo.get("points") or {}
    pts_out: list[dict[str, Any]] = []
    for pid, pt in pts_dict.items():
        xy = resolve_point_xy(pts_dict, pid)
        pts_out.append(
            {
                "id": pid,
                "label": pt.get("label", ""),
                "type": (pt.get("def") or {}).get("t"),
                "xy": [round(xy[0], 2), round(xy[1], 2)] if xy else None,
                "show": pt.get("show", True),
                "group": pt.get("group"),
            }
        )
    return {
        "page_index": page_index,
        "points": pts_out,
        "shapes": list(geo.get("shapes") or []),
    }


def clear_geo(doc: dict[str, Any], page_index: int) -> dict[str, Any]:
    """Clear all geometry points and shapes on a page."""
    page = _ensure_page(doc, page_index)
    geo = page.get("geo") or {"points": {}, "shapes": []}
    counts = {
        "points": len(geo.get("points") or {}),
        "shapes": len(geo.get("shapes") or []),
    }
    page["geo"] = {"points": {}, "shapes": []}
    return {"page_index": page_index, "cleared": counts}


def add_polyline_stroke(
    doc: dict[str, Any],
    page_index: int,
    pts: list[tuple[float, float]],
    color: str = "#000000",
    width: float = 2.2,
    dashed: bool = False,
    dash_len: float = 12.0,
    gap_len: float = 8.0,
) -> list[str]:
    """Draw a smooth polyline (or dashed segments along it) as NoteRenderer pen stroke(s)."""
    if len(pts) < 2:
        raise ValueError("Polyline stroke requires at least 2 points")
    if not dashed:
        st = items_mod.add_stroke(
            doc,
            page_index,
            [(float(x), float(y), 0.5) for x, y in pts],
            kind="pen",
            color=color,
            width=width,
        )
        return [st["id"]]

    # Walk arc-length along polyline and emit discrete dash strokes
    cum: list[float] = [0.0]
    for i in range(1, len(pts)):
        d = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
        cum.append(cum[-1] + d)
    total = cum[-1]
    if total < 1e-6:
        return []

    def _interp(s: float) -> tuple[float, float]:
        if s <= 0.0:
            return pts[0]
        if s >= total:
            return pts[-1]
        for idx in range(1, len(cum)):
            if cum[idx] >= s:
                seg_len = cum[idx] - cum[idx - 1]
                t = (s - cum[idx - 1]) / seg_len if seg_len > 1e-9 else 0.0
                return (
                    pts[idx - 1][0] + t * (pts[idx][0] - pts[idx - 1][0]),
                    pts[idx - 1][1] + t * (pts[idx][1] - pts[idx - 1][1]),
                )
        return pts[-1]

    stroke_ids: list[str] = []
    pos = 0.0
    step = float(dash_len) + float(gap_len)
    while pos < total:
        end = min(total, pos + float(dash_len))
        if end - pos >= 1.5:
            dash_pts = [_interp(pos)]
            for idx in range(1, len(cum) - 1):
                if pos < cum[idx] < end:
                    dash_pts.append(pts[idx])
            dash_pts.append(_interp(end))
            st = items_mod.add_stroke(
                doc,
                page_index,
                [(float(x), float(y), 0.5) for x, y in dash_pts],
                kind="pen",
                color=color,
                width=width,
            )
            stroke_ids.append(st["id"])
        pos += step
    return stroke_ids


def _resolve_xy_checked(page: dict[str, Any], page_index: int, ref: str) -> tuple[str, tuple[float, float]]:
    pid = resolve_point_ref(page, page_index, ref)
    xy = resolve_point_xy(page["geo"]["points"], pid)
    if xy is None:
        raise ValueError(f"Unable to resolve coordinates for point: {ref}")
    return pid, xy


def add_divide_segment(
    doc: dict[str, Any],
    page_index: int,
    p1_ref: str,
    p2_ref: str,
    n: int = 3,
    label_prefix: str = "M",
    show: bool = True,
    ticks: int = 0,
    tick_color: str = "#000000",
    group: str | None = None,
) -> dict[str, Any]:
    """Divide segment (p1, p2) into n equal parts using dynamic vec points."""
    if n < 2:
        raise ValueError("n must be >= 2")
    page = _ensure_page(doc, page_index)
    p1_id, _ = _resolve_xy_checked(page, page_index, p1_ref)
    p2_id, _ = _resolve_xy_checked(page, page_index, p2_ref)

    created: list[dict[str, Any]] = []
    chain = [p1_id]
    for i in range(1, n):
        lbl = label_prefix if n == 2 else f"{label_prefix}{i}"
        pt = add_vec_point(
            doc,
            page_index,
            origin_id=p1_id,
            a_id=p1_id,
            b_id=p2_id,
            k=i / float(n),
            perp=False,
            label=lbl,
            show=show,
            group=group,
        )
        xy = resolve_point_xy(page["geo"]["points"], pt["id"])
        pt["xy"] = [round(xy[0], 4), round(xy[1], 4)] if xy else None
        created.append(pt)
        chain.append(pt["id"])
    chain.append(p2_id)

    if ticks > 0:
        for i in range(len(chain) - 1):
            add_tick(doc, page_index, chain[i], chain[i + 1], count=ticks, color=tick_color, group=group)

    return {"p1": p1_id, "p2": p2_id, "n": n, "points": created}


def _add_directional_line(
    doc: dict[str, Any],
    page_index: int,
    through_ref: str,
    a_ref: str,
    b_ref: str,
    perp: bool,
    length_scale: float = 1.0,
    extend_both: bool = True,
    color: str = "#1565c0",
    width: float = 2.0,
    dashed: bool = False,
    group: str | None = None,
) -> dict[str, Any]:
    page = _ensure_page(doc, page_index)
    t_id, _ = _resolve_xy_checked(page, page_index, through_ref)
    a_id, a_xy = _resolve_xy_checked(page, page_index, a_ref)
    b_id, b_xy = _resolve_xy_checked(page, page_index, b_ref)
    if math.hypot(b_xy[0] - a_xy[0], b_xy[1] - a_xy[1]) < 1e-6:
        raise ValueError("Direction segment endpoints must be distinct")

    p_pos = add_vec_point(
        doc,
        page_index,
        origin_id=t_id,
        a_id=a_id,
        b_id=b_id,
        k=float(length_scale),
        perp=perp,
        label="",
        show=False,
        group=group,
    )
    if extend_both:
        p_neg = add_vec_point(
            doc,
            page_index,
            origin_id=t_id,
            a_id=a_id,
            b_id=b_id,
            k=-float(length_scale),
            perp=perp,
            label="",
            show=False,
            group=group,
        )
        seg = add_segment(doc, page_index, p_neg["id"], p_pos["id"], color=color, width=width, dashed=dashed, group=group)
        endpoints = [p_neg["id"], p_pos["id"]]
    else:
        seg = add_segment(doc, page_index, t_id, p_pos["id"], color=color, width=width, dashed=dashed, group=group)
        endpoints = [t_id, p_pos["id"]]
    return {"through": t_id, "endpoints": endpoints, "segment": seg}


def add_parallel(
    doc: dict[str, Any],
    page_index: int,
    through_ref: str,
    a_ref: str,
    b_ref: str,
    length_scale: float = 1.0,
    extend_both: bool = True,
    color: str = "#1565c0",
    width: float = 2.0,
    dashed: bool = False,
    group: str | None = None,
) -> dict[str, Any]:
    """Construct a line through `through` parallel to segment (a, b)."""
    return _add_directional_line(
        doc,
        page_index,
        through_ref,
        a_ref,
        b_ref,
        perp=False,
        length_scale=length_scale,
        extend_both=extend_both,
        color=color,
        width=width,
        dashed=dashed,
        group=group,
    )


def add_perpendicular(
    doc: dict[str, Any],
    page_index: int,
    through_ref: str,
    a_ref: str,
    b_ref: str,
    length_scale: float = 0.6,
    extend_both: bool = True,
    color: str = "#1565c0",
    width: float = 2.0,
    dashed: bool = False,
    group: str | None = None,
) -> dict[str, Any]:
    """Construct a line through `through` perpendicular to segment (a, b)."""
    return _add_directional_line(
        doc,
        page_index,
        through_ref,
        a_ref,
        b_ref,
        perp=True,
        length_scale=length_scale,
        extend_both=extend_both,
        color=color,
        width=width,
        dashed=dashed,
        group=group,
    )


def add_altitude(
    doc: dict[str, Any],
    page_index: int,
    vertex_ref: str,
    p1_ref: str,
    p2_ref: str,
    foot_label: str = "H",
    color: str = "#d32f2f",
    width: float = 2.0,
    dashed: bool = True,
    right_angle: bool = True,
    right_angle_size: float = 16.0,
    group: str | None = None,
) -> dict[str, Any]:
    """Construct altitude from vertex to line (p1, p2) with dynamic foot and right-angle mark."""
    page = _ensure_page(doc, page_index)
    v_id, v = _resolve_xy_checked(page, page_index, vertex_ref)
    p1_id, p1 = _resolve_xy_checked(page, page_index, p1_ref)
    p2_id, p2 = _resolve_xy_checked(page, page_index, p2_ref)

    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    denom = dx * dx + dy * dy
    if denom < 1e-6:
        raise ValueError("Base points p1 and p2 must be distinct")

    t = ((v[0] - p1[0]) * dx + (v[1] - p1[1]) * dy) / denom
    foot = add_vec_point(
        doc,
        page_index,
        origin_id=p1_id,
        a_id=p1_id,
        b_id=p2_id,
        k=t,
        perp=False,
        label=foot_label,
        show=True,
        group=group,
    )
    fxy = resolve_point_xy(page["geo"]["points"], foot["id"])
    foot["xy"] = [round(fxy[0], 4), round(fxy[1], 4)] if fxy else None

    seg = add_segment(doc, page_index, v_id, foot["id"], color=color, width=width, dashed=dashed, group=group)
    ra_info = None
    if right_angle and fxy is not None and math.hypot(v[0] - fxy[0], v[1] - fxy[1]) >= 1e-4:
        ray_target = p2_id if abs(t - 1.0) > 1e-3 else p1_id
        ra_info = add_right_angle(
            doc,
            page_index,
            foot["id"],
            v_id,
            ray_target,
            size=right_angle_size,
            color=color,
            group=group,
        )
    return {"foot": foot, "segment": seg, "right_angle": ra_info}


def add_angle_bisector(
    doc: dict[str, Any],
    page_index: int,
    vertex_ref: str,
    p1_ref: str,
    p2_ref: str,
    label: str = "D",
    to_opposite: bool = True,
    length: float | None = None,
    color: str = "#1565c0",
    width: float = 2.0,
    dashed: bool = True,
    group: str | None = None,
) -> dict[str, Any]:
    """Construct interior angle bisector of p1-vertex-p2."""
    page = _ensure_page(doc, page_index)
    v_id, v = _resolve_xy_checked(page, page_index, vertex_ref)
    p1_id, p1 = _resolve_xy_checked(page, page_index, p1_ref)
    p2_id, p2 = _resolve_xy_checked(page, page_index, p2_ref)

    d1 = math.hypot(p1[0] - v[0], p1[1] - v[1])
    d2 = math.hypot(p2[0] - v[0], p2[1] - v[1])
    if d1 < 1e-6 or d2 < 1e-6:
        raise ValueError("Angle rays must have non-zero length")

    if to_opposite:
        k = d1 / (d1 + d2)
        pt = add_vec_point(
            doc,
            page_index,
            origin_id=p1_id,
            a_id=p1_id,
            b_id=p2_id,
            k=k,
            perp=False,
            label=label,
            show=True,
            group=group,
        )
        xy = resolve_point_xy(page["geo"]["points"], pt["id"])
        pt["xy"] = [round(xy[0], 4), round(xy[1], 4)] if xy else None
    else:
        ux = (p1[0] - v[0]) / d1 + (p2[0] - v[0]) / d2
        uy = (p1[1] - v[1]) / d1 + (p2[1] - v[1]) / d2
        ulen = math.hypot(ux, uy)
        if ulen < 1e-6:
            ux, uy = -(p1[1] - v[1]) / d1, (p1[0] - v[0]) / d1
        else:
            ux, uy = ux / ulen, uy / ulen
        dist = float(length) if length is not None else 0.7 * min(d1, d2)
        pt = add_free_point(
            doc,
            page_index,
            v[0] + dist * ux,
            v[1] + dist * uy,
            label=label,
            show=True,
            group=group,
        )
        pt["xy"] = [round(pt["x"], 4), round(pt["y"], 4)]

    seg = add_segment(doc, page_index, v_id, pt["id"], color=color, width=width, dashed=dashed, group=group)
    return {"point": pt, "segment": seg}


def add_intersection(
    doc: dict[str, Any],
    page_index: int,
    a1_ref: str,
    a2_ref: str,
    b1_ref: str,
    b2_ref: str,
    label: str = "I",
    show: bool = True,
    group: str | None = None,
) -> dict[str, Any]:
    """Construct the intersection point of lines (a1, a2) and (b1, b2)."""
    page = _ensure_page(doc, page_index)
    a1_id, a1 = _resolve_xy_checked(page, page_index, a1_ref)
    a2_id, a2 = _resolve_xy_checked(page, page_index, a2_ref)
    _, b1 = _resolve_xy_checked(page, page_index, b1_ref)
    _, b2 = _resolve_xy_checked(page, page_index, b2_ref)

    dax = a2[0] - a1[0]
    day = a2[1] - a1[1]
    dbx = b2[0] - b1[0]
    dby = b2[1] - b1[1]
    cross = dax * dby - day * dbx
    if abs(cross) < 1e-7:
        raise ValueError("Lines are parallel or collinear")

    t = ((b1[0] - a1[0]) * dby - (b1[1] - a1[1]) * dbx) / cross
    pt = add_vec_point(
        doc,
        page_index,
        origin_id=a1_id,
        a_id=a1_id,
        b_id=a2_id,
        k=t,
        perp=False,
        label=label,
        show=show,
        group=group,
    )
    xy = resolve_point_xy(page["geo"]["points"], pt["id"])
    pt["xy"] = [round(xy[0], 4), round(xy[1], 4)] if xy else None
    return pt


def add_triangle_center(
    doc: dict[str, Any],
    page_index: int,
    a_ref: str,
    b_ref: str,
    c_ref: str,
    center_kind: str,
    label: str | None = None,
    draw_circle: bool = False,
    color: str = "#1565c0",
    width: float = 2.0,
    dashed: bool = False,
    group: str | None = None,
) -> dict[str, Any]:
    """Construct a triangle center (centroid/orthocenter/circumcenter/incenter/circumcircle/incircle)."""
    kind = center_kind.strip().lower()
    valid = ("centroid", "orthocenter", "circumcenter", "incenter", "circumcircle", "incircle")
    if kind not in valid:
        raise ValueError(f"Unsupported center kind {center_kind!r}; expected one of {valid}")

    page = _ensure_page(doc, page_index)
    a_id, a = _resolve_xy_checked(page, page_index, a_ref)
    b_id, b = _resolve_xy_checked(page, page_index, b_ref)
    c_id, c = _resolve_xy_checked(page, page_index, c_ref)

    det2 = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if abs(det2) < 1e-6:
        raise ValueError("Triangle vertices are collinear")

    bx, by = b[0] - a[0], b[1] - a[1]
    cx, cy = c[0] - a[0], c[1] - a[1]
    d = 2.0 * (bx * cy - by * cx)
    b2 = bx * bx + by * by
    c2 = cx * cx + cy * cy
    ox = a[0] + (cy * b2 - by * c2) / d
    oy = a[1] + (bx * c2 - cx * b2) / d

    default_labels = {
        "centroid": "G",
        "orthocenter": "H",
        "circumcenter": "O",
        "circumcircle": "O",
        "incenter": "I",
        "incircle": "I",
    }
    lbl = label if label is not None else default_labels[kind]

    if kind == "centroid":
        px = (a[0] + b[0] + c[0]) / 3.0
        py = (a[1] + b[1] + c[1]) / 3.0
    elif kind == "orthocenter":
        px = a[0] + b[0] + c[0] - 2.0 * ox
        py = a[1] + b[1] + c[1] - 2.0 * oy
    elif kind in ("circumcenter", "circumcircle"):
        px, py = ox, oy
    else:
        la = math.hypot(c[0] - b[0], c[1] - b[1])
        lb = math.hypot(a[0] - c[0], a[1] - c[1])
        lc = math.hypot(b[0] - a[0], b[1] - a[1])
        perim = la + lb + lc
        px = (la * a[0] + lb * b[0] + lc * c[0]) / perim
        py = (la * a[1] + lb * b[1] + lc * c[1]) / perim

    center_pt = add_free_point(doc, page_index, px, py, label=lbl, show=True, group=group)
    circle_shape = None
    if kind == "circumcircle" or (kind == "circumcenter" and draw_circle):
        circle_shape = add_circle(
            doc, page_index, center_pt["id"], a_id, color=color, width=width, dashed=dashed, group=group
        )
    elif kind == "incircle" or (kind == "incenter" and draw_circle):
        abx, aby = b[0] - a[0], b[1] - a[1]
        t = ((px - a[0]) * abx + (py - a[1]) * aby) / (abx * abx + aby * aby)
        tang_pt = add_vec_point(
            doc, page_index, origin_id=a_id, a_id=a_id, b_id=b_id, k=t, perp=False, label="", show=False, group=group
        )
        circle_shape = add_circle(
            doc, page_index, center_pt["id"], tang_pt["id"], color=color, width=width, dashed=dashed, group=group
        )

    return {"kind": kind, "center": center_pt, "circle": circle_shape}


def add_reflect_point(
    doc: dict[str, Any],
    page_index: int,
    pt_ref: str,
    center_ref: str,
    label: str = "",
    show: bool = True,
    group: str | None = None,
) -> dict[str, Any]:
    """Point reflection of `pt` across `center` (dynamic vec)."""
    page = _ensure_page(doc, page_index)
    pt_id, _ = _resolve_xy_checked(page, page_index, pt_ref)
    c_id, _ = _resolve_xy_checked(page, page_index, center_ref)
    res = add_vec_point(
        doc, page_index, origin_id=c_id, a_id=pt_id, b_id=c_id, k=1.0, perp=False, label=label, show=show, group=group
    )
    xy = resolve_point_xy(page["geo"]["points"], res["id"])
    res["xy"] = [round(xy[0], 4), round(xy[1], 4)] if xy else None
    return res


def add_reflect_line(
    doc: dict[str, Any],
    page_index: int,
    pt_ref: str,
    a_ref: str,
    b_ref: str,
    label: str = "",
    show: bool = True,
    group: str | None = None,
) -> dict[str, Any]:
    """Axial reflection of `pt` across line (a, b)."""
    page = _ensure_page(doc, page_index)
    _, p = _resolve_xy_checked(page, page_index, pt_ref)
    _, a = _resolve_xy_checked(page, page_index, a_ref)
    _, b = _resolve_xy_checked(page, page_index, b_ref)
    dx, dy = b[0] - a[0], b[1] - a[1]
    denom = dx * dx + dy * dy
    if denom < 1e-6:
        raise ValueError("Reflection axis points must be distinct")
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / denom
    fx = a[0] + t * dx
    fy = a[1] + t * dy
    return add_free_point(doc, page_index, 2.0 * fx - p[0], 2.0 * fy - p[1], label=label, show=show, group=group)


def add_translate_point(
    doc: dict[str, Any],
    page_index: int,
    pt_ref: str,
    from_ref: str,
    to_ref: str,
    label: str = "",
    show: bool = True,
    group: str | None = None,
) -> dict[str, Any]:
    """Translate `pt` by vector (from -> to) using dynamic vec."""
    page = _ensure_page(doc, page_index)
    pt_id, _ = _resolve_xy_checked(page, page_index, pt_ref)
    f_id, _ = _resolve_xy_checked(page, page_index, from_ref)
    t_id, _ = _resolve_xy_checked(page, page_index, to_ref)
    res = add_vec_point(
        doc, page_index, origin_id=pt_id, a_id=f_id, b_id=t_id, k=1.0, perp=False, label=label, show=show, group=group
    )
    xy = resolve_point_xy(page["geo"]["points"], res["id"])
    res["xy"] = [round(xy[0], 4), round(xy[1], 4)] if xy else None
    return res


def add_rotate_point(
    doc: dict[str, Any],
    page_index: int,
    pt_ref: str,
    center_ref: str,
    deg: float = 90.0,
    label: str = "",
    show: bool = True,
    group: str | None = None,
) -> dict[str, Any]:
    """Rotate `pt` around `center` by `deg` degrees counter-clockwise (math convention)."""
    page = _ensure_page(doc, page_index)
    _, p = _resolve_xy_checked(page, page_index, pt_ref)
    _, c = _resolve_xy_checked(page, page_index, center_ref)
    # Screen Y is downward, so math CCW rotation uses -radians(deg)
    rad = -math.radians(float(deg))
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    dx = p[0] - c[0]
    dy = p[1] - c[1]
    rx = c[0] + dx * cos_a - dy * sin_a
    ry = c[1] + dx * sin_a + dy * cos_a
    return add_free_point(doc, page_index, rx, ry, label=label, show=show, group=group)


def add_homothety_point(
    doc: dict[str, Any],
    page_index: int,
    pt_ref: str,
    center_ref: str,
    k: float = 2.0,
    label: str = "",
    show: bool = True,
    group: str | None = None,
) -> dict[str, Any]:
    """Scale `pt` from `center` by factor `k` using dynamic vec."""
    page = _ensure_page(doc, page_index)
    pt_id, _ = _resolve_xy_checked(page, page_index, pt_ref)
    c_id, _ = _resolve_xy_checked(page, page_index, center_ref)
    res = add_vec_point(
        doc, page_index, origin_id=c_id, a_id=c_id, b_id=pt_id, k=float(k), perp=False, label=label, show=show, group=group
    )
    xy = resolve_point_xy(page["geo"]["points"], res["id"])
    res["xy"] = [round(xy[0], 4), round(xy[1], 4)] if xy else None
    return res


def add_circle_tangents(
    doc: dict[str, Any],
    page_index: int,
    ext_ref: str,
    center_ref: str,
    radius_ref: str,
    color: str = "#1565c0",
    width: float = 2.0,
    dashed: bool = False,
    labels: tuple[str, str] = ("T1", "T2"),
    group: str | None = None,
) -> dict[str, Any]:
    """Construct tangent segment(s) from `ext` to circle (center, radius_pt)."""
    page = _ensure_page(doc, page_index)
    p_id, p = _resolve_xy_checked(page, page_index, ext_ref)
    _, o = _resolve_xy_checked(page, page_index, center_ref)
    _, r_pt = _resolve_xy_checked(page, page_index, radius_ref)

    r = math.hypot(r_pt[0] - o[0], r_pt[1] - o[1])
    if r < 1e-6:
        raise ValueError("Circle radius must be > 0")
    dx = p[0] - o[0]
    dy = p[1] - o[1]
    d = math.hypot(dx, dy)
    if d < r - 1e-4:
        raise ValueError("Point lies strictly inside the circle; no real tangent exists")

    if abs(d - r) <= 1e-4:
        ux, uy = -dy / d, dx / d
        w1 = add_free_point(doc, page_index, p[0] + r * ux, p[1] + r * uy, label="", show=False, group=group)
        w2 = add_free_point(doc, page_index, p[0] - r * ux, p[1] - r * uy, label="", show=False, group=group)
        seg = add_segment(doc, page_index, w1["id"], w2["id"], color=color, width=width, dashed=dashed, group=group)
        return {"tangent_points": [], "segments": [seg]}

    base_ang = math.atan2(dy, dx)
    alpha = math.acos(max(-1.0, min(1.0, r / d)))
    t_pts: list[dict[str, Any]] = []
    segs: list[dict[str, Any]] = []
    for idx, sign in enumerate((1.0, -1.0)):
        ang = base_ang + sign * alpha
        tx = o[0] + r * math.cos(ang)
        ty = o[1] + r * math.sin(ang)
        lbl = labels[idx] if idx < len(labels) else f"T{idx + 1}"
        tp = add_free_point(doc, page_index, tx, ty, label=lbl, show=True, group=group)
        seg = add_segment(doc, page_index, p_id, tp["id"], color=color, width=width, dashed=dashed, group=group)
        t_pts.append(tp)
        segs.append(seg)
    return {"tangent_points": t_pts, "segments": segs}


def inspect_geo_schema(data: dict[str, Any]) -> dict[str, Any]:
    """Inspect all geometry def types, shape kinds, and keys present in a .nrn envelope."""
    primary = data.get("doc") or {}
    docs: list[tuple[str, dict[str, Any]]] = [(primary.get("sheetName", "Sheet 1"), primary)]
    for sh in primary.get("sheets") or []:
        if isinstance(sh, dict) and isinstance(sh.get("doc"), dict):
            docs.append((sh.get("name", "Sheet"), sh["doc"]))

    pt_samples: dict[str, Any] = {}
    shape_samples: dict[str, Any] = {}
    geo_extra_keys: set[str] = set()
    shape_keys: set[str] = set()
    total_points = 0
    total_shapes = 0

    for _, sdoc in docs:
        for page in sdoc.get("pages", []):
            geo = page.get("geo") or {}
            for k in geo.keys():
                if k not in ("points", "shapes"):
                    geo_extra_keys.add(k)
            pts = geo.get("points") or {}
            total_points += len(pts)
            for pt in pts.values():
                t = str((pt.get("def") or {}).get("t") or "unknown")
                if t not in pt_samples:
                    pt_samples[t] = pt
            shapes = geo.get("shapes") or []
            total_shapes += len(shapes)
            for sh in shapes:
                kind = str(sh.get("kind") or "unknown")
                shape_keys.update(sh.keys())
                if kind not in shape_samples:
                    shape_samples[kind] = sh

    return {
        "total_points": total_points,
        "total_shapes": total_shapes,
        "point_def_types": sorted(pt_samples.keys()),
        "shape_kinds": sorted(shape_samples.keys()),
        "shape_keys": sorted(shape_keys),
        "geo_extra_keys": sorted(geo_extra_keys),
        "point_samples": pt_samples,
        "shape_samples": shape_samples,
    }
