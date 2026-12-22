"""Shared geometry, i18n copy, and GRUB 2 theme.txt generation."""

from __future__ import annotations

from dataclasses import dataclass

I18N: dict[str, dict] = {
    "pt": {
        "header": "ESCOLHA O SISTEMA",
        "countdown": "Iniciando em %ds",
        "countdown_sample": "Iniciando em 8s",
        "shortcuts": [
            (["↑", "↓"], "Navegar"),
            (["Enter"], "Iniciar"),
            (["E"], "Editar"),
            (["C"], "Console"),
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
    },
    "en": {
        "header": "CHOOSE SYSTEM",
        "countdown": "Booting in %ds",
        "countdown_sample": "Booting in 8s",
        "shortcuts": [
            (["↑", "↓"], "Navigate"),
            (["Enter"], "Boot"),
            (["E"], "Edit"),
            (["C"], "Console"),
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
) -> ThemeLayout:
    """Compute proportional pixel-exact layout for any resolution and item count."""
    if lang not in I18N:
        raise ValueError(f"Idioma não suportado: {lang}. Use 'pt' ou 'en'.")

    if num_items < 1:
        raise ValueError("--items precisa ser >= 1.")

    s = height / 1080.0
    sc = lambda v: int(round(v * s))  # noqa: E731

    card_w = min(sc(700), width - sc(80))
    card_r = sc(38)
    item_h = sc(70)
    item_gap = sc(10)
    menu_pad_x = sc(32)
    header_zone = sc(94)
    bottom_pad = sc(28)

    menu_w = card_w - menu_pad_x * 2
    menu_h = num_items * item_h + (num_items - 1) * item_gap
    card_h = header_zone + menu_h + bottom_pad

    pill_w = min(sc(228), width - sc(120))
    pill_h = sc(52)
    pill_r = pill_h // 2
    card_pill_gap = sc(34)

    # Center the combined (card + gap + pill) block slightly above mathematical center
    group_h = card_h + card_pill_gap + pill_h
    card_y = max(sc(60), (height - group_h) // 2 - sc(12))
    card_x = (width - card_w) // 2

    header_y = card_y + sc(32)
    divider_y = card_y + sc(70)
    divider_pad_x = sc(40)

    menu_x = card_x + menu_pad_x
    menu_y = card_y + header_zone

    icon_size = max(16, sc(30))
    icon_space = sc(20)
    sel_r = sc(20)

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

    shortcuts_y = height - sc(74)

    return ThemeLayout(
        width=width,
        height=height,
        scale=s,
        num_items=num_items,
        lang=lang,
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

    return f"""# Liquid Glass GRUB 2 Theme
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
    scrollbar = false
}}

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
