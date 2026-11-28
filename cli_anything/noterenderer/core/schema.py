"""Schema definitions, ID generation, and validation for NoteRenderer .nrn files."""

from __future__ import annotations

import random
import string
import time
from typing import Any

NRN_FORMAT = "NoteRenderer"
NRN_VERSION = 1
DEFAULT_PAGE_WIDTH = 1240.0
DEFAULT_PAGE_HEIGHT = 1754.0

PAPER_TYPES = ("grid", "lined", "dotted", "blank", "cornell")
GRAPH_COLORS = [
    "#d32f2f",
    "#1565c0",
    "#2e7d32",
    "#6a1b9a",
    "#ef6c00",
    "#00838f",
]

_BASE36_CHARS = string.digits + string.ascii_lowercase


def _to_base36(value: int) -> str:
    """Convert a non-negative integer to a lowercase base-36 string."""
    if value <= 0:
        return "0"
    digits: list[str] = []
    n = value
    while n:
        n, rem = divmod(n, 36)
        digits.append(_BASE36_CHARS[rem])
    return "".join(reversed(digits))


def new_id(prefix: str = "", rand_len: int = 5) -> str:
    """Generate a NoteRenderer-style base36 timestamp + random identifier."""
    ts = _to_base36(int(time.time() * 1000))
    suffix = "".join(random.choice(_BASE36_CHARS) for _ in range(rand_len))
    return f"{prefix}{ts}{suffix}"


def make_empty_page(height: float | None = None, page_id: str | None = None) -> dict[str, Any]:
    """Create a blank NoteRenderer page dictionary."""
    page: dict[str, Any] = {
        "id": page_id or new_id("p", 5),
        "strokes": [],
        "items": [],
        "geo": {"points": {}, "shapes": []},
    }
    if height is not None:
        page["height"] = float(height)
    return page


def make_empty_doc(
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
    """Create a NoteRenderer document dictionary."""
    if page_count < 1:
        raise ValueError("page_count must be >= 1")
    doc: dict[str, Any] = {
        "version": NRN_VERSION,
        "paper": paper,
        "spacing": int(spacing),
        "titleBox": bool(title_box),
        "names": bool(names),
        "dotSize": int(dot_size),
        "infinite": bool(infinite),
        "sheetName": sheet_name,
        "pages": [make_empty_page() for _ in range(page_count)],
    }
    if paper_color:
        doc["paperColor"] = paper_color
    return doc


def make_envelope(doc: dict[str, Any]) -> dict[str, Any]:
    """Wrap a NoteRenderer doc dictionary in the top-level .nrn envelope."""
    return {
        "format": NRN_FORMAT,
        "version": NRN_VERSION,
        "doc": doc,
    }


def _validate_doc(doc: Any, label: str, errors: list[str], warnings: list[str]) -> None:
    """Validate a single NoteRenderer doc object."""
    if not isinstance(doc, dict):
        errors.append(f"{label} must be a JSON object")
        return

    pages = doc.get("pages")
    if not isinstance(pages, list):
        errors.append(f"{label}.pages must be a list")
        return

    if len(pages) == 0:
        warnings.append(f"{label}.pages is empty")

    for idx, page in enumerate(pages):
        p_label = f"{label}.pages[{idx}]"
        if not isinstance(page, dict):
            errors.append(f"{p_label} must be an object")
            continue
        if "id" not in page:
            warnings.append(f"{p_label} missing 'id'")
        if "strokes" in page and not isinstance(page["strokes"], list):
            errors.append(f"{p_label}.strokes must be a list")
        if "items" in page and not isinstance(page["items"], list):
            errors.append(f"{p_label}.items must be a list")
        else:
            for j, item in enumerate(page.get("items", [])):
                if not isinstance(item, dict) or "type" not in item:
                    errors.append(f"{p_label}.items[{j}] missing 'type'")
        geo = page.get("geo")
        if geo is not None:
            if not isinstance(geo, dict):
                errors.append(f"{p_label}.geo must be an object")
            else:
                if "points" in geo and not isinstance(geo["points"], dict):
                    errors.append(f"{p_label}.geo.points must be a dict")
                if "shapes" in geo and not isinstance(geo["shapes"], list):
                    errors.append(f"{p_label}.geo.shapes must be a list")


def validate_envelope(data: Any) -> dict[str, Any]:
    """Validate a parsed .nrn envelope dictionary."""
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(data, dict):
        return {"valid": False, "errors": ["Root JSON value must be an object"], "warnings": []}

    if data.get("format") != NRN_FORMAT:
        errors.append(f"Expected format '{NRN_FORMAT}', got {data.get('format')!r}")
    if data.get("version") != NRN_VERSION:
        warnings.append(f"Unexpected envelope version {data.get('version')!r} (expected {NRN_VERSION})")

    doc = data.get("doc")
    _validate_doc(doc, "doc", errors, warnings)

    if isinstance(doc, dict) and "sheets" in doc:
        sheets = doc["sheets"]
        if not isinstance(sheets, list):
            errors.append("doc.sheets must be a list")
        else:
            for i, sh in enumerate(sheets):
                if not isinstance(sh, dict):
                    errors.append(f"doc.sheets[{i}] must be an object")
                    continue
                if "doc" not in sh:
                    errors.append(f"doc.sheets[{i}] missing 'doc'")
                else:
                    _validate_doc(sh["doc"], f"doc.sheets[{i}].doc", errors, warnings)

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }
