"""System font discovery and GRUB PF2 font compilation."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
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

FONT_NAME_RE = re.compile(r"Font name:\s*(.+)")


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
    """Locate Regular and SemiBold/Bold TTF fonts for preview and PF2 export."""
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


def compile_pf2(
    ttf_path: Path,
    out_path: Path,
    size: int,
    font_alias: str,
    bold: bool = False,
) -> str:
    """Compile a TTF font into GRUB PF2 format and return its exact internal name."""
    grub_mkfont = shutil.which("grub-mkfont") or shutil.which("grub2-mkfont")

    if grub_mkfont is None:
        raise RuntimeError(
            "grub-mkfont não encontrado. Instale o pacote grub-common / grub2-tools."
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["LC_ALL"] = "C"

    cmd = [
        grub_mkfont,
        "-v",
        "-a",
        "-r",
        "0x0020-0x024F",
        "-n",
        font_alias,
        "-s",
        str(size),
        "-o",
        str(out_path),
    ]

    if bold:
        cmd.append("-b")

    cmd.append(str(ttf_path))

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Falha ao gerar PF2 ({out_path.name}):\n{result.stderr or result.stdout}"
        )

    combined = f"{result.stdout}\n{result.stderr}"
    match = FONT_NAME_RE.search(combined)

    if match:
        return match.group(1).strip()

    return f"{font_alias} {size}"
