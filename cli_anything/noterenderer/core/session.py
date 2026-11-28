"""Session management with undo/redo snapshots and locked JSON persistence."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any

from cli_anything.noterenderer.core.notebook import create_notebook, load_nrn, save_nrn


def _locked_save_json(path: str | Path, payload: dict[str, Any]) -> None:
    """Write JSON atomically using exclusive file locking (Windows msvcrt / POSIX fcntl)."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text("{}", encoding="utf-8")

    with open(p, "r+", encoding="utf-8") as f:
        if os.name == "nt":
            import msvcrt

            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
            try:
                f.seek(0)
                f.truncate(0)
                json.dump(payload, f, ensure_ascii=False, indent=2)
                f.flush()
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                f.seek(0)
                f.truncate(0)
                json.dump(payload, f, ensure_ascii=False, indent=2)
                f.flush()
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


class Session:
    """In-memory and file-backed session with undo/redo and dry-run support."""

    def __init__(
        self,
        project_path: str | Path | None = None,
        dry_run: bool = False,
        max_undo: int = 50,
    ) -> None:
        self.project_path: Path | None = Path(project_path) if project_path else None
        self.dry_run = dry_run
        self.max_undo = max_undo
        self.data: dict[str, Any] | None = None
        self.undo_stack: list[tuple[str, dict[str, Any]]] = []
        self.redo_stack: list[tuple[str, dict[str, Any]]] = []
        self.history_log: list[str] = []
        self.modified = False

        if self.project_path and self.project_path.is_file():
            self.data = load_nrn(self.project_path)

    def ensure_open(self) -> dict[str, Any]:
        """Return active notebook data or raise a clear error."""
        if self.data is None:
            if self.project_path is not None:
                self.data = load_nrn(self.project_path)
            else:
                raise RuntimeError(
                    "No active notebook. Pass --project <file.nrn> or run 'notebook new -o <file.nrn>'."
                )
        return self.data

    def new(self, path: str | Path | None = None, **kwargs: Any) -> dict[str, Any]:
        """Create a new notebook in the session."""
        self.data = create_notebook(**kwargs)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.history_log.append("notebook new")
        self.modified = True
        if path:
            self.project_path = Path(path)
        return self.data

    def open(self, path: str | Path) -> dict[str, Any]:
        """Load an existing .nrn notebook into the session."""
        self.project_path = Path(path)
        self.data = load_nrn(self.project_path)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.history_log.append(f"notebook open {self.project_path.name}")
        self.modified = False
        return self.data

    def snapshot(self, label: str = "mutation") -> None:
        """Capture an undo snapshot before applying a mutation."""
        data = self.ensure_open()
        self.undo_stack.append((label, copy.deepcopy(data)))
        if len(self.undo_stack) > self.max_undo:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self.history_log.append(label)
        self.modified = True

    def undo(self) -> dict[str, Any]:
        """Restore the previous notebook snapshot."""
        if not self.undo_stack:
            raise RuntimeError("Nothing to undo")
        current = copy.deepcopy(self.ensure_open())
        label, prev = self.undo_stack.pop()
        self.redo_stack.append((label, current))
        self.data = prev
        self.modified = True
        self.history_log.append(f"undo: {label}")
        return {"undone": label, "undo_depth": len(self.undo_stack), "redo_depth": len(self.redo_stack)}

    def redo(self) -> dict[str, Any]:
        """Re-apply an undone snapshot."""
        if not self.redo_stack:
            raise RuntimeError("Nothing to redo")
        current = copy.deepcopy(self.ensure_open())
        label, nxt = self.redo_stack.pop()
        self.undo_stack.append((label, current))
        self.data = nxt
        self.modified = True
        self.history_log.append(f"redo: {label}")
        return {"redone": label, "undo_depth": len(self.undo_stack), "redo_depth": len(self.redo_stack)}

    def save(self, path: str | Path | None = None) -> dict[str, Any]:
        """Save the active notebook unless --dry-run is active."""
        data = self.ensure_open()
        target = Path(path) if path else self.project_path
        if target is None:
            raise RuntimeError("No output path specified for save")
        if self.dry_run:
            return {"saved": False, "dry_run": True, "path": str(target)}
        saved_path = save_nrn(data, target)
        self.project_path = Path(saved_path)
        self.modified = False
        self._write_session_state()
        return {"saved": True, "dry_run": False, "path": saved_path}

    def auto_save(self) -> dict[str, Any]:
        """Auto-save after a one-shot CLI mutation (honors dry_run)."""
        if self.project_path is None:
            return {"saved": False, "dry_run": self.dry_run, "path": None}
        return self.save(self.project_path)

    def _write_session_state(self) -> None:
        state_dir = Path.home() / ".cli-anything-noterenderer"
        state_file = state_dir / "session.json"
        _locked_save_json(
            state_file,
            {
                "last_project": str(self.project_path) if self.project_path else None,
                "history": self.history_log[-20:],
            },
        )

    def status(self) -> dict[str, Any]:
        """Return current session metadata."""
        return {
            "project_path": str(self.project_path) if self.project_path else None,
            "loaded": self.data is not None,
            "modified": self.modified,
            "dry_run": self.dry_run,
            "undo_depth": len(self.undo_stack),
            "redo_depth": len(self.redo_stack),
            "history": self.history_log[-20:],
        }
