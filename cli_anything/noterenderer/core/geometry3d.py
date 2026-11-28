"""Metric-accurate 2D/3D projection and declarative geometry scene builder."""

from __future__ import annotations

import math
from typing import Any

from cli_anything.noterenderer.core import geometry as geo_mod
from cli_anything.noterenderer.core.schema import new_id


def project_3d_points(
    points_3d: dict[str, tuple[float, float, float] | tuple[float, float] | list[float]],
    box: tuple[float, float, float, float] = (180.0, 520.0, 880.0, 680.0),
    depth_angle_deg: float = 48.0,
    foreshorten: float = 0.65,
    mode: str = "3d",
) -> tuple[dict[str, tuple[float, float]], dict[str, Any]]:
    """Project 2D or 3D metric coordinates onto canvas box with uniform aspect scaling."""
    if not points_3d:
        raise ValueError("points_3d must contain at least one point")

    rad = math.radians(float(depth_angle_deg))
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)

    raw_uv: dict[str, tuple[float, float]] = {}
    for name, coords in points_3d.items():
        if mode.lower() == "2d" or len(coords) == 2:
            x = float(coords[0])
            y = float(coords[1])
            raw_uv[name] = (x, -y)
        else:
            x = float(coords[0])
            y = float(coords[1])
            z = float(coords[2])
            u = y - float(foreshorten) * cos_a * x
            v = -z + float(foreshorten) * sin_a * x
            raw_uv[name] = (u, v)

    us = [uv[0] for uv in raw_uv.values()]
    vs = [uv[1] for uv in raw_uv.values()]
    min_u, max_u = min(us), max(us)
    min_v, max_v = min(vs), max(vs)

    span_u = max(1e-6, max_u - min_u)
    span_v = max(1e-6, max_v - min_v)

    bx, by, bw, bh = [float(v) for v in box]
    scale = min(bw / span_u, bh / span_v)

    drawn_w = span_u * scale
    drawn_h = span_v * scale
    off_x = bx + (bw - drawn_w) / 2.0
    off_y = by + (bh - drawn_h) / 2.0

    projected: dict[str, tuple[float, float]] = {}
    for name, (u, v) in raw_uv.items():
        cx = round(off_x + (u - min_u) * scale, 4)
        cy = round(off_y + (v - min_v) * scale, 4)
        projected[name] = (cx, cy)

    meta = {
        "mode": mode.lower(),
        "scale": round(scale, 4),
        "box": [bx, by, bw, bh],
        "depth_angle_deg": float(depth_angle_deg),
        "foreshorten": float(foreshorten),
    }
    return projected, meta


