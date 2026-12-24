"""Persistent saved wallpaper library (XDG data directory)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

SLUG_RE = re.compile(r"[^a-z0-9]+")
SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def get_library_dir() -> Path:
    """Return the XDG data directory for saved wallpapers."""
    xdg_data = os.environ.get("XDG_DATA_HOME")

    if xdg_data:
        base = Path(xdg_data).expanduser()
    else:
        base = Path.home() / ".local" / "share"

    return base / "liquid-glass-grub" / "wallpapers"


def _index_path(library_dir: Path | None = None) -> Path:
    return (library_dir or get_library_dir()) / "index.json"


def _load_raw_index(library_dir: Path) -> list[dict]:
    path = _index_path(library_dir)

    if not path.is_file():
        return []

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    if not isinstance(data, list):
        return []

    return [item for item in data if isinstance(item, dict)]


def _save_raw_index(entries: list[dict], library_dir: Path) -> None:
    library_dir.mkdir(parents=True, exist_ok=True)
    target = _index_path(library_dir)
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(target)


def _compute_sha256(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def _make_slug(name: str) -> str:
    cleaned = SLUG_RE.sub("-", name.lower()).strip("-")

    if not cleaned:
        return "wallpaper"

    return cleaned[:32].rstrip("-") or "wallpaper"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def list_wallpapers() -> list[dict]:
    """Return saved wallpapers sorted by most recently used, pruning missing files."""
    library_dir = get_library_dir()
    raw = _load_raw_index(library_dir)

    valid: list[dict] = []
    pruned = False

    for entry in raw:
        filename = entry.get("file", "")
        if not filename or not (library_dir / filename).is_file():
            pruned = True
            continue
        valid.append(entry)

    if pruned:
        _save_raw_index(valid, library_dir)

    valid.sort(key=lambda item: item.get("last_used", ""), reverse=True)

    return valid


def save_wallpaper(
    source_path: Path,
    detected_theme: str,
    default_wallpaper: Path,
) -> tuple[dict | None, bool]:
    """Save a successfully built wallpaper into the library (deduplicated by SHA-256).

    Returns (entry, is_new).
    """
    resolved_src = source_path.expanduser().resolve()

    if resolved_src == default_wallpaper.expanduser().resolve():
        return None, False

    if not resolved_src.is_file():
        return None, False

    library_dir = get_library_dir()
    library_dir.mkdir(parents=True, exist_ok=True)

    sha256 = _compute_sha256(resolved_src)
    entries = list_wallpapers()
    now = _now_iso()

    # Deduplicate by SHA-256: bump last_used instead of duplicating the file
    for entry in entries:
        if entry.get("sha256") == sha256:
            entry["last_used"] = now
            entry["detected_theme"] = detected_theme
            _save_raw_index(entries, library_dir)
            return entry, False

    # If the source is already inside the library directory, do not duplicate it
    try:
        resolved_src.relative_to(library_dir.resolve())
        is_inside_lib = True
    except ValueError:
        is_inside_lib = False

    if is_inside_lib:
        return None, False

    ext = resolved_src.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        ext = ".png"

    slug = _make_slug(resolved_src.stem)
    short_hash = sha256[:6]
    entry_id = f"{slug}-{short_hash}"
    filename = f"{entry_id}{ext}"
    dest = library_dir / filename

    shutil.copyfile(resolved_src, dest)

    with Image.open(dest) as img:
        width, height = img.size

    new_entry = {
        "id": entry_id,
        "name": resolved_src.stem,
        "file": filename,
        "sha256": sha256,
        "width": width,
        "height": height,
        "detected_theme": detected_theme,
        "last_used": now,
    }

    entries.insert(0, new_entry)
    _save_raw_index(entries, library_dir)

    return new_entry, True


def _match_entry(spec: str, entries: list[dict]) -> dict:
    # 1. 1-based numeric index
    if spec.isdigit():
        idx = int(spec) - 1
        if 0 <= idx < len(entries):
            return entries[idx]
        raise FileNotFoundError(f"Saved wallpaper index out of range: {spec}")

    # 2. Exact ID match
    for entry in entries:
        if entry.get("id") == spec:
            return entry

    # 3. Unique ID or name prefix match (case-insensitive)
    needle = spec.lower()
    matches = [
        entry
        for entry in entries
        if entry.get("id", "").lower().startswith(needle)
        or entry.get("name", "").lower().startswith(needle)
    ]

    if len(matches) == 1:
        return matches[0]

    if len(matches) > 1:
        ids = ", ".join(m.get("id", "") for m in matches)
        raise ValueError(f"Ambiguous wallpaper ID '{spec}'. Matches: {ids}")

    raise FileNotFoundError(f"Wallpaper not found (path or saved ID): {spec}")


def resolve_wallpaper(spec: str) -> tuple[Path, dict | None]:
    """Resolve a wallpaper by filesystem path, saved numeric index, or saved ID."""
    candidate = Path(spec).expanduser()

    if candidate.is_file():
        return candidate.resolve(), None

    entries = list_wallpapers()
    entry = _match_entry(spec, entries)

    return get_library_dir() / entry["file"], entry


def remove_wallpaper(spec: str) -> dict:
    """Delete a saved wallpaper file and remove its entry from index.json."""
    library_dir = get_library_dir()
    entries = list_wallpapers()
    target = _match_entry(spec, entries)

    file_path = library_dir / target["file"]
    if file_path.is_file():
        file_path.unlink()

    remaining = [item for item in entries if item.get("id") != target.get("id")]
    _save_raw_index(remaining, library_dir)

    return target


def format_relative_time(iso_str: str) -> str:
    """Format an ISO-8601 UTC timestamp into a compact human-readable age."""
    if not iso_str:
        return ""

    try:
        dt = datetime.fromisoformat(iso_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return ""

    seconds = max(0, int((datetime.now(timezone.utc) - dt).total_seconds()))

    if seconds < 60:
        return "just now"

    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m ago"

    hours = minutes // 60
    if hours < 24:
        return f"{hours}h ago"

    days = hours // 24
    return f"{days}d ago"
