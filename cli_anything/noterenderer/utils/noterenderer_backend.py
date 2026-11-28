"""Backend integration, portable per-machine configuration, and library discovery."""

from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from cli_anything.noterenderer.core.notebook import get_notebook_info, load_nrn
from cli_anything.noterenderer.core.session import _locked_save_json

DEFAULT_CLI_SUBDIR = "CLI"
DEFAULT_FILENAME_TEMPLATE = "notebook_{timestamp}.nrn"
DEFAULT_SAVE_MODE = "output_dir"
VALID_SAVE_MODES = ("output_dir", "cwd")
CONFIG_KEYS = ("library_dir", "output_dir", "save_mode", "filename_template", "exe_path")


def get_config_path() -> Path:
    """Return the per-machine user configuration file path."""
    env_cfg = os.environ.get("NOTERENDERER_CONFIG", "").strip()
    if env_cfg:
        return Path(env_cfg).expanduser()

    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", "") or (Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", "") or (Path.home() / ".config"))
    return base / "noterenderer" / "config.json"


def load_config() -> dict[str, Any]:
    """Load persisted user configuration (returns {} when missing or invalid)."""
    cfg_path = get_config_path()
    if not cfg_path.is_file():
        return {}
    try:
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return raw
    except Exception:
        pass
    return {}


def save_config(cfg: dict[str, Any]) -> Path:
    """Persist user configuration atomically with exclusive file locking."""
    cfg_path = get_config_path()
    _locked_save_json(cfg_path, cfg)
    return cfg_path


def normalize_config_key(key: str) -> str:
    """Normalize a config key (kebab-case or snake_case) and validate it."""
    norm = key.strip().lower().replace("-", "_")
    if norm not in CONFIG_KEYS:
        raise ValueError(
            f"Unknown config key {key!r}. Valid keys: {', '.join(CONFIG_KEYS)}"
        )
    return norm


def set_config_value(key: str, value: str) -> dict[str, Any]:
    """Set and validate a single configuration key, then return resolved config."""
    norm = normalize_config_key(key)
    val = str(value).strip()
    if not val:
        raise ValueError(f"Value for {norm!r} cannot be empty (use 'config unset {norm}' to clear).")

    if norm == "save_mode":
        val_lower = val.lower()
        if val_lower not in VALID_SAVE_MODES:
            raise ValueError(
                f"Invalid save_mode {value!r}. Must be one of: {', '.join(VALID_SAVE_MODES)}"
            )
        val = val_lower
    elif norm == "filename_template":
        if not val.lower().endswith(".nrn"):
            val = f"{val}.nrn"
    elif norm in ("library_dir", "output_dir", "exe_path"):
        val = str(Path(val).expanduser())

    cfg = load_config()
    cfg[norm] = val
    save_config(cfg)
    return get_resolved_config()


def unset_config_value(key: str) -> dict[str, Any]:
    """Remove a key from the persisted user configuration."""
    norm = normalize_config_key(key)
    cfg = load_config()
    cfg.pop(norm, None)
    save_config(cfg)
    return get_resolved_config()


def reset_config() -> dict[str, Any]:
    """Clear all persisted configuration overrides."""
    save_config({})
    return get_resolved_config()


def _detect_exe_candidates(cfg: dict[str, Any] | None = None) -> list[tuple[str, str]]:
    """Return ordered (source, path_str) candidates for NoteRenderer.exe."""
    config = cfg if cfg is not None else load_config()
    candidates: list[tuple[str, str]] = []

    env_exe = os.environ.get("NOTERENDERER_EXE", "").strip()
    if env_exe:
        candidates.append(("env", str(Path(env_exe).expanduser())))

    cfg_exe = str(config.get("exe_path", "") or "").strip()
    if cfg_exe:
        candidates.append(("config", str(Path(cfg_exe).expanduser())))

    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        candidates.append(("auto", str(Path(local_app) / "Programs" / "NoteRenderer" / "NoteRenderer.exe")))

    candidates.append(
        ("auto", str(Path.home() / "AppData" / "Local" / "Programs" / "NoteRenderer" / "NoteRenderer.exe"))
    )

    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Classes\NoteRenderer Notebook\shell\open\command",
            ) as key:
                cmd_val, _ = winreg.QueryValueEx(key, None)
                m = re.match(r'^\s*"([^"]+\.exe)"|^\s*([^\s]+\.exe)', str(cmd_val), re.I)
                if m:
                    candidates.append(("auto", m.group(1) or m.group(2)))
        except OSError:
            pass

    return candidates


def find_noterenderer_exe() -> str:
    """Locate NoteRenderer.exe via env var, config, standard AppData path, or Windows Registry."""
    for _, cand in _detect_exe_candidates():
        if cand and Path(cand).is_file():
            return str(Path(cand).resolve())

    raise RuntimeError(
        "NoteRenderer.exe not found. Set NOTERENDERER_EXE, run "
        "'noterender config set exe-path <path>', or install NoteRenderer to "
        r"%LOCALAPPDATA%\Programs\NoteRenderer\NoteRenderer.exe"
    )


def get_default_base_dir() -> Path:
    """Return D:\\NoteRenderer on Windows when D:\\ exists, else ~/Documents/NoteRenderer."""
    if os.name == "nt" and Path("D:\\").is_dir():
        return Path(r"D:\NoteRenderer")
    return Path.home() / "Documents" / "NoteRenderer"


def get_default_library_dir() -> Path:
    """Resolve the user's NoteRenderer notebook library folder (read-only discovery)."""
    env_dir = os.environ.get("NOTERENDERER_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser()

    cfg = load_config()
    cfg_dir = str(cfg.get("library_dir", "") or "").strip()
    if cfg_dir:
        return Path(cfg_dir).expanduser()

    return get_default_base_dir()


def get_save_mode() -> str:
    """Resolve the default bare-filename save mode ('output_dir' or 'cwd')."""
    env_mode = os.environ.get("NOTERENDERER_SAVE_MODE", "").strip().lower()
    if env_mode in VALID_SAVE_MODES:
        return env_mode

    cfg = load_config()
    cfg_mode = str(cfg.get("save_mode", "") or "").strip().lower()
    if cfg_mode in VALID_SAVE_MODES:
        return cfg_mode

    return DEFAULT_SAVE_MODE


def get_filename_template() -> str:
    """Resolve the filename template used when 'notebook new' omits '-o'."""
    env_tpl = os.environ.get("NOTERENDERER_FILENAME_TEMPLATE", "").strip()
    if env_tpl:
        return env_tpl if env_tpl.lower().endswith(".nrn") else f"{env_tpl}.nrn"

    cfg = load_config()
    cfg_tpl = str(cfg.get("filename_template", "") or "").strip()
    if cfg_tpl:
        return cfg_tpl if cfg_tpl.lower().endswith(".nrn") else f"{cfg_tpl}.nrn"

    return DEFAULT_FILENAME_TEMPLATE


def get_default_output_dir() -> Path:
    """Resolve the default output folder for CLI-created .nrn notebooks."""
    for env_key in ("NOTERENDERER_OUTPUT_DIR", "NOTERENDERER_CLI_DIR"):
        env_dir = os.environ.get(env_key, "").strip()
        if env_dir:
            return Path(env_dir).expanduser()

    cfg = load_config()
    cfg_out = str(cfg.get("output_dir", "") or "").strip()
    if cfg_out:
        return Path(cfg_out).expanduser()

    if get_save_mode() == "cwd":
        return Path.cwd()

    return get_default_library_dir() / DEFAULT_CLI_SUBDIR


# Backward-compatible alias
get_default_cli_dir = get_default_output_dir


def format_auto_filename(now: datetime | None = None) -> str:
    """Render a concrete .nrn filename from the configured filename template."""
    dt = now or datetime.now()
    tpl = get_filename_template()
    tokens = {
        "timestamp": dt.strftime("%Y-%m-%d_%H-%M-%S"),
        "date": dt.strftime("%Y-%m-%d"),
        "time": dt.strftime("%H-%M-%S"),
    }
    try:
        name = tpl.format(**tokens)
    except (KeyError, ValueError):
        name = f"notebook_{tokens['timestamp']}.nrn"
    if not name.lower().endswith(".nrn"):
        name = f"{name}.nrn"
    return name


def get_resolved_config() -> dict[str, Any]:
    """Return all configuration settings with their resolved values and sources."""
    cfg_path = get_config_path()
    cfg = load_config()

    # library_dir
    env_lib = os.environ.get("NOTERENDERER_DIR", "").strip()
    if env_lib:
        lib_val, lib_src = str(Path(env_lib).expanduser()), "env"
    elif str(cfg.get("library_dir", "") or "").strip():
        lib_val, lib_src = str(Path(str(cfg["library_dir"])).expanduser()), "config"
    else:
        lib_val, lib_src = str(get_default_base_dir()), "default"

    # save_mode
    env_mode = os.environ.get("NOTERENDERER_SAVE_MODE", "").strip().lower()
    cfg_mode = str(cfg.get("save_mode", "") or "").strip().lower()
    if env_mode in VALID_SAVE_MODES:
        mode_val, mode_src = env_mode, "env"
    elif cfg_mode in VALID_SAVE_MODES:
        mode_val, mode_src = cfg_mode, "config"
    else:
        mode_val, mode_src = DEFAULT_SAVE_MODE, "default"

    # output_dir
    env_out = os.environ.get("NOTERENDERER_OUTPUT_DIR", "").strip() or os.environ.get("NOTERENDERER_CLI_DIR", "").strip()
    cfg_out = str(cfg.get("output_dir", "") or "").strip()
    if env_out:
        out_val, out_src = str(Path(env_out).expanduser()), "env"
    elif cfg_out:
        out_val, out_src = str(Path(cfg_out).expanduser()), "config"
    elif mode_val == "cwd":
        out_val, out_src = str(Path.cwd()), "default(cwd)"
    else:
        out_val, out_src = str(Path(lib_val) / DEFAULT_CLI_SUBDIR), "default"

    # filename_template
    env_tpl = os.environ.get("NOTERENDERER_FILENAME_TEMPLATE", "").strip()
    cfg_tpl = str(cfg.get("filename_template", "") or "").strip()
    if env_tpl:
        tpl_val = env_tpl if env_tpl.lower().endswith(".nrn") else f"{env_tpl}.nrn"
        tpl_src = "env"
    elif cfg_tpl:
        tpl_val = cfg_tpl if cfg_tpl.lower().endswith(".nrn") else f"{cfg_tpl}.nrn"
        tpl_src = "config"
    else:
        tpl_val, tpl_src = DEFAULT_FILENAME_TEMPLATE, "default"

    # exe_path
    exe_val: str | None = None
    exe_src = "not_found"
    for src, cand in _detect_exe_candidates(cfg):
        if cand and Path(cand).is_file():
            exe_val = str(Path(cand).resolve())
            exe_src = src
            break
    if exe_val is None:
        env_exe = os.environ.get("NOTERENDERER_EXE", "").strip()
        cfg_exe = str(cfg.get("exe_path", "") or "").strip()
        if env_exe:
            exe_val, exe_src = env_exe, "env(missing)"
        elif cfg_exe:
            exe_val, exe_src = cfg_exe, "config(missing)"

    return {
        "config_file": str(cfg_path),
        "config_exists": cfg_path.is_file(),
        "settings": {
            "library_dir": {"value": lib_val, "source": lib_src},
            "output_dir": {"value": out_val, "source": out_src},
            "save_mode": {"value": mode_val, "source": mode_src},
            "filename_template": {"value": tpl_val, "source": tpl_src},
            "exe_path": {"value": exe_val, "source": exe_src},
        },
    }


def get_app_status() -> dict[str, Any]:
    """Return installation status of NoteRenderer.exe, config, and library directories."""
    exe_path: str | None = None
    exe_found = False
    error: str | None = None
    try:
        exe_path = find_noterenderer_exe()
        exe_found = True
    except RuntimeError as exc:
        error = str(exc)

    lib_dir = get_default_library_dir()
    out_dir = get_default_output_dir()
    return {
        "exe_found": exe_found,
        "exe_path": exe_path,
        "config_file": str(get_config_path()),
        "save_mode": get_save_mode(),
        "filename_template": get_filename_template(),
        "library_dir": str(lib_dir),
        "library_exists": lib_dir.is_dir(),
        "output_dir": str(out_dir),
        "output_exists": out_dir.is_dir(),
        "cli_output_dir": str(out_dir),
        "cli_output_exists": out_dir.is_dir(),
        "error": error,
    }


def open_in_noterenderer(nrn_path: str | Path) -> dict[str, Any]:
    """Launch NoteRenderer.exe with the specified .nrn file (non-blocking)."""
    target = Path(nrn_path).expanduser().resolve()
    if not target.is_file():
        raise FileNotFoundError(f"Notebook not found: {target}")
    exe = find_noterenderer_exe()
    creationflags = 0
    if os.name == "nt":
        creationflags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )
    proc = subprocess.Popen(
        [exe, str(target)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    return {
        "launched": True,
        "pid": proc.pid,
        "exe": exe,
        "file": str(target),
    }


def resolve_cli_nrn_path(raw: str | Path | None, *, for_create: bool = False) -> Path:
    """Resolve a notebook path, routing bare filenames to the configured output directory."""
    if raw is None:
        if for_create:
            return get_default_output_dir() / format_auto_filename()
        raise ValueError("No notebook path specified")

    raw_str = str(raw).strip()
    if not raw_str:
        if for_create:
            return resolve_cli_nrn_path(None, for_create=True)
        raise ValueError("No notebook path specified")

    p = Path(raw_str).expanduser()
    if for_create and p.suffix == "":
        p = p.with_suffix(".nrn")

    has_sep = ("/" in raw_str) or ("\\" in raw_str) or raw_str.startswith(".")
    is_bare = (not p.is_absolute()) and (len(p.parts) == 1) and (not has_sep)
    if is_bare:
        out_dir = get_default_output_dir()
        if for_create:
            return out_dir / p.name
        if p.is_file():
            return p
        if p.suffix == "" and p.with_suffix(".nrn").is_file():
            return p.with_suffix(".nrn")
        cand = out_dir / p.name
        if cand.is_file():
            return cand
        if p.suffix == "":
            cand_ext = out_dir / f"{p.name}.nrn"
            if cand_ext.is_file():
                return cand_ext
        if out_dir.is_dir():
            return cand
    return p


def list_library(library_dir: str | Path | None = None) -> list[dict[str, Any]]:
    """Read-only scan of all .nrn notebooks in the library folder."""
    root = Path(library_dir).expanduser() if library_dir else get_default_library_dir()
    if not root or not root.is_dir():
        return []

    entries: list[dict[str, Any]] = []
    for nrn in sorted(root.rglob("*.nrn")):
        rel = str(nrn.relative_to(root))
        size_bytes = nrn.stat().st_size
        row: dict[str, Any] = {
            "name": nrn.name,
            "relative_path": rel,
            "path": str(nrn),
            "size_bytes": size_bytes,
        }
        try:
            data = load_nrn(nrn)
            info = get_notebook_info(data)
            row.update(info["totals"])
            row["valid"] = info["valid"]
        except Exception as exc:
            row["valid"] = False
            row["error"] = str(exc)
        entries.append(row)
    return entries


def search_library(query: str, library_dir: str | Path | None = None) -> list[dict[str, Any]]:
    """Search .nrn notebooks by filename or problem title/TeX content (read-only)."""
    q = query.strip().lower()
    if not q:
        return []
    root = Path(library_dir).expanduser() if library_dir else get_default_library_dir()
    if not root or not root.is_dir():
        return []

    matches: list[dict[str, Any]] = []
    for nrn in sorted(root.rglob("*.nrn")):
        rel = str(nrn.relative_to(root))
        name_hit = q in rel.lower()
        snippets: list[dict[str, Any]] = []
        try:
            data = load_nrn(nrn)
            docs = [("Sheet 1", data["doc"])]
            for sh in data["doc"].get("sheets") or []:
                if isinstance(sh, dict) and isinstance(sh.get("doc"), dict):
                    docs.append((sh.get("name", "Sheet"), sh["doc"]))
            for sname, sdoc in docs:
                for p_idx, page in enumerate(sdoc.get("pages", [])):
                    for it in page.get("items", []):
                        if it.get("type") == "problem":
                            title = str(it.get("title", ""))
                            tex = str(it.get("tex", ""))
                            if q in title.lower() or q in tex.lower():
                                snippets.append(
                                    {
                                        "sheet": sname,
                                        "page": p_idx,
                                        "title": title,
                                        "snippet": tex[:160].replace("\n", " "),
                                    }
                                )
        except Exception:
            pass

        if name_hit or snippets:
            matches.append(
                {
                    "name": nrn.name,
                    "relative_path": rel,
                    "path": str(nrn),
                    "name_match": name_hit,
                    "problem_matches": len(snippets),
                    "snippets": snippets[:5],
                }
            )
    return matches