def build_scene(
    doc: dict[str, Any],
    page_index: int,
    spec: dict[str, Any],
) -> dict[str, Any]:
    """Construct a complete metric-accurate geometry scene on a NoteRenderer page."""
    mode = str(spec.get("mode", "3d")).lower()
    proj_cfg = spec.get("projection") or {}
    box_raw = proj_cfg.get("box", [180.0, 520.0, 880.0, 680.0])
    box = (float(box_raw[0]), float(box_raw[1]), float(box_raw[2]), float(box_raw[3]))
    depth_angle_deg = float(proj_cfg.get("depth_angle_deg", 48.0))
    foreshorten = float(proj_cfg.get("foreshorten", 0.65))
    group_id = str(spec.get("group") or new_id("g", 10))

    raw_points = spec.get("points") or {}
    coords_map: dict[str, list[float]] = {}
    point_meta: dict[str, dict[str, Any]] = {}
    for name, val in raw_points.items():
        if isinstance(val, dict):
            coords = [float(c) for c in val["coords"]]
            coords_map[name] = coords
            point_meta[name] = {
                "label": str(val.get("label", name)),
                "show": bool(val.get("show", True)),
            }
        else:
            coords = [float(c) for c in val]
            coords_map[name] = coords
            point_meta[name] = {"label": str(name), "show": True}

    projected, proj_meta = project_3d_points(
        coords_map,
        box=box,
        depth_angle_deg=depth_angle_deg,
        foreshorten=foreshorten,
        mode=mode,
    )

    name_to_id: dict[str, str] = {}
    points_summary: dict[str, Any] = {}

    for name, (cx, cy) in projected.items():
        pm = point_meta[name]
        res = geo_mod.add_free_point(
            doc,
            page_index,
            x=cx,
            y=cy,
            label=pm["label"],
            show=pm["show"],
            group=group_id,
        )
        name_to_id[name] = res["id"]
        points_summary[name] = {"id": res["id"], "xy": [cx, cy]}

    def _ref(token: str) -> str:
        if token in name_to_id:
            return name_to_id[token]
        return token

    # Dynamic midpoints
    for mp in spec.get("midpoints") or []:
        p1_name, p2_name = mp["of"]
        m_name = str(mp.get("name") or mp.get("label") or f"M_{p1_name}{p2_name}")
        res = geo_mod.add_midpoint(
            doc,
            page_index,
            p1_id=_ref(p1_name),
            p2_id=_ref(p2_name),
            label=str(mp.get("label", m_name)),
            show=bool(mp.get("show", True)),
            ticks=int(mp.get("ticks", 0)),
            tick_size=float(mp.get("tick_size", 12.0)),
            tick_color=str(mp.get("tick_color", "#000000")),
            group=group_id,
        )
        name_to_id[m_name] = res["id"]
        points_summary[m_name] = {"id": res["id"], "xy": res["xy"]}

    # Dynamic medians
    for med in spec.get("medians") or []:
        v_name = med["from"]
        p1_name, p2_name = med["of"]
        m_name = str(med.get("mid_name") or med.get("mid_label") or f"M_{p1_name}{p2_name}")
        res = geo_mod.add_median(
            doc,
            page_index,
            vertex_id=_ref(v_name),
            p1_id=_ref(p1_name),
            p2_id=_ref(p2_name),
            mid_label=str(med.get("mid_label", m_name)),
            color=str(med.get("color", "#000000")),
            width=float(med.get("width", 2.0)),
            dashed=bool(med.get("dashed", False)),
            ticks=int(med.get("ticks", 1)),
            tick_color=str(med.get("tick_color", "#000000")),
            group=group_id,
        )
        mid_info = res["midpoint"]
        name_to_id[m_name] = mid_info["id"]
        points_summary[m_name] = {"id": mid_info["id"], "xy": mid_info["xy"]}

    # Edges
    edge_count = 0
    for ed in spec.get("edges") or []:
        p1_name, p2_name = ed["pts"]
        geo_mod.add_segment(
            doc,
            page_index,
            p1_id=_ref(p1_name),
            p2_id=_ref(p2_name),
            color=str(ed.get("color", "#000000")),
            width=float(ed.get("width", 2.2)),
            dashed=bool(ed.get("dashed", False)),
            group=group_id,
        )
        edge_count += 1

    # Circles
    circle_count = 0
    for circ in spec.get("circles") or []:
        geo_mod.add_circle(
            doc,
            page_index,
            center_id=_ref(circ["center"]),
            radius_pt_id=_ref(circ["radius_pt"]),
            color=str(circ.get("color", "#000000")),
            width=float(circ.get("width", 2.2)),
            dashed=bool(circ.get("dashed", False)),
            group=group_id,
        )
        circle_count += 1

    # Right-angle symbols
    ra_count = 0
    for ra in spec.get("right_angles") or []:
        geo_mod.add_right_angle(
            doc,
            page_index,
            vertex_id=_ref(ra["vertex"]),
            p1_id=_ref(ra["p1"]),
            p2_id=_ref(ra["p2"]),
            size=float(ra.get("size", 18.0)),
            color=str(ra.get("color", "#000000")),
            width=float(ra.get("width", 1.6)),
            group=group_id,
        )
        ra_count += 1

    # Tick marks
    tick_count = 0
    for tk in spec.get("ticks") or []:
        p1_name, p2_name = tk["pts"]
        geo_mod.add_tick(
            doc,
            page_index,
            p1_id=_ref(p1_name),
            p2_id=_ref(p2_name),
            count=int(tk.get("count", 1)),
            size=float(tk.get("size", 12.0)),
            gap=float(tk.get("gap", 6.0)),
            color=str(tk.get("color", "#000000")),
            width=float(tk.get("width", 1.8)),
            group=group_id,
        )
        tick_count += 1

    # Angle arcs
    arc_count = 0
    for arc in spec.get("angle_arcs") or []:
        geo_mod.add_angle_arc(
            doc,
            page_index,
            vertex_id=_ref(arc["vertex"]),
            p1_id=_ref(arc["p1"]),
            p2_id=_ref(arc["p2"]),
            radius=float(arc.get("radius", 34.0)),
            arcs=int(arc.get("arcs", 1)),
            arc_gap=float(arc.get("arc_gap", 7.0)),
            color=str(arc.get("color", "#1565c0")),
            width=float(arc.get("width", 1.8)),
        )
        arc_count += 1

    return {
        "page_index": page_index,
        "group": group_id,
        "projection": proj_meta,
        "points": points_summary,
        "counts": {
            "points": len(points_summary),
            "edges": edge_count,
            "circles": circle_count,
            "right_angles": ra_count,
            "ticks": tick_count,
            "angle_arcs": arc_count,
        },
    }
