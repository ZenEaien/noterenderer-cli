"""End-to-end and installed subprocess tests for cli_anything.noterenderer."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pymupdf
import pytest
from PIL import Image

from cli_anything.noterenderer.core import export, geometry, items, notebook
from cli_anything.noterenderer.core.schema import validate_envelope
from cli_anything.noterenderer.utils.noterenderer_backend import find_noterenderer_exe


def _resolve_cli(name: str) -> list[str]:
    """Resolve installed CLI command; falls back to python -m for dev.

    Set env CLI_ANYTHING_FORCE_INSTALLED=1 to require the installed command.
    """
    force = os.environ.get("CLI_ANYTHING_FORCE_INSTALLED", "").strip() == "1"
    path = shutil.which(name)
    if path:
        print(f"[_resolve_cli] Using installed command: {path}")
        return [path]
    if force:
        raise RuntimeError(f"{name} not found in PATH. Install with: pip install -e .")
    module = "cli_anything.noterenderer.noterenderer_cli"
    print(f"[_resolve_cli] Falling back to: {sys.executable} -m {module}")
    return [sys.executable, "-m", module]


def _make_sample_pdf(pdf_path: Path, pages: int = 2) -> bytes:
    with pymupdf.open() as doc:
        for i in range(pages):
            page = doc.new_page(width=595, height=842)
            page.insert_text((72, 100), f"NoteRenderer E2E PDF Page {i + 1}", fontsize=20)
            page.draw_rect(pymupdf.Rect(72, 140, 400, 260), color=(0.1, 0.3, 0.7), width=2)
        doc.save(str(pdf_path))
    return pdf_path.read_bytes()


def test_e2e_pdf_import_and_asset_roundtrip(tmp_path: Path):
    pdf_path = tmp_path / "sample.pdf"
    orig_bytes = _make_sample_pdf(pdf_path, pages=2)

    env = notebook.create_notebook()
    res = items.import_pdf(env["doc"], pdf_path, dpi=120, append=False)
    assert res["pages_imported"] == 2
    assert len(env["doc"]["pages"]) == 2
    assert env["doc"]["pages"][0]["items"][0]["bg"] is True
    assert env["doc"]["pages"][0]["items"][0]["w"] == 1240.0

    nrn_path = tmp_path / "with_pdf.nrn"
    notebook.save_nrn(env, nrn_path)
    assert nrn_path.read_bytes()[:2] == b"\x1f\x8b"

    reloaded = notebook.load_nrn(nrn_path)
    assert validate_envelope(reloaded)["valid"] is True

    assets_dir = tmp_path / "assets"
    extracted = export.export_assets(reloaded, assets_dir)
    assert len(extracted["pdfs"]) == 1
    extracted_pdf = Path(extracted["pdfs"][0])
    assert extracted_pdf.read_bytes() == orig_bytes
    print(f"\n  PDF notebook: {nrn_path} ({nrn_path.stat().st_size:,} bytes)")


def test_e2e_preview_render_and_problem_export(tmp_path: Path):
    env = notebook.create_notebook(paper="grid", paper_color="#fdf6e3")
    doc = env["doc"]
    items.add_problem(doc, 0, r"\begin{ex}Tìm $x$ sao cho $x^2 - 2x - 3 = 0$.\end{ex}", title="Câu 1")
    items.add_graph(doc, 0, ["x^2-2x-3:#d32f2f"], x=700, y=500, w=420, h=300, legend=True)
    geometry.add_polygon(doc, 0, [(180, 900), (480, 900), (330, 680)], labels=["A", "B", "C"])
    items.add_stroke(doc, 0, [(180, 1020), (320, 1040), (480, 1020)], color="#1565c0", width=3.5)

    nrn_path = tmp_path / "lesson.nrn"
    notebook.save_nrn(env, nrn_path)

    preview_png = tmp_path / "preview.png"
    r = export.render_page_preview(doc, 0, preview_png, scale=0.5)
    assert preview_png.is_file()
    raw = preview_png.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    with Image.open(preview_png) as im:
        assert im.size == (620, 877)
        arr = np.asarray(im)
        assert arr.std() > 5.0  # non-blank rendered content

    tex_out = tmp_path / "problems.tex"
    exp = export.export_problems(env, tex_out, fmt="tex")
    assert exp["problems"] == 1
    assert r"x^2 - 2x - 3 = 0" in tex_out.read_text(encoding="utf-8")
    print(f"\n  Preview PNG: {r['path']} ({r['size_bytes']:,} bytes)")


def test_e2e_real_user_notebook_compatibility(tmp_path: Path):
    sample_env = os.environ.get("NOTERENDERER_SAMPLE_NRN", "").strip()
    if not sample_env:
        pytest.skip("NOTERENDERER_SAMPLE_NRN not set on this machine")
    real_nrn = Path(sample_env).expanduser()
    if not real_nrn.is_file():
        pytest.skip("Sample user notebook not present on this machine")

    copy_nrn = tmp_path / "copy_real.nrn"
    shutil.copy2(real_nrn, copy_nrn)

    data = notebook.load_nrn(copy_nrn)
    assert validate_envelope(data)["valid"] is True
    orig_info = notebook.get_notebook_info(data)

    preview_png = tmp_path / "real_preview.png"
    res = export.render_page_preview(data["doc"], 0, preview_png, scale=0.5)
    assert preview_png.is_file()
    assert res["size_bytes"] > 1000

    resaved = tmp_path / "resaved_real.nrn"
    notebook.save_nrn(data, resaved)
    reloaded = notebook.load_nrn(resaved)
    assert notebook.get_notebook_info(reloaded)["totals"] == orig_info["totals"]


def test_e2e_backend_exe_present():
    try:
        exe = Path(find_noterenderer_exe())
    except RuntimeError:
        if os.environ.get("NOTERENDERER_REQUIRE_EXE", "").strip() == "1":
            raise
        pytest.skip("NoteRenderer.exe not installed on this machine")
    assert exe.is_file()
    with open(exe, "rb") as fp:
        assert fp.read(2) == b"MZ"


class TestCLISubprocess:
    CLI_BASE = _resolve_cli("noterender")

    def _run(
        self, args: list[str], check: bool = True, env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            self.CLI_BASE + args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=check,
            env=env,
        )

    def test_help_and_alias(self):
        r1 = self._run(["--help"])
        assert r1.returncode == 0
        assert "NoteRenderer CLI" in r1.stdout

        r2 = self._run(["--version"])
        assert r2.returncode == 0
        assert "1.1.0" in r2.stdout

        for alias_name in ("noterenderer", "cli-anything-noterenderer"):
            alias = shutil.which(alias_name)
            if alias:
                r3 = subprocess.run([alias, "--help"], capture_output=True, text=True, encoding="utf-8", check=True)
                assert "NoteRenderer CLI" in r3.stdout

    def test_app_status_json(self):
        r = self._run(["--json", "app", "status"])
        assert r.returncode == 0
        data = json.loads(r.stdout)
        assert "exe_found" in data
        assert "output_dir" in data
        assert "config_file" in data
        if data["exe_found"]:
            assert Path(data["exe_path"]).is_file()

    def test_full_cli_workflow_and_dry_run(self, tmp_path: Path):
        nrn = tmp_path / "cli_workflow.nrn"
        tex_file = tmp_path / "de.tex"
        tex_file.write_text(
            "\\begin{ex}\nGiải $x^2 - 4 = 0$.\n\\end{ex}\n\n\\begin{ex}\nVẽ đồ thị $y = x^2 - 2x - 3$.\n\\end{ex}\n",
            encoding="utf-8",
        )

        # 1. Create notebook
        r_new = self._run(["--json", "notebook", "new", "-o", str(nrn), "--paper", "grid", "--pages", "1"])
        assert json.loads(r_new.stdout)["created"] is True
        assert nrn.is_file()

        # 2. Import TeX problems
        r_imp = self._run(["--json", "-p", str(nrn), "problem", "import-tex", str(tex_file), "--per-page", "2"])
        d_imp = json.loads(r_imp.stdout)
        assert d_imp["imported"] == 2
        assert d_imp["saved"] is True

        # 3. Add graph & polygon
        r_g = self._run(["--json", "-p", str(nrn), "graph", "add", "--fn", "x^2-2x-3:#d32f2f", "--x", "700", "--y", "700"])
        assert json.loads(r_g.stdout)["saved"] is True

        r_geo = self._run([
            "--json", "-p", str(nrn), "geo", "add-polygon",
            "--points", "150,950;450,950;300,720", "--labels", "A,B,C",
        ])
        assert len(json.loads(r_geo.stdout)["points"]) == 3

        # 4. Dry-run add page must NOT persist
        r_dry = self._run(["--json", "--dry-run", "-p", str(nrn), "page", "add"])
        d_dry = json.loads(r_dry.stdout)
        assert d_dry["saved"] is False
        assert d_dry["dry_run"] is True

        r_info = self._run(["--json", "notebook", "info", str(nrn)])
        info = json.loads(r_info.stdout)
        assert info["totals"]["pages"] == 1
        assert info["totals"]["problems"] == 2
        assert info["totals"]["graphs"] == 1
        assert info["totals"]["geo_points"] == 3

        # 5. Export preview & problems
        png_out = tmp_path / "cli_preview.png"
        r_prev = self._run(["--json", "-p", str(nrn), "export", "preview", "--page", "0", "-o", str(png_out), "--scale", "0.5"])
        assert json.loads(r_prev.stdout)["rendered"] is True
        assert png_out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

        tex_out = tmp_path / "cli_exported.tex"
        r_exp = self._run(["--json", "-p", str(nrn), "export", "problems", "-o", str(tex_out)])
        assert json.loads(r_exp.stdout)["problems"] == 2
        assert tex_out.is_file()


    def test_cli_build_scene_and_dashed_preview(self, tmp_path: Path):
        nrn = tmp_path / "scene_test.nrn"
        spec_file = tmp_path / "scene.json"
        spec_file.write_text(
            json.dumps(
                {
                    "mode": "3d",
                    "points": {"A": [0, 0, 0], "B": [1, 0, 0], "C": [1, 2, 0], "D": [0, 2, 0], "S": [0.5, 0, 0.866]},
                    "midpoints": [{"name": "H", "of": ["A", "B"], "label": "H", "ticks": 1}],
                    "edges": [
                        {"pts": ["S", "B"], "dashed": False},
                        {"pts": ["S", "H"], "color": "#d32f2f", "dashed": True},
                    ],
                    "right_angles": [{"vertex": "H", "p1": "S", "p2": "B", "size": 16, "color": "#d32f2f"}],
                    "angle_arcs": [{"vertex": "C", "p1": "S", "p2": "H", "radius": 38, "arcs": 1}],
                }
            ),
            encoding="utf-8",
        )

        self._run(["--json", "notebook", "new", "-o", str(nrn)])
        r_scene = self._run(["--json", "-p", str(nrn), "geo", "build-scene", "--spec-file", str(spec_file)])
        d_scene = json.loads(r_scene.stdout)
        assert d_scene["saved"] is True
        assert d_scene["counts"]["right_angles"] == 1
        assert d_scene["counts"]["angle_arcs"] == 1

        png_out = tmp_path / "scene_preview.png"
        r_prev = self._run(["--json", "-p", str(nrn), "export", "preview", "-o", str(png_out), "--scale", "0.5"])
        assert json.loads(r_prev.stdout)["rendered"] is True
        assert png_out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    def test_cli_config_commands(self, tmp_path: Path):
        cfg_file = tmp_path / "user_config.json"
        env = {**os.environ, "NOTERENDERER_CONFIG": str(cfg_file)}
        for var in ("NOTERENDERER_DIR", "NOTERENDERER_OUTPUT_DIR", "NOTERENDERER_CLI_DIR", "NOTERENDERER_SAVE_MODE"):
            env.pop(var, None)

        custom_out = tmp_path / "MyOut"
        r_set = self._run(["--json", "config", "set", "output-dir", str(custom_out)], env=env)
        d_set = json.loads(r_set.stdout)
        assert d_set["config_exists"] is True
        assert d_set["settings"]["output_dir"]["value"] == str(custom_out)
        assert d_set["settings"]["output_dir"]["source"] == "config"

        r_show = self._run(["--json", "config", "show"], env=env)
        assert json.loads(r_show.stdout)["settings"]["output_dir"]["value"] == str(custom_out)

        r_unset = self._run(["--json", "config", "unset", "output-dir"], env=env)
        assert json.loads(r_unset.stdout)["settings"]["output_dir"]["source"] == "default"

        r_reset = self._run(["--json", "config", "reset"], env=env)
        assert json.loads(r_reset.stdout)["settings"]["library_dir"]["source"] == "default"

    def test_cli_presets_constructions_and_default_cli_dir(self, tmp_path: Path):
        cli_dir = tmp_path / "CLI_OUT"
        cfg_file = tmp_path / "user_config.json"
        env = {
            **os.environ,
            "NOTERENDERER_CONFIG": str(cfg_file),
            "NOTERENDERER_OUTPUT_DIR": str(cli_dir),
        }

        # 1. Omitted -o creates timestamped file inside NOTERENDERER_OUTPUT_DIR
        r_auto = self._run(["--json", "notebook", "new"], env=env)
        d_auto = json.loads(r_auto.stdout)
        assert d_auto["created"] is True
        assert Path(d_auto["path"]).parent == cli_dir.resolve()
        assert Path(d_auto["path"]).name.startswith("notebook_")
        assert Path(d_auto["path"]).is_file()

        # 2. Bare filename -o demo_cli.nrn routes to NOTERENDERER_CLI_DIR
        r_bare = self._run(["--json", "notebook", "new", "-o", "demo_cli.nrn"], env=env)
        d_bare = json.loads(r_bare.stdout)
        target_nrn = cli_dir / "demo_cli.nrn"
        assert Path(d_bare["path"]) == target_nrn.resolve()
        assert target_nrn.is_file()

        # 3. preset-list returns all 45 tools
        r_list = self._run(["--json", "geo", "preset-list"], env=env)
        d_list = json.loads(r_list.stdout)
        assert d_list["count"] == 45

        # 4. geo draw + geo construct with bare -p filename and point labels
        r_draw = self._run(
            ["--json", "-p", "demo_cli.nrn", "geo", "draw", "pyramid-parallelogram-sa"],
            env=env,
        )
        d_draw = json.loads(r_draw.stdout)
        assert d_draw["saved"] is True
        assert d_draw["preset"] == "pyramid-parallelogram-sa"

        r_circ = self._run(
            ["--json", "-p", "demo_cli.nrn", "geo", "construct", "circumcircle", "A", "B", "C", "--label", "O_base"],
            env=env,
        )
        assert json.loads(r_circ.stdout)["circle"]["kind"] == "circle"

        r_alt = self._run(
            ["--json", "-p", "demo_cli.nrn", "geo", "construct", "altitude", "S", "B", "C", "--foot-label", "K"],
            env=env,
        )
        assert json.loads(r_alt.stdout)["foot"]["label"] == "K"

        # 5. inspect-schema + export preview
        r_insp = self._run(["--json", "geo", "inspect-schema", "demo_cli.nrn"], env=env)
        d_insp = json.loads(r_insp.stdout)
        assert set(d_insp["point_def_types"]) == {"free", "vec"}
        assert set(d_insp["shape_kinds"]) == {"circle", "segment"}

        png_out = tmp_path / "cli_preset_preview.png"
        r_prev = self._run(
            ["--json", "-p", "demo_cli.nrn", "export", "preview", "-o", str(png_out), "--scale", "0.4"],
            env=env,
        )
        assert json.loads(r_prev.stdout)["rendered"] is True
        assert png_out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
