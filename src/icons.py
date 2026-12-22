"""Vector-crisp minimalist white icon generator (4x supersampled Pillow)."""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw

WHITE = (255, 255, 255, 255)
TRANSPARENT = (0, 0, 0, 0)
SCALE = 4


def _new_canvas(size: int) -> tuple[Image.Image, ImageDraw.ImageDraw, int]:
    hi = size * SCALE
    img = Image.new("RGBA", (hi, hi), TRANSPARENT)

    return img, ImageDraw.Draw(img), hi


def _finalize(img: Image.Image, size: int) -> Image.Image:
    return img.resize((size, size), Image.Resampling.LANCZOS)


def draw_zorin(size: int) -> Image.Image:
    """Minimalist Zorin OS hexagonal-ribbon Z logo."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0

    # Upper trapezoid bar
    d.polygon(
        [(28 * s, 21 * s), (72 * s, 21 * s), (80 * s, 35 * s), (20 * s, 35 * s)],
        fill=WHITE,
    )

    # Lower trapezoid bar
    d.polygon(
        [(20 * s, 65 * s), (80 * s, 65 * s), (72 * s, 79 * s), (28 * s, 79 * s)],
        fill=WHITE,
    )

    # Crisp diagonal center ribbon (classic Zorin Z cutout)
    d.polygon(
        [(16 * s, 43 * s), (56 * s, 43 * s), (26 * s, 57 * s), (16 * s, 57 * s)],
        fill=WHITE,
    )
    d.polygon(
        [(84 * s, 43 * s), (74 * s, 43 * s), (44 * s, 57 * s), (84 * s, 57 * s)],
        fill=WHITE,
    )

    return _finalize(img, size)


def draw_windows(size: int) -> Image.Image:
    """Minimalist Windows 11 four-square flat grid."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0
    gap = 6.5 * s
    margin = 16.0 * s
    tile = (100.0 * s - margin * 2 - gap) / 2.0
    r = 2.8 * s

    for row in range(2):
        for col in range(2):
            x0 = margin + col * (tile + gap)
            y0 = margin + row * (tile + gap)
            d.rounded_rectangle((x0, y0, x0 + tile, y0 + tile), radius=r, fill=WHITE)

    return _finalize(img, size)


def draw_efi(size: int) -> Image.Image:
    """Minimalist microchip/CPU icon representing BIOS / UEFI firmware."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0
    pin_w = max(2, int(round(5.5 * s)))
    pin_len = 11.0 * s
    body0, body1 = 26.0 * s, 74.0 * s

    # 3 pins per side
    for offset in (38.0, 50.0, 62.0):
        pos = offset * s
        # Top
        d.line([(pos, body0 - pin_len), (pos, body0 + 2 * s)], fill=WHITE, width=pin_w)
        # Bottom
        d.line([(pos, body1 - 2 * s), (pos, body1 + pin_len)], fill=WHITE, width=pin_w)
        # Left
        d.line([(body0 - pin_len, pos), (body0 + 2 * s, pos)], fill=WHITE, width=pin_w)
        # Right
        d.line([(body1 - 2 * s, pos), (body1 + pin_len, pos)], fill=WHITE, width=pin_w)

    # Outer chip frame
    stroke = max(2, int(round(6.0 * s)))
    d.rounded_rectangle((body0, body0, body1, body1), radius=8 * s, outline=WHITE, width=stroke)

    # Inner silicon core
    d.rounded_rectangle((40 * s, 40 * s, 60 * s, 60 * s), radius=3.5 * s, fill=WHITE)

    return _finalize(img, size)


def draw_settings(size: int) -> Image.Image:
    """Minimalist 8-tooth gear icon."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0
    cx = cy = 50.0 * s

    # Teeth
    num_teeth = 8
    outer_r = 35.0 * s
    tooth_w = 13.0 * s

    for i in range(num_teeth):
        angle = i * (2 * math.pi / num_teeth)
        dx = math.cos(angle)
        dy = math.sin(angle)
        px = -dy * (tooth_w / 2.0)
        py = dx * (tooth_w / 2.0)
        tx = cx + dx * outer_r
        ty = cy + dy * outer_r
        bx = cx + dx * 18.0 * s
        by = cy + dy * 18.0 * s
        d.polygon(
            [
                (bx + px, by + py),
                (tx + px * 0.85, ty + py * 0.85),
                (tx - px * 0.85, ty - py * 0.85),
                (bx - px, by - py),
            ],
            fill=WHITE,
        )

    # Main body & hole
    d.ellipse((23 * s, 23 * s, 77 * s, 77 * s), fill=WHITE)
    d.ellipse((37 * s, 37 * s, 63 * s, 63 * s), fill=TRANSPARENT)

    return _finalize(img, size)


def draw_recovery(size: int) -> Image.Image:
    """Minimalist shield with cross icon."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0
    stroke = max(2, int(round(6.0 * s)))

    shield = [
        (50 * s, 15 * s),
        (80 * s, 26 * s),
        (78 * s, 54 * s),
        (50 * s, 85 * s),
        (22 * s, 54 * s),
        (20 * s, 26 * s),
    ]
    d.polygon(shield, outline=WHITE, width=stroke)

    # Plus sign inside
    pw = max(2, int(round(6.5 * s)))
    d.line([(50 * s, 37 * s), (50 * s, 61 * s)], fill=WHITE, width=pw)
    d.line([(38 * s, 49 * s), (62 * s, 49 * s)], fill=WHITE, width=pw)

    return _finalize(img, size)


def draw_ubuntu(size: int) -> Image.Image:
    """Minimalist Ubuntu-inspired circle of friends."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0
    cx = cy = 50.0 * s

    d.ellipse((22 * s, 22 * s, 78 * s, 78 * s), outline=WHITE, width=max(2, int(round(7.5 * s))))

    for angle_deg in (0, 120, 240):
        ang = math.radians(angle_deg)
        nx = cx + math.cos(ang) * 28.0 * s
        ny = cy + math.sin(ang) * 28.0 * s
        # Gap around node
        d.ellipse((nx - 11.5 * s, ny - 11.5 * s, nx + 11.5 * s, ny + 11.5 * s), fill=TRANSPARENT)
        # Solid dot
        d.ellipse((nx - 7.5 * s, ny - 7.5 * s, nx + 7.5 * s, ny + 7.5 * s), fill=WHITE)

    return _finalize(img, size)


