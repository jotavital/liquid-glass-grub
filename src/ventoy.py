"""Ventoy USB theme packaging, ventoy.json generation, and safe USB installation."""

from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

from src import ui

THEME_SUBPATH = Path("themes") / "liquid-glass"

DEFAULT_MENU_CLASS = [
    {"key": "Windows", "class": "windows"},
    {"key": "Zorin", "class": "zorin"},
    {"key": "Ubuntu", "class": "ubuntu"},
    {"key": "Debian", "class": "debian"},
    {"key": "Fedora", "class": "fedora"},
    {"key": "Arch", "class": "arch"},
    {"key": "Linux", "class": "linux"},
    {"dir": "/", "class": "os"},
]


def build_ventoy_config(width: int, height: int, card_mode: str = "dark") -> dict:
    """Build a ready-to-use ventoy.json dictionary for liquid-glass."""
    ventoy_color = "#2A2C3E" if card_mode == "light" else "#DCD9F2"

    return {
        "theme": {
            "file": "/ventoy/themes/liquid-glass/theme.txt",
            "gfxmode": f"{width}x{height}",
            "display_mode": "GUI",
            "ventoy_left": "2%",
            "ventoy_top": "95%",
            "ventoy_color": ventoy_color,
        },
        "menu_class": DEFAULT_MENU_CLASS,
    }


def write_ventoy_json(path: Path, config: dict) -> None:
    """Write formatted ventoy.json cleanly."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def detect_ventoy_mounts() -> list[Path]:
    """Find mounted Ventoy USB drives under common Linux mount roots."""
    user = os.environ.get("SUDO_USER") or os.environ.get("USER") or ""
    search_roots = [
        Path("/media") / user if user else Path("/media"),
        Path("/run/media") / user if user else Path("/run/media"),
        Path("/mnt"),
    ]

    found: list[Path] = []
    seen: set[Path] = set()

    for root in search_roots:
        if not root.is_dir():
            continue

        try:
            children = sorted(root.iterdir())
        except OSError:
            continue

        has_vtoyefi = any(c.name == "VTOYEFI" for c in children)

        for child in children:
            if not child.is_dir() or child.name == "VTOYEFI":
                continue

            is_ventoy = (
                child.name.lower() == "ventoy"
                or (child / "ventoy").is_dir()
                or (has_vtoyefi and child.name.lower().startswith("ventoy"))
            )

            if is_ventoy:
                resolved = child.resolve()
                if resolved not in seen:
                    seen.add(resolved)
                    found.append(resolved)

    return found


def _copy_tree_exfat_safe(src: Path, dst: Path) -> None:
    """Copy directory tree using copyfile to avoid chmod warnings on exFAT/FAT32."""
    if dst.exists():
        shutil.rmtree(dst)

    for root, _dirs, files in os.walk(src):
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)

        for filename in files:
            shutil.copyfile(Path(root) / filename, target_dir / filename)


def _merge_ventoy_json(existing_path: Path, new_config: dict) -> tuple[dict, Path]:
    """Back up existing ventoy.json and safely merge theme/menu_class keys."""
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = existing_path.with_name(f"ventoy.json.bak.{stamp}")
    shutil.copyfile(existing_path, backup_path)

    try:
        current = json.loads(existing_path.read_text(encoding="utf-8"))
        if not isinstance(current, dict):
            current = {}
    except (OSError, json.JSONDecodeError):
        current = {}

    merged = dict(current)
    merged["theme"] = new_config["theme"]

    if "menu_class" not in merged:
        merged["menu_class"] = new_config["menu_class"]

    return merged, backup_path


def install_to_ventoy_drive(
    theme_src_dir: Path,
    ventoy_config: dict,
    drive_root: Path,
) -> tuple[Path, Path | None]:
    """Install theme and safely merge ventoy.json onto a mounted Ventoy drive."""
    drive_root = drive_root.expanduser().resolve()

    if not drive_root.is_dir():
        raise FileNotFoundError(f"Ventoy mount directory not found: {drive_root}")

    ventoy_dir = drive_root / "ventoy"
    ventoy_dir.mkdir(parents=True, exist_ok=True)

    dest_theme_dir = ventoy_dir / THEME_SUBPATH
    _copy_tree_exfat_safe(theme_src_dir, dest_theme_dir)

    json_path = ventoy_dir / "ventoy.json"
    backup_path: Path | None = None

    if json_path.is_file():
        final_config, backup_path = _merge_ventoy_json(json_path, ventoy_config)
    else:
        final_config = ventoy_config

    write_ventoy_json(json_path, final_config)

    return dest_theme_dir, backup_path


def prompt_ventoy_install(
    bundle_dir: Path,
    theme_src_dir: Path,
    ventoy_config: dict,
    explicit_dir: str | None = None,
) -> None:
    """Offer interactive USB installation or print exact manual copy instructions."""
    target_mount: Path | None = None

    if explicit_dir:
        target_mount = Path(explicit_dir).expanduser().resolve()
    else:
        mounts = detect_ventoy_mounts()
        if mounts:
            target_mount = mounts[0]

    if target_mount is not None and sys.stdin.isatty():
        print("")
        ui.info(f"Detected Ventoy USB drive: {target_mount}")
        try:
            answer = input(
                f"    Copy theme & merge ventoy.json into {target_mount / 'ventoy'}? [y/N]: "
            ).strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = ""

        if answer in ("y", "yes", "s", "sim"):
            dest_theme, backup = install_to_ventoy_drive(
                theme_src_dir=theme_src_dir,
                ventoy_config=ventoy_config,
                drive_root=target_mount,
            )
            ui.ok(f"Copied theme to {dest_theme}")
            ui.ok(f"Updated {target_mount / 'ventoy' / 'ventoy.json'}")
            if backup is not None:
                ui.info(f"Previous ventoy.json backed up to {backup}")
            ui.done_box("Ventoy USB updated!")
            return

    ui.done_box("Ventoy bundle ready!")
    print_ventoy_instructions(bundle_dir, target_mount)


def print_ventoy_instructions(bundle_dir: Path, detected_mount: Path | None = None) -> None:
    """Print clear manual copy commands for applying the Ventoy bundle."""
    usb_path = str(detected_mount) if detected_mount else "/media/$USER/Ventoy"

    ui.heading("Manual Ventoy installation:")
    ui.info("Copy the generated files into the 'ventoy/' folder on your USB drive:")
    ui.code_line(f'mkdir -p "{usb_path}/ventoy/themes"')
    ui.code_line(f'cp -r "{bundle_dir / "themes" / "liquid-glass"}" "{usb_path}/ventoy/themes/"')
    ui.code_line(f'cp "{bundle_dir / "ventoy.json"}" "{usb_path}/ventoy/ventoy.json"')
    ui.info("If you already have a ventoy.json with other plugins, merge only 'theme' and 'menu_class'.")

    if sys.stdout.isatty():
        print("")
