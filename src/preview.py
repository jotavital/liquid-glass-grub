"""1:1 visual preview renderer matching the exact GRUB 2 theme.txt layout."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from src.glass import render_selection_pill
from src.layout import I18N, ThemeLayout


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
    visible_rows = max(
        1,
        (layout.menu_h + layout.item_gap) // (layout.item_h + layout.item_gap),
    )

    if layout.target == "ventoy":
        pool = strings["ventoy_sample_items"]
        items = [pool[i % len(pool)] for i in range(visible_rows)]
        selected_idx = min(1, visible_rows - 1)
    elif layout.num_items == 4 and visible_rows >= 4:
        items = strings["sample_items_4"]
        selected_idx = 2
    else:
        pool = strings["sample_items_generic"]
        items = [pool[i % len(pool)] for i in range(visible_rows)]
        selected_idx = min(2, visible_rows - 1)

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

    if layout.target != "ventoy":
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