def draw_debian(size: int) -> Image.Image:
    """Minimalist Debian-inspired concentric swirl."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0
    stroke = max(2, int(round(7.0 * s)))

    d.arc((20 * s, 18 * s, 80 * s, 78 * s), start=125, end=30, fill=WHITE, width=stroke)
    d.arc((30 * s, 28 * s, 70 * s, 68 * s), start=15, end=270, fill=WHITE, width=max(2, int(round(6.0 * s))))
    d.ellipse((44 * s, 42 * s, 56 * s, 54 * s), fill=WHITE)

    return _finalize(img, size)


def draw_fedora(size: int) -> Image.Image:
    """Minimalist Fedora rounded badge with clean f."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0
    stroke = max(2, int(round(6.0 * s)))

    # Rounded square / teardrop silhouette
    d.rounded_rectangle((18 * s, 18 * s, 82 * s, 82 * s), radius=24 * s, outline=WHITE, width=stroke)
    # Stylized f
    d.line([(53 * s, 32 * s), (53 * s, 68 * s)], fill=WHITE, width=stroke)
    d.arc((53 * s, 26 * s, 71 * s, 44 * s), start=180, end=360, fill=WHITE, width=stroke)
    d.line([(37 * s, 50 * s), (63 * s, 50 * s)], fill=WHITE, width=stroke)

    return _finalize(img, size)


def draw_arch(size: int) -> Image.Image:
    """Minimalist Arch Linux geometric peak."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0

    # Outer triangle
    d.polygon([(50 * s, 14 * s), (84 * s, 84 * s), (16 * s, 84 * s)], fill=WHITE)
    # Bottom inner arch cutout
    d.pieslice((36 * s, 56 * s, 64 * s, 102 * s), start=180, end=360, fill=TRANSPARENT)
    # Left notch
    d.polygon([(38 * s, 44 * s), (46 * s, 48 * s), (43 * s, 53 * s)], fill=TRANSPARENT)

    return _finalize(img, size)


def draw_linux(size: int) -> Image.Image:
    """Minimalist terminal prompt icon for generic Linux entries."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0
    stroke = max(2, int(round(6.0 * s)))

    d.rounded_rectangle((16 * s, 22 * s, 84 * s, 78 * s), radius=12 * s, outline=WHITE, width=stroke)
    # > prompt
    d.line([(32 * s, 40 * s), (45 * s, 50 * s), (32 * s, 60 * s)], fill=WHITE, width=stroke, joint="curve")
    # _ cursor
    d.line([(52 * s, 60 * s), (67 * s, 60 * s)], fill=WHITE, width=stroke)

    return _finalize(img, size)


def draw_os(size: int) -> Image.Image:
    """Minimalist generic OS layered cube/diamond fallback icon."""
    img, d, hi = _new_canvas(size)
    s = hi / 100.0
    stroke = max(2, int(round(5.5 * s)))

    # Top diamond
    d.polygon([(50 * s, 18 * s), (80 * s, 35 * s), (50 * s, 52 * s), (20 * s, 35 * s)], fill=WHITE)
    # Middle chevron
    d.line([(20 * s, 51 * s), (50 * s, 68 * s), (80 * s, 51 * s)], fill=WHITE, width=stroke, joint="curve")
    # Lower chevron
    d.line([(20 * s, 66 * s), (50 * s, 83 * s), (80 * s, 66 * s)], fill=WHITE, width=stroke, joint="curve")

    return _finalize(img, size)


ICON_GENERATORS = {
    "zorin": draw_zorin,
    "zorinos": draw_zorin,
    "windows": draw_windows,
    "efi": draw_efi,
    "uefi": draw_efi,
    "bios": draw_efi,
    "settings": draw_settings,
    "submenu": draw_settings,
    "unknown": draw_settings,
    "recovery": draw_recovery,
    "ubuntu": draw_ubuntu,
    "debian": draw_debian,
    "fedora": draw_fedora,
    "arch": draw_arch,
    "archlinux": draw_arch,
    "linux": draw_linux,
    "gnu-linux": draw_linux,
    "os": draw_os,
}


def generate_all_icons(
    out_dir: Path,
    size: int = 32,
    color: tuple[int, int, int, int] = WHITE,
) -> list[Path]:
    """Generate the full minimalist icon set in out_dir with the given RGBA ink color."""
    out_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []
    recolor = color[:3] != WHITE[:3]

    for name, fn in ICON_GENERATORS.items():
        path = out_dir / f"{name}.png"
        icon = fn(size)

        if recolor:
            alpha = icon.getchannel("A")
            tinted = Image.new("RGBA", icon.size, (*color[:3], 0))
            tinted.putalpha(alpha)
            icon = tinted

        icon.save(path, format="PNG", optimize=True)
        generated.append(path)

    return generated
