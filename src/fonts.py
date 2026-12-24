"""System font discovery for pre-rendered Liquid Glass static UI text."""

from __future__ import annotations

from pathlib import Path

FONT_SEARCH_ROOTS = (
    Path("/usr/share/fonts"),
    Path("/usr/local/share/fonts"),
    Path("/System/Library/Fonts"),
    Path("/Library/Fonts"),
    Path("C:/Windows/Fonts"),
)

REGULAR_CANDIDATES = (
    "Inter-Regular.ttf",
    "Inter-Medium.ttf",
    "UbuntuSans-Regular.ttf",
    "Ubuntu-Regular.ttf",
    "Cantarell-Regular.ttf",
    "Roboto-Regular.ttf",
    "NotoSans-Regular.ttf",
    "DejaVuSans.ttf",
    "segoeui.ttf",
    "SFNS.ttf",
    "arial.ttf",
)

SEMIBOLD_CANDIDATES = (
    "Inter-SemiBold.ttf",
    "Inter-Bold.ttf",
    "UbuntuSans-Bold.ttf",
    "Ubuntu-Bold.ttf",
    "Cantarell-Bold.ttf",
    "Roboto-Bold.ttf",
    "NotoSans-Bold.ttf",
    "DejaVuSans-Bold.ttf",
    "segoeuib.ttf",
    "arialbd.ttf",
)


def _find_first_font(candidates: tuple[str, ...]) -> Path | None:
    index: dict[str, Path] = {}

    for root in FONT_SEARCH_ROOTS:
        if not root.is_dir():
            continue

        for path in root.rglob("*.ttf"):
            index.setdefault(path.name.lower(), path)

    for name in candidates:
        found = index.get(name.lower())
        if found is not None:
            return found

    return None


def find_system_fonts(
    custom_regular: str | Path | None = None,
    custom_semibold: str | Path | None = None,
) -> tuple[Path, Path]:
    """Locate Regular and SemiBold/Bold TTF fonts for static background rendering."""
    if custom_regular:
        regular = Path(custom_regular).expanduser().resolve()
        if not regular.is_file():
            raise FileNotFoundError(f"Regular font file not found: {regular}")
    else:
        regular = _find_first_font(REGULAR_CANDIDATES)
        if regular is None:
            raise FileNotFoundError(
                "No suitable TTF font found in system font directories. Pass --font-regular."
            )

    if custom_semibold:
        semibold = Path(custom_semibold).expanduser().resolve()
        if not semibold.is_file():
            raise FileNotFoundError(f"SemiBold font file not found: {semibold}")
    else:
        semibold = _find_first_font(SEMIBOLD_CANDIDATES) or regular

    return regular, semibold
