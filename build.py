#!/usr/bin/env python3
"""Build a Liquid Glass GRUB 2 theme and optional 1:1 visual preview."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from src import ui
from src.fonts import find_system_fonts
from src.glass import (
    compute_region_luminance,
    prepare_wallpaper,
    render_keycap_pill,
    render_liquid_glass_panel,
    render_selection_slices,
    render_top_progress_slices,
)
from src.icons import generate_all_icons
from src.layout import I18N, ThemeLayout, compute_layout, generate_theme_txt
from src.picker import DEFAULT_CHOICE, pick_wallpaper_interactive
from src.preview import build_preview_image
from src.ventoy import (
    THEME_SUBPATH,
    build_ventoy_config,
    prompt_ventoy_install,
    write_ventoy_json,
)
from src.wallpapers import (
    format_relative_time,
    get_library_dir,
    list_wallpapers,
    remove_wallpaper,
    resolve_wallpaper,
    save_wallpaper,
)

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_WALLPAPER = PROJECT_ROOT / "assets" / "wallpaper.png"


def parse_resolution(value: str) -> tuple[int, int]:
    """Parse WxH resolution string such as 1920x1080."""
    parts = value.lower().strip().split("x")

    if len(parts) != 2:
        raise ValueError(f"Invalid resolution: '{value}'. Use WIDTHxHEIGHT (e.g. 1920x1080).")

    try:
        w, h = int(parts[0]), int(parts[1])
    except ValueError as exc:
        raise ValueError(f"Invalid resolution: '{value}'. Use WIDTHxHEIGHT (e.g. 1920x1080).") from exc

    if w < 640 or h < 480:
        raise ValueError("Minimum supported resolution is 640x480.")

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
    shortcuts_key = "ventoy_shortcuts" if layout.target == "ventoy" else "shortcuts"
    shortcuts = I18N[layout.lang][shortcuts_key]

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

    # Bottom Liquid Glass countdown pill (GRUB only; Ventoy has no timeout timer)
    if layout.target != "ventoy":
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
    header_key = "ventoy_header" if layout.target == "ventoy" else "header"

    draw_tracked_text(
        draw,
        (layout.card_x + layout.card_w / 2.0, layout.header_y),
        I18N[layout.lang][header_key],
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


def print_saved_wallpapers() -> None:
    """Print the saved wallpaper library table."""
    entries = list_wallpapers()
    lib_dir = get_library_dir()

    ui.banner("liquid-glass-grub · library", "Saved wallpapers cache")

    if not entries:
        ui.info(f"No saved wallpapers yet ({lib_dir})")
        if sys.stdout.isatty():
            print("")
        return

    ui.kv("Directory", str(lib_dir))
    ui.kv("Saved", str(len(entries)))

    if sys.stdout.isatty():
        print("")

    max_id = max(len(e.get("id", "")) for e in entries)

    for idx, entry in enumerate(entries, start=1):
        entry_id = entry.get("id", "").ljust(max_id)
        dims = f"{entry.get('width', '?')}x{entry.get('height', '?')}".ljust(9)
        theme = entry.get("detected_theme", "?").ljust(5)
        age = format_relative_time(entry.get("last_used", ""))
        ui.info(f"{idx:>2}  {entry_id}  {dims}  {theme}  {age}")

    if sys.stdout.isatty():
        print("")


def select_wallpaper_source(args: argparse.Namespace) -> Path | None:
    """Resolve the wallpaper path from CLI arg, interactive picker, or default."""
    if args.wallpaper is None:
        entries = list_wallpapers()
        if entries and sys.stdin.isatty():
            choice = pick_wallpaper_interactive(entries, DEFAULT_WALLPAPER)
            if choice is None:
                return None
            if choice == DEFAULT_CHOICE:
                return DEFAULT_WALLPAPER
            path, _ = resolve_wallpaper(choice)
            return path
        return DEFAULT_WALLPAPER

    if args.wallpaper == DEFAULT_CHOICE:
        return DEFAULT_WALLPAPER

    path, _ = resolve_wallpaper(args.wallpaper)
    return path


def build_theme(args: argparse.Namespace) -> None:
    """Orchestrate full GRUB theme build and optional preview export."""
    width, height = parse_resolution(args.resolution)
    target = "ventoy" if args.ventoy else "grub"
    subtitle = (
        "Liquid Glass theme builder for Ventoy USB"
        if args.ventoy
        else "Liquid Glass theme builder for GRUB 2"
    )
    ui.banner("liquid-glass-grub · builder", subtitle)

    wallpaper = select_wallpaper_source(args)

    if wallpaper is None:
        ui.info("Cancelled.")
        return

    if not wallpaper.is_file():
        raise FileNotFoundError(f"Wallpaper not found: {wallpaper}")

    if args.output:
        base_out_dir = Path(args.output).expanduser().resolve()
    elif args.ventoy:
        base_out_dir = (PROJECT_ROOT / "dist" / "liquid-glass-ventoy").resolve()
    else:
        base_out_dir = (PROJECT_ROOT / "dist" / "liquid-glass").resolve()

    out_dir = base_out_dir / THEME_SUBPATH if args.ventoy else base_out_dir
    icons_dir = out_dir / "icons"
    out_dir.mkdir(parents=True, exist_ok=True)

    layout = compute_layout(
        width=width,
        height=height,
        num_items=args.items,
        lang=args.lang,
        target=target,
    )
    font_regular, font_semibold = find_system_fonts(args.font_regular, args.font_semibold)

    # Resolve automatic Light/Dark contrast modes from the resized wallpaper
    wallpaper_img = prepare_wallpaper(wallpaper, layout.width, layout.height)
    card_mode, shortcuts_mode, top_bar_mode = resolve_theme_modes(
        wallpaper_img,
        layout,
        args.theme,
    )

    total_steps = 4 if args.ventoy else 3
    ui.kv("Target", "Ventoy USB" if args.ventoy else "GRUB 2")
    ui.kv("Resolution", f"{width}x{height}")
    ui.kv("Menu items", str(args.items))
    ui.kv("UI language", args.lang)
    ui.kv("Theme mode", f"{args.theme} (card={card_mode}, shortcuts={shortcuts_mode})")
    ui.kv("Wallpaper", wallpaper.name)
    ui.kv("Output dir", str(base_out_dir))

    # 1. Pre-baked Liquid Glass background
    ui.step(f"1/{total_steps}", "Rendering Liquid Glass optics")
    background = build_background(
        wallpaper_img,
        layout,
        font_regular,
        font_semibold,
        card_mode=card_mode,
        shortcuts_mode=shortcuts_mode,
    )
    background.convert("RGB").save(out_dir / "background.png", format="PNG", optimize=True)
    ui.ok("Rendered background.png")

    # 2. 3-slice selection pill pixmaps (exact item_height)
    ui.step(f"2/{total_steps}", "Generating UI slices & icons")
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

    # 3. Top-edge hairline progress bar slices (GRUB only)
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

    if target == "ventoy":
        for stale in ("progress_bar_c.png", "progress_highlight_c.png"):
            stale_path = out_dir / stale
            if stale_path.exists():
                stale_path.unlink()
    else:
        bar_c, hl_c = render_top_progress_slices(
            box_h=layout.top_bar_box_h,
            line_h=layout.top_bar_h,
            mode=top_bar_mode,
        )
        bar_c.save(out_dir / "progress_bar_c.png", format="PNG", optimize=True)
        hl_c.save(out_dir / "progress_highlight_c.png", format="PNG", optimize=True)

    # 4. Minimalist icon set (white on dark glass, charcoal on light glass)
    icon_color = (20, 22, 36, 255) if card_mode == "light" else (255, 255, 255, 255)
    generated_icons = generate_all_icons(icons_dir, size=layout.icon_size, color=icon_color)
    ui.ok(f"Generated selection slices & {len(generated_icons)} minimalist icons")

    # Remove any stale PF2 font files from earlier builds (GRUB uses its built-in default font)
    for stale_pf2 in out_dir.glob("*.pf2"):
        stale_pf2.unlink()

    # 5. Generate pixel-aligned theme.txt
    ui.step(f"3/{total_steps}", "Writing theme configuration")
    theme_txt = generate_theme_txt(layout, mode=card_mode)
    (out_dir / "theme.txt").write_text(theme_txt, encoding="utf-8")
    ui.ok(f"Theme built at: {out_dir}")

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
        ui.ok(f"Preview generated: {preview_path}")

    # 7. Save wallpaper to local library after a successful build
    saved_entry = None
    is_new = False
    if not args.no_save:
        saved_entry, is_new = save_wallpaper(wallpaper, card_mode, DEFAULT_WALLPAPER)

    if saved_entry is not None and is_new:
        ui.ok(f"Saved wallpaper to library: {saved_entry['id']}")

    # 8. Ventoy bundle: generate ventoy.json and offer USB install or print copy commands
    if args.ventoy:
        ui.step(f"4/{total_steps}", "Packaging Ventoy bundle")
        ventoy_config = build_ventoy_config(width=width, height=height, card_mode=card_mode)
        json_path = base_out_dir / "ventoy.json"
        write_ventoy_json(json_path, ventoy_config)
        ui.ok(f"Generated {json_path}")

        prompt_ventoy_install(
            bundle_dir=base_out_dir,
            theme_src_dir=out_dir,
            ventoy_config=ventoy_config,
            explicit_dir=args.ventoy_dir,
        )
    else:
        ui.done_box("Build complete!")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a Liquid Glass GRUB 2 theme (iOS 26 style)."
    )
    parser.add_argument(
        "--wallpaper",
        default=None,
        help="Image path or saved wallpaper ID (opens interactive picker if omitted and saved wallpapers exist).",
    )
    parser.add_argument(
        "--list-wallpapers",
        action="store_true",
        help="List wallpapers saved in the local library and exit.",
    )
    parser.add_argument(
        "--remove-wallpaper",
        default=None,
        metavar="ID",
        help="Remove a saved wallpaper from the local library by ID or index.",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Do not save the wallpaper to the local library after building.",
    )
    parser.add_argument(
        "--pick-wallpaper",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--resolution",
        default="1920x1080",
        help="Target resolution in WIDTHxHEIGHT format (default: 1920x1080).",
    )
    parser.add_argument(
        "--items",
        type=int,
        default=4,
        help="Number of visible boot menu entries to size the card (default: 4).",
    )
    parser.add_argument(
        "--lang",
        choices=("pt", "en"),
        default="pt",
        help="UI language for GRUB screen copy (default: pt).",
    )
    parser.add_argument(
        "--theme",
        choices=("auto", "dark", "light"),
        default="auto",
        help="Glass and text contrast mode (default: auto).",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output directory (default: dist/liquid-glass, or dist/liquid-glass-ventoy with --ventoy).",
    )
    parser.add_argument(
        "--ventoy",
        action="store_true",
        help="Build a Ventoy-tailored theme bundle (ventoy/themes/liquid-glass + ventoy.json, Ventoy keycaps, no timeout bar).",
    )
    parser.add_argument(
        "--ventoy-dir",
        default=None,
        metavar="DIR",
        help="Optional mounted Ventoy USB path to copy the theme into (used with --ventoy).",
    )
    parser.add_argument(
        "--preview",
        default=None,
        help="Optional path to save a 1:1 PNG preview of the theme.",
    )
    parser.add_argument(
        "--font-regular",
        default=None,
        help="Optional .ttf font path for static shortcut labels on background.png.",
    )
    parser.add_argument(
        "--font-semibold",
        default=None,
        help="Optional .ttf font path for static header and keycaps on background.png.",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.list_wallpapers:
            print_saved_wallpapers()
            return

        if args.remove_wallpaper is not None:
            removed = remove_wallpaper(args.remove_wallpaper)
            ui.ok(f"Removed saved wallpaper: {removed['id']}")
            return

        if args.pick_wallpaper:
            entries = list_wallpapers()
            if not entries or not sys.stdin.isatty():
                print(DEFAULT_CHOICE)
                return

            choice = pick_wallpaper_interactive(entries, DEFAULT_WALLPAPER)
            if choice is None:
                sys.exit(130)

            print(choice)
            return

        build_theme(args)
    except KeyboardInterrupt:
        ui.err("Cancelled.")
        sys.exit(130)
    except (FileNotFoundError, ValueError, OSError) as exc:
        ui.err(str(exc))
        sys.exit(1)


if __name__ == "__main__":
    main()
