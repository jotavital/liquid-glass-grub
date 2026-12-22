#!/usr/bin/env python3
"""Build a Liquid Glass GRUB 2 theme and optional 1:1 visual preview."""

from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from src.fonts import find_system_fonts
from src.glass import (
    compute_region_luminance,
    prepare_wallpaper,
    render_keycap_pill,
    render_liquid_glass_panel,
    render_selection_pill,
    render_selection_slices,
    render_top_progress_slices,
)
from src.icons import generate_all_icons
from src.layout import I18N, ThemeLayout, compute_layout, generate_theme_txt

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_WALLPAPER = PROJECT_ROOT / "assets" / "wallpaper.png"


def parse_resolution(value: str) -> tuple[int, int]:
    """Parse WxH resolution string such as 1920x1080."""
    parts = value.lower().strip().split("x")

    if len(parts) != 2:
        raise ValueError(f"Resolução inválida: {value}. Use formato LARGURAxALTURA (ex: 1920x1080).")

    w, h = int(parts[0]), int(parts[1])

    if w < 640 or h < 480:
        raise ValueError("A resolução mínima suportada é 640x480.")

    return w, h


def draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    tracking: float = 0.0,
    anchor_x: str = "center",
) -> None:
    """Draw text with optional letter spacing."""
    widths = [font.getlength(ch) for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)

    x, y = xy
    if anchor_x == "center":
        x -= total_w / 2.0

    for ch, cw in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += cw + tracking


def draw_arrow_glyph(
    canvas: Image.Image,
    cx: float,
    cy: float,
    direction: str,
    scale: float,
    color: tuple[int, int, int, int] = (255, 255, 255, 240),
) -> None:
    """Composite a 4x-supersampled symmetric geometric arrow centered at (cx, cy)."""
    arrow_px = max(12, int(round(14 * scale)))
    ss = 4
    hi = arrow_px * ss
    glyph = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    d = ImageDraw.Draw(glyph)

    mid = hi / 2.0
    stem_top = hi * 0.22
    stem_bot = hi * 0.78
    wing_dx = hi * 0.24
    wing_dy = hi * 0.22
    stroke = max(4, int(round(1.55 * scale * ss)))

    # Vertical stem
    d.line([(mid, stem_top), (mid, stem_bot)], fill=color, width=stroke)

    # Symmetric 45-degree chevron arrowhead
    if direction == "up":
        head = [
            (mid - wing_dx, stem_top + wing_dy),
            (mid, stem_top),
            (mid + wing_dx, stem_top + wing_dy),
        ]
    else:
        head = [
            (mid - wing_dx, stem_bot - wing_dy),
            (mid, stem_bot),
            (mid + wing_dx, stem_bot - wing_dy),
        ]

    d.line(head, fill=color, width=stroke, joint="curve")

    # Round tips cleanly for optical symmetry
    cap_r = stroke / 2.0
    for px, py in (head[0], head[1], head[2], (mid, stem_bot if direction == "up" else stem_top)):
        d.ellipse((px - cap_r, py - cap_r, px + cap_r, py + cap_r), fill=color)

    small = glyph.resize((arrow_px, arrow_px), Image.Resampling.LANCZOS)
    dest_x = int(round(cx - arrow_px / 2.0))
    dest_y = int(round(cy - arrow_px / 2.0))
    canvas.alpha_composite(small, (dest_x, dest_y))


