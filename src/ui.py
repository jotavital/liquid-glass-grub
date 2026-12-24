"""Shared ANSI terminal UI helpers matching install.sh and setup-entries.sh."""

from __future__ import annotations

import os
import sys


def use_color() -> bool:
    """Return True when stdout is an interactive TTY and NO_COLOR is unset."""
    return sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def _codes() -> dict[str, str]:
    if not use_color():
        return {k: "" for k in ("bold", "dim", "reset", "cyan", "magenta", "green", "yellow", "red")}

    return {
        "bold": "\033[1m",
        "dim": "\033[2m",
        "reset": "\033[0m",
        "cyan": "\033[36m",
        "magenta": "\033[35m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "red": "\033[31m",
    }


def banner(title: str, subtitle: str) -> None:
    """Print a rounded magenta header box in interactive terminals."""
    if not sys.stdout.isatty():
        return

    c = _codes()
    inner = max(43, len(title) + 4, len(subtitle) + 4)
    border = "─" * inner

    print("")
    print(f"  {c['magenta']}╭{border}╮{c['reset']}")
    print(f"  {c['magenta']}│{c['reset']}  {c['bold']}{title.ljust(inner - 2)}{c['reset']}{c['magenta']}│{c['reset']}")
    print(f"  {c['magenta']}│{c['reset']}  {c['dim']}{subtitle.ljust(inner - 2)}{c['reset']}{c['magenta']}│{c['reset']}")
    print(f"  {c['magenta']}╰{border}╯{c['reset']}")
    print("")


def done_box(title: str) -> None:
    """Print a rounded green completion box in interactive terminals."""
    if not sys.stdout.isatty():
        return

    c = _codes()
    inner = max(43, len(title) + 4)
    border = "─" * inner

    print("")
    print(f"  {c['green']}╭{border}╮{c['reset']}")
    print(f"  {c['green']}│{c['reset']}  {c['bold']}{title.ljust(inner - 2)}{c['reset']}{c['green']}│{c['reset']}")
    print(f"  {c['green']}╰{border}╯{c['reset']}")
    print("")


def step(tag: str, title: str) -> None:
    """Print a numbered step header in interactive mode."""
    if not sys.stdout.isatty():
        return

    c = _codes()
    print(f"\n  {c['cyan']}▸{c['reset']} {c['bold']}[{tag}] {title}{c['reset']}")


def ok(msg: str) -> None:
    """Print a success line (styled on TTY, plain when piped)."""
    if not sys.stdout.isatty():
        print(msg)
        return

    c = _codes()
    print(f"    {c['green']}✓{c['reset']} {msg}")


def info(msg: str) -> None:
    """Print a secondary info line."""
    if not sys.stdout.isatty():
        print(msg)
        return

    c = _codes()
    print(f"    {c['dim']}·{c['reset']} {msg}")


def warn(msg: str) -> None:
    """Print a warning line to stderr."""
    if not sys.stderr.isatty():
        print(f"Warning: {msg}", file=sys.stderr)
        return

    c = _codes()
    print(f"    {c['yellow']}!{c['reset']} {msg}", file=sys.stderr)


def err(msg: str) -> None:
    """Print a formatted error line to stderr."""
    if not sys.stderr.isatty():
        print(f"Error: {msg}", file=sys.stderr)
        return

    c = _codes()
    print(f"\n  {c['red']}✗ {msg}{c['reset']}\n", file=sys.stderr)


def kv(label: str, value: str) -> None:
    """Print an aligned key-value summary row in interactive mode."""
    if not sys.stdout.isatty():
        return

    c = _codes()
    print(f"    {c['dim']}{label:<13}{c['reset']} {value}")


def heading(title: str) -> None:
    """Print a bold section heading."""
    if not sys.stdout.isatty():
        print(title)
        return

    c = _codes()
    print(f"  {c['bold']}{title}{c['reset']}")


def code_line(cmd: str) -> None:
    """Print an indented dim command line."""
    if not sys.stdout.isatty():
        print(f"  {cmd}")
        return

    c = _codes()
    print(f"      {c['dim']}{cmd}{c['reset']}")
