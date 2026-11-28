"""Unit tests for cli_anything.noterenderer core modules."""

from __future__ import annotations

import gzip
import json
import os
from pathlib import Path

import pytest
from PIL import Image

from cli_anything.noterenderer.core import geometry, items, notebook, schema
from cli_anything.noterenderer.core.session import Session, _locked_save_json


# ── schema ────────────────────────────────────────────────────────────


def test_new_id_uniqueness_and_prefix():
    ids = {schema.new_id("p", 5) for _ in range(50)}
    assert len(ids) == 50
    assert all(i.startswith("p") for i in ids)


def test_validate_envelope_valid_and_invalid():
    env = notebook.create_notebook(paper="grid", page_count=2)
    assert schema.validate_envelope(env)["valid"] is True

    bad_format = {"format": "Other", "version": 1, "doc": {"pages": []}}
    res = schema.validate_envelope(bad_format)
    assert res["valid"] is False
    assert any("format" in e for e in res["errors"])

    bad_pages = {"format": "NoteRenderer", "version": 1, "doc": {"pages": [{"items": [{"x": 0}]}]}}
    res2 = schema.validate_envelope(bad_pages)
    assert res2["valid"] is False
    assert any("missing 'type'" in e for e in res2["errors"])


# ── notebook, sheets, pages ───────────────────────────────────────────


def test_notebook_save_load_preserves_unknown_fields(tmp_path: Path):
    env = notebook.create_notebook(paper="dotted", paper_color="#fdf6e3")
    env["customTop"] = "keep-me"
    env["doc"]["customDoc"] = {"nested": 42}
    env["doc"]["pages"][0]["customPage"] = [1, 2, 3]

    out = tmp_path / "test_note.nrn"
    notebook.save_nrn(env, out)
    assert out.read_bytes()[:2] == b"\x1f\x8b"

    loaded = notebook.load_nrn(out)
    assert loaded["customTop"] == "keep-me"
    assert loaded["doc"]["customDoc"] == {"nested": 42}
    assert loaded["doc"]["pages"][0]["customPage"] == [1, 2, 3]
    assert loaded["doc"]["paperColor"] == "#fdf6e3"


def test_sheet_crud_and_resolution():
    env = notebook.create_notebook(sheet_name="Main")
    assert len(notebook.list_sheets(env)) == 1

    added = notebook.add_sheet(env, "Solutions", paper="lined", page_count=2)
    assert added["index"] == 1
    assert len(notebook.list_sheets(env)) == 2

    assert notebook.get_sheet_doc(env, 0)["sheetName"] == "Main"
    assert notebook.get_sheet_doc(env, "Main")["sheetName"] == "Main"
    assert len(notebook.get_sheet_doc(env, 1)["pages"]) == 2
    assert len(notebook.get_sheet_doc(env, "Solutions")["pages"]) == 2
    assert len(notebook.get_sheet_doc(env, added["id"])["pages"]) == 2

    notebook.rename_sheet(env, "Solutions", "Lời giải")
    assert notebook.get_sheet_doc(env, "Lời giải")["sheetName"] == "Lời giải"

    with pytest.raises(ValueError):
        notebook.remove_sheet(env, 0)

    removed = notebook.remove_sheet(env, 1)
    assert removed["name"] == "Lời giải"
    assert len(notebook.list_sheets(env)) == 1


def test_page_crud_and_paper_settings():
    env = notebook.create_notebook(page_count=1)
    doc = env["doc"]
    p2 = notebook.add_page(doc, height=1600.0)
    assert p2["total_pages"] == 2
    assert notebook.list_pages(doc)[1]["height"] == 1600.0

    notebook.resize_page(doc, 1, 0)
    assert notebook.list_pages(doc)[1]["height"] is None

    items.add_stroke(doc, 0, [(10, 20), (30, 40)])
    cleared = notebook.clear_page(doc, 0)
    assert cleared["cleared"]["strokes"] == 1

    notebook.remove_page(doc, 1)
    assert len(doc["pages"]) == 1
    with pytest.raises(ValueError):
        notebook.remove_page(doc, 0)

    paper_res = notebook.set_paper(doc, paper="cornell", spacing=32, paper_color="#ffffff")
    assert paper_res["paper"] == "cornell"
    assert paper_res["spacing"] == 32


# ── items & strokes ───────────────────────────────────────────────────


