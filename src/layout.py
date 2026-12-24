"""Shared geometry, i18n copy, and GRUB 2 theme.txt generation."""

from __future__ import annotations

import math
from dataclasses import dataclass

I18N: dict[str, dict] = {
    "pt": {
        "header": "ESCOLHA O SISTEMA",
        "ventoy_header": "SELECIONAR IMAGEM",
        "countdown": "Iniciando em %ds",
        "countdown_sample": "Iniciando em 8s",
        "shortcuts": [
            (["↑", "↓"], "Navegar"),
            (["Enter"], "Iniciar"),
            (["E"], "Editar"),
            (["C"], "Console"),
        ],
        "ventoy_shortcuts": [
            (["↑", "↓"], "Navegar"),
            (["Enter"], "Iniciar"),
            (["F2"], "Explorar"),
            (["F5"], "Ferramentas"),
        ],
        "sample_items_4": [
            ("Zorin OS", "zorin"),
            ("Opções avançadas para Zorin OS", "settings"),
            ("Windows 11", "windows"),
            ("BIOS", "efi"),
        ],
        "sample_items_generic": [
            ("Zorin OS", "zorin"),
            ("Ubuntu", "ubuntu"),
            ("Windows 11", "windows"),
            ("BIOS", "efi"),
            ("Fedora", "fedora"),
            ("Arch Linux", "arch"),
        ],
        "ventoy_sample_items": [
            ("Zorin-OS-18.1-Core-64-bit.iso", "zorin"),
            ("Windows11_Client_x64.iso", "windows"),
            ("Ubuntu-24.04-Desktop-amd64.iso", "ubuntu"),
            ("Fedora-Workstation-Live.iso", "fedora"),
            ("ArchLinux-x86_64.iso", "arch"),
            ("Debian-12-netinst.iso", "debian"),
        ],
    },
    "en": {
        "header": "CHOOSE SYSTEM",
        "ventoy_header": "SELECT IMAGE",
        "countdown": "Booting in %ds",
        "countdown_sample": "Booting in 8s",
        "shortcuts": [
            (["↑", "↓"], "Navigate"),
            (["Enter"], "Boot"),
            (["E"], "Edit"),
            (["C"], "Console"),
        ],
        "ventoy_shortcuts": [
            (["↑", "↓"], "Navigate"),
            (["Enter"], "Boot"),
            (["F2"], "Browse"),
            (["F5"], "Tools"),
        ],
        "sample_items_4": [
            ("Zorin OS", "zorin"),
            ("Advanced options for Zorin OS", "settings"),
            ("Windows 11", "windows"),
            ("BIOS", "efi"),
        ],
        "sample_items_generic": [
            ("Ubuntu", "ubuntu"),
            ("Fedora", "fedora"),
            ("Windows 11", "windows"),
            ("BIOS", "efi"),
            ("Arch Linux", "arch"),
            ("Debian", "debian"),
        ],
        "ventoy_sample_items": [
            ("Zorin-OS-18.1-Core-64-bit.iso", "zorin"),
            ("Windows11_Client_x64.iso", "windows"),
            ("Ubuntu-24.04-Desktop-amd64.iso", "ubuntu"),
            ("Fedora-Workstation-Live.iso", "fedora"),
            ("ArchLinux-x86_64.iso", "arch"),
            ("Debian-12-netinst.iso", "debian"),
        ],
    },
}


@dataclass(frozen=True)
class ThemeLayout:
    """Pixel-exact coordinates shared by theme.txt and the preview renderer."""

    width: int
    height: int
    scale: float
    num_items: int
    lang: str
    target: str

    card_x: int
    card_y: int
    card_w: int
    card_h: int
    card_r: int

    header_y: int
    divider_y: int
    divider_pad_x: int

    menu_x: int
    menu_y: int
    menu_w: int
    menu_h: int
    item_h: int
    item_gap: int
    icon_size: int
    icon_space: int
    sel_r: int
    enable_scrollbar: bool

    pill_x: int
    pill_y: int
    pill_w: int
    pill_h: int
    pill_r: int

    label_x: int
    label_y: int
    label_w: int
    label_h: int

    top_bar_h: int
    top_bar_box_h: int

    shortcuts_y: int

    font_item_size: int
    font_header_size: int
    font_status_size: int
    font_key_size: int
    font_hint_size: int


