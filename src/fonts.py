"""System font discovery for pre-rendered Liquid Glass static UI text."""

from __future__ import annotations

from pathlib import Path

FONT_SEARCH_ROOTS = (
    Path("/usr/share/fonts"),
    Path("/usr/local/share/fonts"),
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
)


def _find_first_font(candidates: tuple[str, ...]) -> Path | None:
    index: dict[str, Path] = {}

    for root in FONT_SEARCH_ROOTS:
        if not root.is_dir():
            continue

        for path in root.rglob("*.ttf"):
            index.setdefault(path.name, path)

    for name in candidates:
        if name in index:
            return index[name]

    return None


def find_system_fonts(
    custom_regular: str | Path | None = None,
    custom_semibold: str | Path | None = None,
) -> tuple[Path, Path]:
    """Locate Regular and SemiBold/Bold TTF fonts for static background rendering."""
    if custom_regular:
        regular = Path(custom_regular).expanduser().resolve()
        if not regular.is_file():
            raise FileNotFoundError(f"Fonte regular não encontrada: {regular}")
    else:
        regular = _find_first_font(REGULAR_CANDIDATES)
        if regular is None:
            raise FileNotFoundError(
                "Nenhuma fonte TTF adequada encontrada em /usr/share/fonts. Use --font-regular."
            )

    if custom_semibold:
        semibold = Path(custom_semibold).expanduser().resolve()
        if not semibold.is_file():
            raise FileNotFoundError(f"Fonte semibold não encontrada: {semibold}")
    else:
        semibold = _find_first_font(SEMIBOLD_CANDIDATES) or regular

    return regular, semibold