def test_problem_add_auto_stack_and_update(tmp_path: Path):
    img_path = tmp_path / "fig.png"
    Image.new("RGB", (200, 100), "#ff5500").save(img_path)

    env = notebook.create_notebook()
    doc = env["doc"]
    p1 = items.add_problem(doc, 0, r"\begin{ex}Câu hỏi 1\end{ex}", title="Câu 1", figs=[str(img_path)])
    p2 = items.add_problem(doc, 0, r"\begin{ex}Câu hỏi 2\end{ex}", title="Câu 2")

    assert p1["y"] == 24.0
    assert p2["y"] > p1["y"] + p1["h"]
    assert p1["figs"] == 1

    upd = items.update_problem(doc, 0, p1["id"], title="Câu 1 (Mới)")
    assert upd["title"] == "Câu 1 (Mới)"

    rem = items.remove_item(doc, 0, p2["id"])
    assert rem["removed"] is True
    assert len(items.list_items(doc, 0, "problem")) == 1


def test_import_tex_problems_splits_blocks():
    tex = r"""
\begin{ex}
Tính $\int_0^1 x^2\,dx$.
\end{ex}

\begin{ex}
Giải phương trình $x^2 - 5x + 6 = 0$.
\end{ex}

\begin{ex}
Tìm cực trị của $y = x^3 - 3x$.
\end{ex}
"""
    env = notebook.create_notebook(page_count=1)
    res = items.import_tex_problems(env["doc"], tex, per_page=2, title_prefix="Bài")
    assert res["imported"] == 3
    assert len(env["doc"]["pages"]) == 2
    assert res["items"][0]["title"] == "Bài 1"
    assert res["items"][2]["page_index"] == 1


def test_graph_add_and_validation():
    env = notebook.create_notebook()
    g = items.add_graph(env["doc"], 0, ["x^2-2x-3", "sin(x):#1565c0"], xmin=-5, xmax=5, ymin=-5, ymax=5)
    assert len(g["fns"]) == 2
    assert g["fns"][1]["color"] == "#1565c0"

    with pytest.raises(ValueError):
        items.add_graph(env["doc"], 0, ["x"], xmin=5, xmax=1)


def test_image_add_and_strokes(tmp_path: Path):
    img_path = tmp_path / "photo.png"
    Image.new("RGB", (1600, 800), "#336699").save(img_path)

    env = notebook.create_notebook()
    im = items.add_image(env["doc"], 0, img_path)
    assert im["w"] == pytest.approx(1000.0)
    assert im["h"] == pytest.approx(500.0)

    s1 = items.add_stroke(env["doc"], 0, [(10, 10), (50, 50, 0.8)], kind="highlighter", color="#ffee58")
    assert s1["point_count"] == 2
    assert len(items.list_strokes(env["doc"], 0)) == 1
    assert items.clear_strokes(env["doc"], 0)["cleared_strokes"] == 1

    with pytest.raises(ValueError):
        items.add_stroke(env["doc"], 0, [10.0])


# ── geometry ──────────────────────────────────────────────────────────


def test_geometry_points_vec_shapes_and_polygon():
    env = notebook.create_notebook()
    doc = env["doc"]

    o = geometry.add_free_point(doc, 0, 100, 100, label="O")
    r = geometry.add_free_point(doc, 0, 200, 100, label="R")
    t = geometry.add_vec_point(doc, 0, o["id"], o["id"], r["id"], k=1.0, perp=True, label="T")

    pts = doc["pages"][0]["geo"]["points"]
    assert geometry.resolve_point_xy(pts, t["id"]) == pytest.approx((100.0, 200.0))

    geometry.add_segment(doc, 0, o["id"], r["id"], dashed=True)
    geometry.add_circle(doc, 0, o["id"], r["id"])
    geometry.add_cap(doc, 0, o["id"], r["id"], t["id"])

    poly = geometry.add_polygon(doc, 0, [(300, 300), (450, 300), (375, 420)], labels=["A", "B", "C"])
    assert len(poly["points"]) == 3
    assert len(poly["segments"]) == 3

    listed = geometry.list_geo(doc, 0)
    assert len(listed["points"]) == 6
    assert len(listed["shapes"]) == 6

    with pytest.raises(KeyError):
        geometry.add_segment(doc, 0, "missing", r["id"])

    cleared = geometry.clear_geo(doc, 0)
    assert cleared["cleared"]["points"] == 6


# ── session & locking ─────────────────────────────────────────────────