def compute_layout(
    width: int,
    height: int,
    num_items: int,
    lang: str = "pt",
    target: str = "grub",
) -> ThemeLayout:
    """Compute proportional pixel-exact layout for any resolution and item count."""
    if lang not in I18N:
        raise ValueError(f"Unsupported language: {lang}. Use 'pt' or 'en'.")

    if target not in ("grub", "ventoy"):
        raise ValueError(f"Unsupported target: {target}. Use 'grub' or 'ventoy'.")

    if num_items < 1:
        raise ValueError("--items must be >= 1.")

    s = height / 1080.0
    sc = lambda v: int(round(v * s))  # noqa: E731
    is_ventoy = target == "ventoy"

    card_w = min(sc(700), width - sc(80))
    card_r = sc(38)
    item_h = sc(70)
    item_gap = sc(10)
    menu_pad_x = sc(32)
    header_zone = sc(94)
    bottom_pad = sc(28)

    pill_w = min(sc(228), width - sc(120))
    pill_h = 0 if is_ventoy else sc(52)
    pill_r = pill_h // 2
    card_pill_gap = 0 if is_ventoy else sc(34)
    shortcuts_y = height - sc(74)

    # Ensure the combined (card + gap + pill) block never collides with the shortcuts bar
    top_margin = sc(52)
    bottom_clearance = sc(26)
    max_group_h = max(sc(220), shortcuts_y - top_margin - bottom_clearance)
    fixed_chrome_h = header_zone + bottom_pad + card_pill_gap + pill_h
    max_menu_h = max(sc(80), max_group_h - fixed_chrome_h)

    menu_h = num_items * item_h + (num_items - 1) * item_gap
    enable_scrollbar = False

    if menu_h > max_menu_h:
        min_item_h = max(36, sc(44))
        min_item_gap = max(4, sc(6))
        shrink_ratio = max_menu_h / menu_h
        item_h = max(min_item_h, int(math.floor(item_h * shrink_ratio)))
        item_gap = max(min_item_gap, int(math.floor(item_gap * shrink_ratio)))
        menu_h = num_items * item_h + (num_items - 1) * item_gap

        if menu_h > max_menu_h:
            visible_rows = max(1, (max_menu_h + item_gap) // (item_h + item_gap))
            menu_h = visible_rows * item_h + (visible_rows - 1) * item_gap
            enable_scrollbar = True

    menu_w = card_w - menu_pad_x * 2
    card_h = header_zone + menu_h + bottom_pad

    # Center the combined (card + gap + pill) block slightly above mathematical center
    group_h = card_h + card_pill_gap + pill_h
    ideal_y = (height - group_h) // 2 - sc(12)
    max_card_y = shortcuts_y - bottom_clearance - group_h
    card_y = max(top_margin, min(ideal_y, max_card_y))
    card_x = (width - card_w) // 2

    header_y = card_y + sc(32)
    divider_y = card_y + sc(70)
    divider_pad_x = sc(40)

    menu_x = card_x + menu_pad_x
    menu_y = card_y + header_zone

    icon_size = max(16, min(sc(30), item_h - sc(16)))
    icon_space = sc(20)
    sel_r = min(sc(20), item_h // 2)

    pill_x = (width - pill_w) // 2
    pill_y = card_y + card_h + card_pill_gap

    # Centered countdown label inside compact bottom pill (GRUB draws label from top)
    label_x = pill_x + sc(16)
    label_w = pill_w - sc(32)
    label_h = sc(28)
    label_y = pill_y + (pill_h - sc(16)) // 2

    # Full-width hairline progress bar at top edge (padded to GRUB 2's 24px min-height)
    top_bar_h = max(3, sc(3))
    top_bar_box_h = max(24, sc(24))

    return ThemeLayout(
        width=width,
        height=height,
        scale=s,
        num_items=num_items,
        lang=lang,
        target=target,
        card_x=card_x,
        card_y=card_y,
        card_w=card_w,
        card_h=card_h,
        card_r=card_r,
        header_y=header_y,
        divider_y=divider_y,
        divider_pad_x=divider_pad_x,
        menu_x=menu_x,
        menu_y=menu_y,
        menu_w=menu_w,
        menu_h=menu_h,
        item_h=item_h,
        item_gap=item_gap,
        icon_size=icon_size,
        icon_space=icon_space,
        sel_r=sel_r,
        enable_scrollbar=enable_scrollbar,
        pill_x=pill_x,
        pill_y=pill_y,
        pill_w=pill_w,
        pill_h=pill_h,
        pill_r=pill_r,
        label_x=label_x,
        label_y=label_y,
        label_w=label_w,
        label_h=label_h,
        top_bar_h=top_bar_h,
        top_bar_box_h=top_bar_box_h,
        shortcuts_y=shortcuts_y,
        font_item_size=max(14, sc(20)),
        font_header_size=max(9, sc(13)),
        font_status_size=max(12, sc(16)),
        font_key_size=max(9, sc(13)),
        font_hint_size=max(10, sc(14)),
    )


def _center_offset(pos: int, total: int) -> str:
    delta = pos - (total // 2)

    if delta >= 0:
        return f"50%+{delta}"

    return f"50%{delta}"


def generate_theme_txt(layout: ThemeLayout, mode: str = "dark") -> str:
    """Emit GRUB 2.12 theme.txt aligned pixel-for-pixel with background.png."""
    strings = I18N[layout.lang]
    countdown_text = strings["countdown"]

    if mode == "light":
        desktop_color = "#ECEEF4"
        item_color = "#2A2C3E"
        selected_item_color = "#0B0C14"
        label_color = "#161826"
    else:
        desktop_color = "#090913"
        item_color = "#DCD9F2"
        selected_item_color = "#FFFFFF"
        label_color = "#ECEAFD"

    base = f"""# Liquid Glass GRUB 2 Theme ({layout.target})
# Generated for {layout.width}x{layout.height} ({layout.num_items} items, lang={layout.lang}, theme={mode})

title-text: ""
desktop-image: "background.png"
desktop-color: "{desktop_color}"
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"

# Main boot menu (aligned inside pre-baked Liquid Glass card)
+ boot_menu {{
    left = {_center_offset(layout.menu_x, layout.width)}
    top = {_center_offset(layout.menu_y, layout.height)}
    width = {layout.menu_w}
    height = {layout.menu_h}
    item_color = "{item_color}"
    selected_item_color = "{selected_item_color}"
    item_height = {layout.item_h}
    item_padding = 0
    item_spacing = {layout.item_gap}
    icon_width = {layout.icon_size}
    icon_height = {layout.icon_size}
    item_icon_space = {layout.icon_space}
    selected_item_pixmap_style = "select_bkg_*.png"
    scrollbar = {"true" if layout.enable_scrollbar else "false"}
}}
"""

    if layout.target == "ventoy":
        return base

    return base + f"""
# Dynamic countdown label inside compact bottom Liquid Glass pill
+ label {{
    id = "__timeout__"
    left = {_center_offset(layout.label_x, layout.width)}
    top = {_center_offset(layout.label_y, layout.height)}
    width = {layout.label_w}
    height = {layout.label_h}
    align = "center"
    color = "{label_color}"
    text = "{countdown_text}"
}}

# Sleek full-width 3px hairline progress bar flush along top edge
+ progress_bar {{
    id = "__timeout__"
    left = 0%
    top = 0
    width = 100%
    height = {layout.top_bar_box_h}
    show_text = false
    text = ""
    bar_style = "progress_bar_*.png"
    highlight_style = "progress_highlight_*.png"
}}
"""