def render_shortcuts_bar(
    canvas: Image.Image,
    layout: ThemeLayout,
    font_key: ImageFont.FreeTypeFont,
    font_hint: ImageFont.FreeTypeFont,
    mode: str = "dark",
) -> Image.Image:
    """Render bottom shortcut hints with Liquid Glass keycaps and plain labels."""
    s = layout.scale
    is_light = mode == "light"
    key_ink = (20, 22, 36, 238) if is_light else (255, 255, 255, 240)
    label_ink = (28, 30, 48, 200) if is_light else (226, 224, 248, 178)
    shortcuts = I18N[layout.lang]["shortcuts"]

    key_h = max(20, int(round(30 * s)))
    key_r = max(6, int(round(9 * s)))
    key_gap = max(4, int(round(6 * s)))
    key_label_gap = max(6, int(round(10 * s)))
    group_gap = max(18, int(round(30 * s)))
    pad_x = max(8, int(round(12 * s)))

    # Measure every group so the entire bar is mathematically centered
    measured_groups = []
    total_w = 0

    for keys, label in shortcuts:
        key_widths = []

        for key in keys:
            if key in ("↑", "↓"):
                kw = key_h
            else:
                kw = max(key_h, int(round(font_key.getlength(key) + pad_x * 2)))
            key_widths.append(kw)

        keys_w = sum(key_widths) + key_gap * max(0, len(keys) - 1)
        label_w = int(round(font_hint.getlength(label)))
        group_w = keys_w + key_label_gap + label_w
        measured_groups.append((keys, key_widths, label, group_w))
        total_w += group_w

    total_w += group_gap * max(0, len(measured_groups) - 1)

    cur_x = (layout.width - total_w) // 2
    key_y = layout.shortcuts_y

    # First pass: bake Liquid Glass keycap pills directly onto canvas
    group_positions = []

    for keys, key_widths, label, group_w in measured_groups:
        kx = cur_x
        key_boxes = []

        for key, kw in zip(keys, key_widths):
            canvas = render_keycap_pill(
                base_img=canvas,
                box=(kx, key_y, kw, key_h),
                radius=key_r,
                scale=s,
                mode=mode,
            )
            key_boxes.append((key, kx, key_y, kw, key_h))
            kx += kw + key_gap

        label_x = kx - key_gap + key_label_gap
        group_positions.append((key_boxes, label, label_x))
        cur_x += group_w + group_gap

    # Second pass: draw crisp key glyphs and plain normal labels
    overlay = Image.new("RGBA", (layout.width, layout.height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    for key_boxes, label, label_x in group_positions:
        for key, kx, ky, kw, kh in key_boxes:
            if key == "↑":
                draw_arrow_glyph(overlay, kx + kw / 2.0, ky + kh / 2.0, "up", scale=s, color=key_ink)
            elif key == "↓":
                draw_arrow_glyph(overlay, kx + kw / 2.0, ky + kh / 2.0, "down", scale=s, color=key_ink)
            else:
                bbox = font_key.getbbox(key)
                tw = bbox[2] - bbox[0]
                th = bbox[3] - bbox[1]
                tx = kx + (kw - tw) / 2.0 - bbox[0]
                ty = ky + (kh - th) / 2.0 - bbox[1]
                draw.text((tx, ty), key, font=font_key, fill=key_ink)

        l_bbox = font_hint.getbbox(label)
        lh = l_bbox[3] - l_bbox[1]
        ly = key_y + (key_h - lh) / 2.0 - l_bbox[1]
        draw.text((label_x, ly), label, font=font_hint, fill=label_ink)

    canvas.alpha_composite(overlay)

    return canvas


def build_background(
    canvas: Image.Image,
    layout: ThemeLayout,
    font_regular: Path,
    font_semibold: Path,
    card_mode: str = "dark",
    shortcuts_mode: str = "dark",
) -> Image.Image:
    """Render the complete pre-baked Liquid Glass background.png."""
    s = layout.scale
    is_light = card_mode == "light"

    # Main Liquid Glass card
    canvas = render_liquid_glass_panel(
        base_img=canvas,
        box=(layout.card_x, layout.card_y, layout.card_w, layout.card_h),
        radius=layout.card_r,
        blur_radius=22.0 * s,
        edge_width=32.0 * s,
        refract_strength=17.0 * s,
        chromatic_shift=2.0 * s,
        tint_top=36,
        tint_bottom=14,
        shadow_alpha=155,
        shadow_dy=int(round(16 * s)),
        shadow_blur=max(6, int(round(30 * s))),
        stroke_width=max(1.0, 1.8 * s),
        mode=card_mode,
    )

    # Bottom Liquid Glass countdown pill
    canvas = render_liquid_glass_panel(
        base_img=canvas,
        box=(layout.pill_x, layout.pill_y, layout.pill_w, layout.pill_h),
        radius=layout.pill_r,
        blur_radius=18.0 * s,
        edge_width=22.0 * s,
        refract_strength=12.0 * s,
        chromatic_shift=1.4 * s,
        tint_top=38,
        tint_bottom=16,
        shadow_alpha=135,
        shadow_dy=int(round(10 * s)),
        shadow_blur=max(5, int(round(22 * s))),
        stroke_width=max(1.0, 1.6 * s),
        mode=card_mode,
    )

    # Header text & subtle divider inside the main card
    overlay = Image.new("RGBA", (layout.width, layout.height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_header = ImageFont.truetype(str(font_semibold), layout.font_header_size)
    font_key = ImageFont.truetype(str(font_semibold), layout.font_key_size)
    font_hint = ImageFont.truetype(str(font_regular), layout.font_hint_size)

    header_fill = (24, 26, 42, 168) if is_light else (235, 232, 255, 152)
    divider_fill = (20, 22, 38, 34) if is_light else (255, 255, 255, 28)

    draw_tracked_text(
        draw,
        (layout.card_x + layout.card_w / 2.0, layout.header_y),
        I18N[layout.lang]["header"],
        font_header,
        fill=header_fill,
        tracking=2.4 * s,
        anchor_x="center",
    )

    draw.line(
        (
            layout.card_x + layout.divider_pad_x,
            layout.divider_y,
            layout.card_x + layout.card_w - layout.divider_pad_x,
            layout.divider_y,
        ),
        fill=divider_fill,
        width=max(1, int(round(s))),
    )
    canvas.alpha_composite(overlay)

    # Bottom shortcuts bar with Liquid Glass keycaps
    canvas = render_shortcuts_bar(
        canvas,
        layout,
        font_key=font_key,
        font_hint=font_hint,
        mode=shortcuts_mode,
    )

    return canvas


def build_preview_image(
    background: Image.Image,
    layout: ThemeLayout,
    icons_dir: Path,
    font_regular: Path,
    font_semibold: Path,
    card_mode: str = "dark",
    top_bar_mode: str = "dark",
) -> Image.Image:
    """Render a faithful 1:1 preview matching the exact theme.txt coordinates."""
    preview = background.copy()
    overlay = Image.new("RGBA", (layout.width, layout.height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    is_light = card_mode == "light"

    strings = I18N[layout.lang]

    if layout.num_items == 4:
        items = strings["sample_items_4"]
        selected_idx = 2
    else:
        pool = strings["sample_items_generic"]
        items = [pool[i % len(pool)] for i in range(layout.num_items)]
        selected_idx = min(2, layout.num_items - 1)

    font_item = ImageFont.truetype(str(font_regular), layout.font_item_size)
    font_selected = ImageFont.truetype(str(font_semibold), layout.font_item_size)
    font_status = ImageFont.truetype(str(font_regular), layout.font_status_size)

    icon_pad_left = int(round(18 * layout.scale))

    sel_text_color = (11, 12, 20, 255) if is_light else (255, 255, 255, 255)
    item_text_color = (42, 44, 62, 224) if is_light else (220, 217, 242, 206)
    status_color = (22, 24, 38, 240) if is_light else (236, 234, 253, 230)

    for idx, (label, icon_name) in enumerate(items):
        ry = layout.menu_y + idx * (layout.item_h + layout.item_gap)
        rx = layout.menu_x
        is_selected = idx == selected_idx

        if is_selected:
            sel_pill = render_selection_pill(
                layout.menu_w,
                layout.item_h,
                layout.sel_r,
                scale=layout.scale,
                mode=card_mode,
            )
            overlay.alpha_composite(sel_pill, (rx, ry))

        if icon_name:
            icon_path = icons_dir / f"{icon_name}.png"
            if icon_path.is_file():
                icon = Image.open(icon_path).convert("RGBA")
                if icon.size != (layout.icon_size, layout.icon_size):
                    icon = icon.resize(
                        (layout.icon_size, layout.icon_size),
                        Image.Resampling.LANCZOS,
                    )

                if not is_selected:
                    alpha = icon.getchannel("A").point(lambda p: int(p * 0.84))
                    icon.putalpha(alpha)

                iy = ry + (layout.item_h - layout.icon_size) // 2
                overlay.alpha_composite(icon, (rx + icon_pad_left, iy))

        cur_font = font_selected if is_selected else font_item
        color = sel_text_color if is_selected else item_text_color
        bbox = cur_font.getbbox(label)
        th = bbox[3] - bbox[1]
        tx = rx + icon_pad_left + layout.icon_size + layout.icon_space
        ty = ry + (layout.item_h - th) / 2.0 - bbox[1]
        draw.text((tx, ty), label, font=cur_font, fill=color)

    # Centered countdown label inside compact bottom pill
    status_text = strings["countdown_sample"]
    s_bbox = font_status.getbbox(status_text)
    sw = s_bbox[2] - s_bbox[0]
    sh = s_bbox[3] - s_bbox[1]
    sx = layout.pill_x + (layout.pill_w - sw) / 2.0 - s_bbox[0]
    sy = layout.pill_y + (layout.pill_h - sh) / 2.0 - s_bbox[1]
    draw.text((sx, sy), status_text, font=font_status, fill=status_color)

    # Full-width 3px hairline progress bar flush along the top edge (70% preview)
    bar_line_h = layout.top_bar_h
    fill_w = int(round(layout.width * 0.70))

    if top_bar_mode == "light":
        draw.rectangle((0, 0, layout.width - 1, bar_line_h - 1), fill=(18, 20, 36, 42))
        draw.rectangle((0, 0, fill_w - 1, bar_line_h - 1), fill=(18, 20, 36, 215))
        draw.rectangle((0, bar_line_h, fill_w - 1, bar_line_h), fill=(18, 20, 36, 68))
    else:
        draw.rectangle((0, 0, layout.width - 1, bar_line_h - 1), fill=(255, 255, 255, 36))
        draw.rectangle((0, 0, fill_w - 1, bar_line_h - 1), fill=(240, 238, 255, 245))
        draw.rectangle((0, bar_line_h, fill_w - 1, bar_line_h), fill=(210, 204, 255, 90))

    preview.alpha_composite(overlay)

    return preview


def resolve_theme_modes(
    wallpaper_img: Image.Image,
    layout: ThemeLayout,
    requested_theme: str,
) -> tuple[str, str, str]:
    """Resolve (card_mode, shortcuts_mode, top_bar_mode) from auto luminance or flag."""
    if requested_theme in ("dark", "light"):
        return requested_theme, requested_theme, requested_theme

    threshold = 140.0
    card_lum = compute_region_luminance(
        wallpaper_img,
        (layout.card_x, layout.card_y, layout.card_w, layout.card_h),
    )
    shortcuts_lum = compute_region_luminance(
        wallpaper_img,
        (0, max(0, layout.shortcuts_y - int(round(20 * layout.scale))), layout.width, int(round(80 * layout.scale))),
    )
    top_lum = compute_region_luminance(
        wallpaper_img,
        (0, 0, layout.width, max(8, int(round(24 * layout.scale)))),
    )

    card_mode = "light" if card_lum >= threshold else "dark"
    shortcuts_mode = "light" if shortcuts_lum >= threshold else "dark"
    top_mode = "light" if top_lum >= threshold else "dark"

    return card_mode, shortcuts_mode, top_mode


def build_theme(args: argparse.Namespace) -> None:
    """Orchestrate full GRUB theme build and optional preview export."""
    width, height = parse_resolution(args.resolution)
    wallpaper = Path(args.wallpaper).expanduser().resolve()

    if not wallpaper.is_file():
        raise FileNotFoundError(f"Wallpaper não encontrado: {wallpaper}")

    out_dir = Path(args.output).expanduser().resolve()
    icons_dir = out_dir / "icons"
    out_dir.mkdir(parents=True, exist_ok=True)

    layout = compute_layout(width=width, height=height, num_items=args.items, lang=args.lang)
    font_regular, font_semibold = find_system_fonts(args.font_regular, args.font_semibold)

    # Resolve automatic Light/Dark contrast modes from the resized wallpaper
    wallpaper_img = prepare_wallpaper(wallpaper, layout.width, layout.height)
    card_mode, shortcuts_mode, top_bar_mode = resolve_theme_modes(
        wallpaper_img,
        layout,
        args.theme,
    )

    # 1. Pre-baked Liquid Glass background
    background = build_background(
        wallpaper_img,
        layout,
        font_regular,
        font_semibold,
        card_mode=card_mode,
        shortcuts_mode=shortcuts_mode,
    )
    background.convert("RGB").save(out_dir / "background.png", format="PNG", optimize=True)

    # 2. 3-slice selection pill pixmaps (exact item_height)
    sel_w, sel_c, sel_e = render_selection_slices(
        layout.menu_w,
        layout.item_h,
        layout.sel_r,
        scale=layout.scale,
        mode=card_mode,
    )
    sel_w.save(out_dir / "select_bkg_w.png", format="PNG", optimize=True)
    sel_c.save(out_dir / "select_bkg_c.png", format="PNG", optimize=True)
    sel_e.save(out_dir / "select_bkg_e.png", format="PNG", optimize=True)

    # 3. Top-edge hairline progress bar slices (padded to 24px box height)
    for stale in (
        "ring_center.png",
        "ring_tick.png",
        "progress_bar_w.png",
        "progress_bar_e.png",
        "progress_highlight_w.png",
        "progress_highlight_e.png",
    ):
        stale_path = out_dir / stale
        if stale_path.exists():
            stale_path.unlink()

    bar_c, hl_c = render_top_progress_slices(
        box_h=layout.top_bar_box_h,
        line_h=layout.top_bar_h,
        mode=top_bar_mode,
    )
    bar_c.save(out_dir / "progress_bar_c.png", format="PNG", optimize=True)
    hl_c.save(out_dir / "progress_highlight_c.png", format="PNG", optimize=True)

    # 4. Minimalist icon set (white on dark glass, charcoal on light glass)
    icon_color = (20, 22, 36, 255) if card_mode == "light" else (255, 255, 255, 255)
    generate_all_icons(icons_dir, size=layout.icon_size, color=icon_color)

    # Remove any stale PF2 font files from earlier builds (GRUB uses its built-in default font)
    for stale_pf2 in out_dir.glob("*.pf2"):
        stale_pf2.unlink()

    # 5. Generate pixel-aligned theme.txt
    theme_txt = generate_theme_txt(layout, mode=card_mode)
    (out_dir / "theme.txt").write_text(theme_txt, encoding="utf-8")

    # 6. Optional 1:1 preview image
    if args.preview:
        preview_path = Path(args.preview).expanduser().resolve()
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        preview = build_preview_image(
            background,
            layout,
            icons_dir,
            font_regular,
            font_semibold,
            card_mode=card_mode,
            top_bar_mode=top_bar_mode,
        )
        preview.convert("RGB").save(preview_path, format="PNG", optimize=True)
        print(f"Preview gerado: {preview_path}")

    print(
        f"Tema gerado em: {out_dir} "
        f"({width}x{height}, {args.items} itens, lang={args.lang}, "
        f"theme={args.theme} [card={card_mode}, shortcuts={shortcuts_mode}, bar={top_bar_mode}])"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Gera um tema GRUB 2 com estética Liquid Glass (estilo iOS 26)."
    )
    parser.add_argument(
        "--wallpaper",
        default=str(DEFAULT_WALLPAPER),
        help="Caminho da imagem de fundo (default: assets/wallpaper.png).",
    )
    parser.add_argument(
        "--resolution",
        default="1920x1080",
        help="Resolução alvo no formato LARGURAxALTURA (default: 1920x1080).",
    )
    parser.add_argument(
        "--items",
        type=int,
        default=4,
        help="Número de itens visíveis no menu para dimensionar o card (default: 4).",
    )
    parser.add_argument(
        "--lang",
        choices=("pt", "en"),
        default="pt",
        help="Idioma dos textos da tela do GRUB (default: pt).",
    )
    parser.add_argument(
        "--theme",
        choices=("auto", "dark", "light"),
        default="auto",
        help="Modo de contraste do vidro/texto (default: auto).",
    )
    parser.add_argument(
        "--output",
        default=str(PROJECT_ROOT / "dist" / "liquid-glass"),
        help="Diretório de saída do tema (default: dist/liquid-glass).",
    )
    parser.add_argument(
        "--preview",
        default=None,
        help="Caminho opcional para salvar uma prévia PNG 1:1 do tema.",
    )
    parser.add_argument(
        "--font-regular",
        default=None,
        help="Caminho opcional de arquivo .ttf regular.",
    )
    parser.add_argument(
        "--font-semibold",
        default=None,
        help="Caminho opcional de arquivo .ttf semibold/bold.",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    build_theme(args)


if __name__ == "__main__":
    main()