def test_session_undo_redo_dry_run_and_lock(tmp_path: Path):
    target = tmp_path / "sess.nrn"
    sess = Session()
    sess.new(path=target)
    sess.save()
    assert target.is_file()

    sess.snapshot("add page")
    notebook.add_page(sess.ensure_open()["doc"])
    assert len(sess.ensure_open()["doc"]["pages"]) == 2

    sess.undo()
    assert len(sess.ensure_open()["doc"]["pages"]) == 1

    sess.redo()
    assert len(sess.ensure_open()["doc"]["pages"]) == 2

    # dry-run must not overwrite disk file
    sess.dry_run = True
    res = sess.save()
    assert res["saved"] is False
    assert res["dry_run"] is True
    on_disk = notebook.load_nrn(target)
    assert len(on_disk["doc"]["pages"]) == 1

    lock_json = tmp_path / "lock_test.json"
    _locked_save_json(lock_json, {"ok": True, "n": 7})
    assert json.loads(lock_json.read_text(encoding="utf-8")) == {"ok": True, "n": 7}


def test_geometry_notation_and_3d_scene_proportions():
    import math
    from cli_anything.noterenderer.core import geometry3d

    env = notebook.create_notebook()
    doc = env["doc"]

    spec = {
        "mode": "3d",
        "projection": {"box": [200, 520, 840, 540], "depth_angle_deg": 48, "foreshorten": 0.65},
        "points": {
            "A": [0, 0, 0],
            "B": [1, 0, 0],
            "C": [1, 2, 0],
            "D": [0, 2, 0],
            "S": [0.5, 0, math.sqrt(3) / 2],
        },
        "midpoints": [
            {"name": "H", "of": ["A", "B"], "label": "H", "ticks": 1},
            {"name": "M", "of": ["S", "D"], "label": "M", "ticks": 2},
        ],
        "medians": [
            {"from": "C", "of": ["A", "D"], "mid_name": "N", "mid_label": "N", "ticks": 3, "dashed": True}
        ],
        "edges": [
            {"pts": ["S", "B"], "dashed": False},
            {"pts": ["A", "D"], "dashed": True},
        ],
        "right_angles": [
            {"vertex": "H", "p1": "S", "p2": "B", "size": 16, "color": "#d32f2f"},
            {"vertex": "A", "p1": "B", "p2": "D", "size": 18, "color": "#000000"},
        ],
        "angle_arcs": [
            {"vertex": "C", "p1": "S", "p2": "H", "radius": 40, "arcs": 1, "color": "#1565c0"},
        ],
    }

    res = geometry3d.build_scene(doc, 0, spec)
    assert res["counts"]["right_angles"] == 2
    assert res["counts"]["angle_arcs"] == 1
    assert res["counts"]["points"] == 8  # A,B,C,D,S,H,M,N

    # Verify true metric ratio: |SH| / |AD| == sqrt(3) / 4
    pts = res["points"]
    sx, sy = pts["S"]["xy"]
    hx, hy = pts["H"]["xy"]
    ax, ay = pts["A"]["xy"]
    dx, dy = pts["D"]["xy"]
    sh_len = math.hypot(sx - hx, sy - hy)
    ad_len = math.hypot(dx - ax, dy - ay)
    assert sh_len / ad_len == pytest.approx(math.sqrt(3) / 4, rel=1e-3)

    # Verify angle arc created a stroke and right angles created hidden helper points
    assert len(doc["pages"][0]["strokes"]) == 1
    hidden = [pt for pt in doc["pages"][0]["geo"]["points"].values() if not pt.get("show", True)]
    assert len(hidden) > 0


