"""Pure-stdlib interactive arrow-key wallpaper picker for terminals."""

from __future__ import annotations

import os
import select
import termios
import tty
from pathlib import Path

from src.wallpapers import format_relative_time

DEFAULT_CHOICE = "__default__"


def _use_color(fd: int) -> bool:
    return os.isatty(fd) and not os.environ.get("NO_COLOR")


def _terminal_size(fd: int) -> tuple[int, int]:
    try:
        size = os.get_terminal_size(fd)
        return max(30, size.columns), max(10, size.lines)
    except OSError:
        return 80, 24


def _truncate(text: str, max_len: int) -> str:
    if max_len <= 1:
        return ""

    if len(text) <= max_len:
        return text

    return text[: max_len - 1] + "…"


def _read_key(fd: int) -> str:
    """Read a single logical keypress (handling ANSI arrow escape sequences)."""
    raw = os.read(fd, 1)

    if not raw:
        return "cancel"

    ch = raw.decode("utf-8", errors="ignore")

    if ch in ("\r", "\n"):
        return "enter"

    if ch in ("\x03", "q", "Q"):
        return "cancel"

    if ch == "\x1b":
        # Check quickly if more bytes follow (arrow key escape sequence)
        ready, _, _ = select.select([fd], [], [], 0.04)
        if not ready:
            return "cancel"

        seq = os.read(fd, 2).decode("utf-8", errors="ignore")
        if seq in ("[A", "OA"):
            return "up"
        if seq in ("[B", "OB"):
            return "down"
        return "other"

    if ch in ("k", "K"):
        return "up"

    if ch in ("j", "J"):
        return "down"

    return "other"


def _build_menu_items(entries: list[dict], default_wallpaper: Path) -> list[dict]:
    items: list[dict] = []

    for entry in entries:
        dims = f"{entry.get('width', '?')}x{entry.get('height', '?')}"
        theme = entry.get("detected_theme", "?")
        age = format_relative_time(entry.get("last_used", ""))
        items.append(
            {
                "value": entry["id"],
                "label": entry["id"],
                "meta": f"{dims}  {theme:<5}  {age}",
            }
        )

    items.append(
        {
            "value": DEFAULT_CHOICE,
            "label": "Default preset",
            "meta": f"bundled ({default_wallpaper.name})",
        }
    )

    return items


def pick_wallpaper_interactive(
    entries: list[dict],
    default_wallpaper: Path,
) -> str | None:
    """Show an interactive ↑/↓ arrow-key wallpaper menu on /dev/tty.

    Returns the selected wallpaper ID, DEFAULT_CHOICE, or None if cancelled.
    """
    if not entries:
        return DEFAULT_CHOICE

    try:
        tty_file = open("/dev/tty", "r+b", buffering=0)
    except OSError:
        return DEFAULT_CHOICE

    fd = tty_file.fileno()
    color = _use_color(fd)

    bold = "\033[1m" if color else ""
    dim = "\033[2m" if color else ""
    cyan = "\033[36m" if color else ""
    reset = "\033[0m" if color else ""

    items = _build_menu_items(entries, default_wallpaper)
    selected = 0
    scroll_offset = 0
    old_settings = termios.tcgetattr(fd)
    drawn_lines = 0

    def write(text: str) -> None:
        tty_file.write(text.encode("utf-8"))

    def clear_drawn() -> None:
        nonlocal drawn_lines
        if drawn_lines > 0:
            write(f"\033[{drawn_lines}A\033[J")
            drawn_lines = 0

    def render() -> None:
        nonlocal drawn_lines, scroll_offset
        clear_drawn()

        cols, rows = _terminal_size(fd)
        max_w = cols - 1
        max_visible = max(3, rows - 6)

        if selected < scroll_offset:
            scroll_offset = selected
        elif selected >= scroll_offset + max_visible:
            scroll_offset = selected - max_visible + 1

        visible_slice = items[scroll_offset : scroll_offset + max_visible]
        max_label = max(len(item["label"]) for item in visible_slice)

        header_plain = _truncate("Select a wallpaper (↑/↓ move, Enter select, q cancel)", max_w - 4)
        lines = [
            f"  {cyan}▸{reset} {bold}{header_plain}{reset}",
            "",
        ]

        if scroll_offset > 0:
            lines.append(f"      {dim}↑ {scroll_offset} more{reset}")

        for offset_idx, item in enumerate(visible_slice):
            idx = scroll_offset + offset_idx
            label = item["label"].ljust(max_label)
            meta = item["meta"]
            body = _truncate(f"{label}  {meta}", max_w - 6)

            if idx == selected:
                lines.append(f"    {cyan}❯{reset} {bold}{body}{reset}")
            else:
                lines.append(f"      {dim}{body}{reset}")

        remaining_below = len(items) - (scroll_offset + len(visible_slice))
        if remaining_below > 0:
            lines.append(f"      {dim}↓ {remaining_below} more{reset}")

        lines.append("")
        write("\r\n".join(lines) + "\r\n")
        drawn_lines = len(lines)

    try:
        tty.setraw(fd)
        write("\033[?25l")
        render()

        while True:
            key = _read_key(fd)

            if key == "up":
                selected = (selected - 1) % len(items)
                render()
            elif key == "down":
                selected = (selected + 1) % len(items)
                render()
            elif key == "enter":
                clear_drawn()
                return items[selected]["value"]
            elif key == "cancel":
                clear_drawn()
                return None
    finally:
        write("\033[?25h")
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        tty_file.close()