def test_default_cli_path_resolution_and_config(tmp_path: Path, monkeypatch):
    from cli_anything.noterenderer.utils import noterenderer_backend as backend

    cfg_file = tmp_path / "config.json"
    monkeypatch.setenv("NOTERENDERER_CONFIG", str(cfg_file))
    for var in (
        "NOTERENDERER_DIR",
        "NOTERENDERER_OUTPUT_DIR",
        "NOTERENDERER_CLI_DIR",
        "NOTERENDERER_SAVE_MODE",
        "NOTERENDERER_FILENAME_TEMPLATE",
    ):
        monkeypatch.delenv(var, raising=False)

    # 1. Portable defaults without env or config overrides
    expected_base = backend.get_default_base_dir()
    assert backend.get_default_library_dir() == expected_base
    assert backend.get_default_output_dir() == expected_base / "CLI"
    if os.name == "nt" and Path("D:\\").is_dir():
        assert expected_base == Path(r"D:\NoteRenderer")
    else:
        assert expected_base == Path.home() / "Documents" / "NoteRenderer"
    assert backend.get_save_mode() == "output_dir"
    assert backend.get_filename_template() == "notebook_{timestamp}.nrn"

    # Also verify fallback branch when D:\ is absent
    orig_is_dir = Path.is_dir
    with monkeypatch.context() as m:
        m.setattr(Path, "is_dir", lambda self: False if str(self) == "D:\\" else orig_is_dir(self))
        assert backend.get_default_base_dir() == Path.home() / "Documents" / "NoteRenderer"

    # 2. Config file persistence & precedence: config > default
    lib_dir = tmp_path / "MyNotes"
    out_dir = tmp_path / "CustomOut"
    backend.set_config_value("library-dir", str(lib_dir))
    backend.set_config_value("output-dir", str(out_dir))
    backend.set_config_value("filename-template", "lesson_{date}.nrn")
    assert cfg_file.is_file()
    assert backend.get_default_library_dir() == lib_dir
    assert backend.get_default_output_dir() == out_dir

    p_auto = backend.resolve_cli_nrn_path(None, for_create=True)
    assert p_auto.parent == out_dir
    assert p_auto.name.startswith("lesson_") and p_auto.suffix == ".nrn"

    # 3. save_mode = cwd when output_dir is unset
    backend.unset_config_value("output-dir")
    backend.set_config_value("save-mode", "cwd")
    assert backend.get_save_mode() == "cwd"
    assert backend.get_default_output_dir() == Path.cwd()

    # 4. Env var overrides config file
    env_dir = tmp_path / "EnvOut"
    monkeypatch.setenv("NOTERENDERER_OUTPUT_DIR", str(env_dir))
    assert backend.get_default_output_dir() == env_dir

    p_bare = backend.resolve_cli_nrn_path("lesson", for_create=True)
    assert p_bare == env_dir / "lesson.nrn"

    # Explicit ./ stays relative, absolute stays absolute
    p_dot = backend.resolve_cli_nrn_path("./local.nrn", for_create=True)
    assert p_dot == Path("./local.nrn")
    abs_target = tmp_path / "sub" / "exact.nrn"
    assert backend.resolve_cli_nrn_path(str(abs_target), for_create=True) == abs_target

    # Lookup resolves bare filename from output_dir when not in CWD
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / "demo.nrn").write_bytes(b"placeholder")
    assert backend.resolve_cli_nrn_path("demo.nrn", for_create=False) == env_dir / "demo.nrn"

    # 5. Reset restores portable defaults
    reset_res = backend.reset_config()
    assert reset_res["settings"]["library_dir"]["source"] == "default"
    assert reset_res["settings"]["save_mode"]["value"] == "output_dir"


def test_all_45_presets_render_and_validate(tmp_path: Path):
    from cli_anything.noterenderer.core import export, presets

    assert len(presets.PRESET_CATALOG) == 45
    assert len(presets.list_presets("lines")) == 4
    assert len(presets.list_presets("plane")) == 19
    assert len(presets.list_presets("solid")) == 22

    for idx, (slug, meta) in enumerate(presets.PRESET_CATALOG.items()):
        assert "name" in meta and meta["name"]
        assert "description" in meta and meta["description"]
        assert "vi_name" not in meta
        env = notebook.create_notebook()
        doc = env["doc"]
        res = presets.draw_preset(doc, 0, slug, x=300, y=500, w=420, h=340)
        assert res["preset"] == slug
        assert res["shape_count"] + res["stroke_count"] > 0
        assert schema.validate_envelope(env)["valid"] is True

        png_out = tmp_path / f"preset_{idx}_{slug}.png"
        prev = export.render_page_preview(doc, 0, png_out, scale=0.25)
        assert prev["rendered"] is True
        assert png_out.is_file() and png_out.stat().st_size > 200


def test_constructions_label_resolution_and_schema_inspector():
    import math
    from cli_anything.noterenderer.core import presets

    env = notebook.create_notebook()
    doc = env["doc"]

    # Draw triangle by coordinates with known labels A, B, C
    geometry.add_polygon(doc, 0, [(200.0, 600.0), (600.0, 600.0), (200.0, 300.0)], labels=["A", "B", "C"])

    # Label resolution works & ambiguous label raises ValueError
    div = geometry.add_divide_segment(doc, 0, "A", "B", n=3, label_prefix="M", ticks=1)
    assert len(div["points"]) == 2
    assert div["points"][0]["xy"] == pytest.approx([333.3333, 600.0], rel=1e-3)

    alt = geometry.add_altitude(doc, 0, "C", "A", "B", foot_label="H")
    assert alt["foot"]["xy"] == pytest.approx([200.0, 600.0], rel=1e-3)

    par = geometry.add_parallel(doc, 0, "C", "A", "B")
    assert len(par["endpoints"]) == 2

    perp = geometry.add_perpendicular(doc, 0, "B", "A", "C")
    assert len(perp["endpoints"]) == 2

    bis = geometry.add_angle_bisector(doc, 0, "A", "B", "C", label="D", to_opposite=True)
    # AB=400, AC=300 -> k = 400/700 along B->C
    assert bis["point"]["xy"][0] == pytest.approx(600.0 + (4.0 / 7.0) * (200.0 - 600.0), rel=1e-3)

    inter = geometry.add_intersection(doc, 0, "A", "C", "B", "D", label="I")
    assert inter["xy"] is not None

    # Triangle centers (A=(200,600), B=(600,600), C=(200,300) is 3-4-5 right triangle at A)
    cen = geometry.add_triangle_center(doc, 0, "A", "B", "C", "centroid", label="G")
    assert (cen["center"]["x"], cen["center"]["y"]) == pytest.approx((1000.0 / 3.0, 500.0), rel=1e-3)

    orth = geometry.add_triangle_center(doc, 0, "A", "B", "C", "orthocenter", label="Ht")
    assert (orth["center"]["x"], orth["center"]["y"]) == pytest.approx((200.0, 600.0), rel=1e-3)

    circ = geometry.add_triangle_center(doc, 0, "A", "B", "C", "circumcircle", label="O_c")
    assert (circ["center"]["x"], circ["center"]["y"]) == pytest.approx((400.0, 450.0), rel=1e-3)
    assert circ["circle"]["kind"] == "circle"

    inc = geometry.add_triangle_center(doc, 0, "A", "B", "C", "incircle", label="I_c")
    # Inradius of 300-400-500 triangle is (300+400-500)/2 = 100 -> I_c = (300, 500)
    assert (inc["center"]["x"], inc["center"]["y"]) == pytest.approx((300.0, 500.0), rel=1e-3)
    assert inc["circle"]["kind"] == "circle"

    # Transformations
    rp = geometry.add_reflect_point(doc, 0, "B", "A", label="B_sym")
    assert rp["xy"] == pytest.approx([-200.0, 600.0], rel=1e-3)

    rl = geometry.add_reflect_line(doc, 0, "B", "A", "C", label="B_ax")
    assert (rl["x"], rl["y"]) == pytest.approx((-200.0, 600.0), rel=1e-3)

    tr = geometry.add_translate_point(doc, 0, "C", "A", "B", label="C_tr")
    assert tr["xy"] == pytest.approx([600.0, 300.0], rel=1e-3)

    rot = geometry.add_rotate_point(doc, 0, "B", "A", deg=90.0, label="B_rot")
    assert (rot["x"], rot["y"]) == pytest.approx((200.0, 200.0), rel=1e-3)

    hom = geometry.add_homothety_point(doc, 0, "B", "A", k=0.5, label="B_hom")
    assert hom["xy"] == pytest.approx([400.0, 600.0], rel=1e-3)

    # Point A is ON the circumcircle -> 1 tangent; interior point G -> raises ValueError
    on_circ = geometry.add_circle_tangents(doc, 0, "A", "O_c", "A")
    assert len(on_circ["segments"]) == 1
    with pytest.raises(ValueError):
        geometry.add_circle_tangents(doc, 0, "G", "O_c", "A")

    ext = geometry.add_free_point(doc, 0, 900.0, 450.0, label="P_ext")
    tang = geometry.add_circle_tangents(doc, 0, ext["id"], "O_c", "A", labels=("T1", "T2"))
    assert len(tang["segments"]) == 2
    assert len(tang["tangent_points"]) == 2

    # Spherical cap + inspect_geo_schema
    presets.draw_preset(doc, 0, "spherical-cap", x=700, y=300, w=200, h=150)
    # Duplicate label check ('A' vs added duplicate 'A')
    geometry.add_free_point(doc, 0, 10, 10, label="DUP")
    geometry.add_free_point(doc, 0, 20, 20, label="DUP")
    with pytest.raises(ValueError):
        geometry.add_segment(doc, 0, "DUP", "B")

    insp = geometry.inspect_geo_schema(env)
    assert set(insp["point_def_types"]) == {"free", "vec"}
    assert set(insp["shape_kinds"]) == {"cap", "circle", "segment"}
    assert math.isfinite(insp["total_points"]) and insp["total_points"] > 0
