"""Pure-Pillow Liquid Glass optical rendering engine (no NumPy required)."""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter


def compute_region_luminance(
    img: Image.Image,
    box: tuple[int, int, int, int],
) -> float:
    """Compute average perceptual luminance (0..255) inside a clamped box."""
    x, y, w, h = box
    left = max(0, min(x, img.width - 1))
    top = max(0, min(y, img.height - 1))
    right = max(left + 1, min(x + w, img.width))
    bottom = max(top + 1, min(y + h, img.height))

    crop = img.convert("RGB").crop((left, top, right, bottom))
    # Downscale large regions for fast mean calculation
    sample = crop.resize((64, 36), Image.Resampling.BILINEAR)
    pixels = list(sample.getdata())

    if not pixels:
        return 0.0

    total = sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in pixels)

    return total / len(pixels)


def prepare_wallpaper(path: Path, target_w: int, target_h: int) -> Image.Image:
    """Crop source wallpaper to target aspect ratio and resize with Lanczos."""
    source = Image.open(path).convert("RGBA")
    src_w, src_h = source.size
    target_ratio = target_w / target_h
    src_ratio = src_w / src_h

    if abs(src_ratio - target_ratio) < 0.005:
        cropped = source
    elif src_ratio > target_ratio:
        crop_h = src_h
        crop_w = int(round(src_h * target_ratio))
        left = (src_w - crop_w) // 2
        cropped = source.crop((left, 0, left + crop_w, crop_h))
    else:
        crop_w = src_w
        crop_h = int(round(src_w / target_ratio))
        top = int(round((src_h - crop_h) * 0.36))
        cropped = source.crop((0, top, crop_w, top + crop_h))

    if cropped.size == (target_w, target_h):
        return cropped

    return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)


def rounded_rect_mask(w: int, h: int, radius: int, scale: int = 4) -> Image.Image:
    """Create a smooth antialiased rounded rectangle alpha mask via supersampling."""
    clamped_r = max(0, min(radius, w // 2, h // 2))
    hi_w, hi_h, hi_r = w * scale, h * scale, clamped_r * scale

    mask = Image.new("L", (hi_w, hi_h), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, hi_w - 1, hi_h - 1), radius=hi_r, fill=255)

    return mask.resize((w, h), Image.Resampling.LANCZOS)


def rounded_rect_border_mask(
    w: int,
    h: int,
    radius: int,
    stroke_width: float,
    inset: float = 0.0,
    scale: int = 4,
) -> Image.Image:
    """Create an antialiased rounded rectangle stroke mask."""
    hi_w, hi_h = w * scale, h * scale
    hi_inset = int(round(inset * scale))
    hi_r = max(1, int(round((radius - inset) * scale)))
    hi_stroke = max(1, int(round(stroke_width * scale)))

    mask = Image.new("L", (hi_w, hi_h), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle(
        (hi_inset, hi_inset, hi_w - 1 - hi_inset, hi_h - 1 - hi_inset),
        radius=hi_r,
        outline=255,
        width=hi_stroke,
    )

    return mask.resize((w, h), Image.Resampling.LANCZOS)


def rounded_rect_sdf_and_inward_normal(
    x: float,
    y: float,
    w: float,
    h: float,
    radius: float,
) -> tuple[float, float, float]:
    """Return signed distance (negative inside) and inward unit normal."""
    hw = w / 2.0
    hh = h / 2.0
    cx = x - hw
    cy = y - hh

    qx = abs(cx) - (hw - radius)
    qy = abs(cy) - (hh - radius)

    dx = max(qx, 0.0)
    dy = max(qy, 0.0)
    outside = math.hypot(dx, dy)
    inside = min(max(qx, qy), 0.0)
    sdf = outside + inside - radius

    if outside > 1e-6:
        nx = dx / outside
        ny = dy / outside
    else:
        nx, ny = (1.0, 0.0) if qx > qy else (0.0, 1.0)

    out_x = math.copysign(nx, cx) if abs(cx) > 1e-6 else 0.0
    out_y = math.copysign(ny, cy) if abs(cy) > 1e-6 else 0.0

    return sdf, -out_x, -out_y


def refract_roi(
    roi: Image.Image,
    pad: int,
    w: int,
    h: int,
    radius: int,
    edge_width: float,
    strength: float,
    cols: int = 56,
    rows: int = 36,
) -> Image.Image:
    """Warp the padded ROI using a rounded-rect optical lens refraction mesh."""
    def sample_point(px: float, py: float) -> tuple[float, float]:
        sdf, in_x, in_y = rounded_rect_sdf_and_inward_normal(px, py, w, h, radius)
        depth = max(0.0, -sdf)

        if depth >= edge_width or edge_width <= 0.0:
            return px + pad, py + pad

        t = 1.0 - (depth / edge_width)
        curve = (t ** 2.15) * (0.35 + 0.65 * math.sin(t * math.pi * 0.5))
        disp = strength * curve

        src_x = min(max(px + pad + in_x * disp, 0.0), roi.width - 1.0)
        src_y = min(max(py + pad + in_y * disp, 0.0), roi.height - 1.0)

        return src_x, src_y

    cols = max(1, min(cols, w // 2))
    rows = max(1, min(rows, h // 2))

    mesh = []
    step_x = w / cols
    step_y = h / rows

    for row in range(rows):
        y0 = row * step_y
        y1 = (row + 1) * step_y if row < rows - 1 else float(h)
        iy0, iy1 = int(round(y0)), int(round(y1))

        if iy1 <= iy0:
            continue

        for col in range(cols):
            x0 = col * step_x
            x1 = (col + 1) * step_x if col < cols - 1 else float(w)
            ix0, ix1 = int(round(x0)), int(round(x1))

            if ix1 <= ix0:
                continue

            ul = sample_point(x0, y0)
            ll = sample_point(x0, y1)
            lr = sample_point(x1, y1)
            ur = sample_point(x1, y0)

            quad = (ul[0], ul[1], ll[0], ll[1], lr[0], lr[1], ur[0], ur[1])
            mesh.append(((ix0, iy0, ix1, iy1), quad))

    return roi.transform(
        (w, h),
        Image.Transform.MESH,
        mesh,
        resample=Image.Resampling.BICUBIC,
    )


def apply_chromatic_aberration(
    img: Image.Image,
    shift: float,
    mix: float = 0.58,
) -> Image.Image:
    """Shift red and blue channels slightly to emulate subtle lens dispersion."""
    if shift <= 0.1:
        return img

    r, g, b, a = img.split()
    px = max(1, int(round(shift)))

    r_shifted = ImageChops.offset(r, -px, -px)
    b_shifted = ImageChops.offset(b, px, px)
    dispersed = Image.merge("RGBA", (r_shifted, g, b_shifted, a))

    return Image.blend(img, dispersed, alpha=mix)


def build_rim_blend_mask(w: int, h: int, radius: int, rim_width: int) -> Image.Image:
    """Mask that is 255 inside the frosted core and 0 along the crisp outer bevel."""
    inset = max(1, min(rim_width, w // 4, h // 4))
    inner_r = max(2, radius - inset)

    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle(
        (inset, inset, w - 1 - inset, h - 1 - inset),
        radius=inner_r,
        fill=255,
    )

    return mask.filter(ImageFilter.GaussianBlur(radius=max(3, rim_width // 2)))


def build_vertical_sheen(
    w: int,
    h: int,
    top_alpha: int,
    bottom_alpha: int,
    tint_rgb: tuple[int, int, int] = (238, 235, 255),
) -> Image.Image:
    """Create a subtle vertical translucent glass tint gradient."""
    col = Image.new("RGBA", (1, h))
    pixels = []

    for y in range(h):
        t = y / max(1, h - 1)
        alpha = int(round(top_alpha * ((1.0 - t) ** 1.35) + bottom_alpha * t))
        pixels.append((*tint_rgb, max(0, min(255, alpha))))

    col.putdata(pixels)

    return col.resize((w, h), Image.Resampling.BILINEAR)


def build_fresnel_rim_image(
    w: int,
    h: int,
    radius: int,
    stroke_width: float = 1.8,
    inset: float = 0.0,
    peak_alpha: int = 215,
    min_alpha: int = 48,
) -> Image.Image:
    """Create a directional Fresnel specular rim brighter on top-left and bottom-right."""
    stroke_mask = rounded_rect_border_mask(w, h, radius, stroke_width, inset=inset)

    gw, gh = 64, 48
    grid = Image.new("L", (gw, gh))
    vals = []

    for gy in range(gh):
        ny = gy / max(1, gh - 1)

        for gx in range(gw):
            nx = gx / max(1, gw - 1)

            tl = math.exp(-(((nx * 0.92 + ny * 1.15) / 0.62) ** 2))
            br = math.exp(-((((1.0 - nx) * 0.95 + (1.0 - ny) * 1.15) / 0.56) ** 2)) * 0.80
            top_edge = math.exp(-((ny / 0.16) ** 2)) * 0.45

            intensity = min(1.0, tl + br + top_edge)
            vals.append(int(round(min_alpha + (peak_alpha - min_alpha) * intensity)))

    grid.putdata(vals)
    light_map = grid.resize((w, h), Image.Resampling.BICUBIC)

    combined_alpha = ImageChops.multiply(stroke_mask, light_map)

    rim = Image.new("RGBA", (w, h), (246, 244, 255, 0))
    rim.putalpha(combined_alpha)

    return rim


def render_liquid_glass_panel(
    base_img: Image.Image,
    box: tuple[int, int, int, int],
    radius: int,
    blur_radius: float = 22.0,
    edge_width: float = 32.0,
    refract_strength: float = 17.0,
    chromatic_shift: float = 2.0,
    tint_top: int = 36,
    tint_bottom: int = 14,
    shadow_alpha: int = 155,
    shadow_dy: int = 16,
    shadow_blur: int = 30,
    stroke_width: float = 1.8,
    rim_peak: int = 218,
    rim_min: int = 48,
    cols: int = 56,
    rows: int = 36,
    mode: str = "dark",
) -> Image.Image:
    """Composite a pre-baked Liquid Glass panel with shadow, refraction, and specular rim."""
    x, y, w, h = box
    result = base_img.copy()
    is_light = mode == "light"

    if is_light:
        shadow_alpha = min(shadow_alpha, 82)
        tint_top = max(tint_top, 96)
        tint_bottom = max(tint_bottom, 54)
        rim_peak = max(rim_peak, 245)
        rim_min = max(rim_min, 95)

    # 1. Soft ambient drop shadow
    if shadow_alpha > 0 and shadow_blur > 0:
        shadow_pad = shadow_blur * 2 + abs(shadow_dy) + 10
        shadow_layer = Image.new(
            "RGBA",
            (w + shadow_pad * 2, h + shadow_pad * 2),
            (0, 0, 0, 0),
        )
        s_mask = rounded_rect_mask(w, h, radius)
        shadow_color = (24, 28, 48, shadow_alpha) if is_light else (6, 5, 18, shadow_alpha)
        shadow_fill = Image.new("RGBA", (w, h), shadow_color)
        shadow_layer.paste(shadow_fill, (shadow_pad, shadow_pad + shadow_dy), s_mask)
        shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=shadow_blur))

        result.alpha_composite(shadow_layer, (x - shadow_pad, y - shadow_pad))

    # 2. Padded wallpaper ROI
    pad = int(math.ceil(refract_strength + chromatic_shift + blur_radius + 16))
    roi_left = x - pad
    roi_top = y - pad
    roi_right = x + w + pad
    roi_bottom = y + h + pad

    bg_fill = (232, 236, 244, 255) if is_light else (14, 14, 28, 255)
    roi = Image.new("RGBA", (roi_right - roi_left, roi_bottom - roi_top), bg_fill)
    src_l = max(0, roi_left)
    src_t = max(0, roi_top)
    src_r = min(base_img.width, roi_right)
    src_b = min(base_img.height, roi_bottom)

    crop = base_img.crop((src_l, src_t, src_r, src_b))
    roi.paste(crop, (src_l - roi_left, src_t - roi_top))

    # 3. Optical lens refraction
    refracted = refract_roi(
        roi=roi,
        pad=pad,
        w=w,
        h=h,
        radius=radius,
        edge_width=edge_width,
        strength=refract_strength,
        cols=cols,
        rows=rows,
    )

    # 4. Crisp refracted bevel + frosted blurred core
    bevel = refracted.filter(ImageFilter.GaussianBlur(radius=max(1.2, blur_radius * 0.12)))
    bevel_ca = apply_chromatic_aberration(bevel, shift=chromatic_shift)

    blurred_roi = roi.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    frosted_core = blurred_roi.crop((pad, pad, pad + w, pad + h))

    core_mask = build_rim_blend_mask(w, h, radius, rim_width=int(round(edge_width * 0.62)))
    glass = Image.composite(frosted_core, bevel_ca, core_mask)

    # 5. Vibrant glass tint amplification
    glass_rgb = glass.convert("RGB")
    glass_rgb = ImageEnhance.Color(glass_rgb).enhance(1.16 if is_light else 1.24)
    glass_rgb = ImageEnhance.Brightness(glass_rgb).enhance(1.10)
    glass_rgb = ImageEnhance.Contrast(glass_rgb).enhance(1.02 if is_light else 1.04)
    glass = glass_rgb.convert("RGBA")

    # 6. Translucent sheen gradient & top highlight wash
    sheen_tint = (255, 255, 255) if is_light else (238, 235, 255)
    sheen = build_vertical_sheen(w, h, top_alpha=tint_top, bottom_alpha=tint_bottom, tint_rgb=sheen_tint)
    glass.alpha_composite(sheen)

    top_glow_h = max(8, h // 4)
    top_glow = build_vertical_sheen(
        w,
        top_glow_h,
        top_alpha=46 if is_light else 34,
        bottom_alpha=0,
        tint_rgb=(255, 255, 255),
    )
    glass.alpha_composite(top_glow, (0, 0))

    inner_border_mask = rounded_rect_border_mask(
        w,
        h,
        radius,
        stroke_width=max(2.0, stroke_width * 3.0),
        inset=1.0,
    )
    inner_border_mask = inner_border_mask.filter(ImageFilter.GaussianBlur(radius=max(1.5, stroke_width * 1.8)))
    inner_glow = Image.new("RGBA", (w, h), (225, 222, 255, 0))
    inner_glow.putalpha(inner_border_mask.point(lambda p: int(p * 0.20)))
    glass.alpha_composite(inner_glow)

    # 7. Directional Fresnel specular rims
    rim_outer = build_fresnel_rim_image(
        w,
        h,
        radius,
        stroke_width=stroke_width,
        inset=0.0,
        peak_alpha=rim_peak,
        min_alpha=rim_min,
    )
    rim_inner = build_fresnel_rim_image(
        w,
        h,
        radius,
        stroke_width=max(0.8, stroke_width * 0.55),
        inset=max(1.2, stroke_width * 1.05),
        peak_alpha=int(rim_peak * 0.40),
        min_alpha=max(8, int(rim_min * 0.25)),
    )
    glass.alpha_composite(rim_inner)
    glass.alpha_composite(rim_outer)

    # Subtle dark hairline around light glass keeps edge crisp against white/bright walls
    if is_light:
        edge_mask = rounded_rect_border_mask(w, h, radius, stroke_width=1.0, inset=0.0)
        edge_line = Image.new("RGBA", (w, h), (18, 20, 34, 0))
        edge_line.putalpha(edge_mask.point(lambda p: int(p * 0.16)))
        glass.alpha_composite(edge_line)

    panel_mask = rounded_rect_mask(w, h, radius)
    glass.putalpha(panel_mask)

    result.alpha_composite(glass, (x, y))

    return result


def render_keycap_pill(
    base_img: Image.Image,
    box: tuple[int, int, int, int],
    radius: int,
    scale: float = 1.0,
    mode: str = "dark",
) -> Image.Image:
    """Render a mini Liquid Glass keycap pill directly onto the background."""
    is_light = mode == "light"

    return render_liquid_glass_panel(
        base_img=base_img,
        box=box,
        radius=radius,
        blur_radius=max(5.0, 9.0 * scale),
        edge_width=max(5.0, 9.0 * scale),
        refract_strength=max(3.0, 5.5 * scale),
        chromatic_shift=max(0.8, 1.0 * scale),
        tint_top=110 if is_light else 52,
        tint_bottom=64 if is_light else 20,
        shadow_alpha=68 if is_light else 125,
        shadow_dy=max(2, int(round(4 * scale))),
        shadow_blur=max(5, int(round(8 * scale))),
        stroke_width=max(1.0, 1.25 * scale),
        rim_peak=245 if is_light else 225,
        rim_min=95 if is_light else 68,
        cols=16,
        rows=12,
        mode=mode,
    )


def render_selection_pill(
    w: int,
    h: int,
    radius: int,
    scale: float = 1.0,
    mode: str = "dark",
) -> Image.Image:
    """Render a luminous translucent Liquid Glass pill for the selected boot item."""
    pill = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pill_mask = rounded_rect_mask(w, h, radius)
    is_light = mode == "light"

    if is_light:
        fill = build_vertical_sheen(
            w,
            h,
            top_alpha=34,
            bottom_alpha=18,
            tint_rgb=(18, 20, 36),
        )
        fill.putalpha(ImageChops.multiply(fill.getchannel("A"), pill_mask))
        pill.alpha_composite(fill)

        top_band = build_vertical_sheen(
            w,
            max(6, h // 2),
            top_alpha=24,
            bottom_alpha=0,
            tint_rgb=(255, 255, 255),
        )
        band_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        band_layer.alpha_composite(top_band, (0, 0))
        band_layer.putalpha(ImageChops.multiply(band_layer.getchannel("A"), pill_mask))
        pill.alpha_composite(band_layer)

        border_mask = rounded_rect_border_mask(
            w,
            h,
            radius,
            stroke_width=max(1.1, 1.4 * scale),
            inset=0.0,
        )
        dark_rim = Image.new("RGBA", (w, h), (18, 20, 36, 0))
        dark_rim.putalpha(border_mask.point(lambda p: int(p * 0.20)))
        pill.alpha_composite(dark_rim)

        return pill

    fill = build_vertical_sheen(
        w,
        h,
        top_alpha=54,
        bottom_alpha=24,
        tint_rgb=(245, 242, 255),
    )
    fill.putalpha(ImageChops.multiply(fill.getchannel("A"), pill_mask))
    pill.alpha_composite(fill)

    top_band = build_vertical_sheen(
        w,
        max(6, h // 2),
        top_alpha=38,
        bottom_alpha=0,
        tint_rgb=(255, 255, 255),
    )
    band_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    band_layer.alpha_composite(top_band, (0, 0))
    band_layer.putalpha(ImageChops.multiply(band_layer.getchannel("A"), pill_mask))
    pill.alpha_composite(band_layer)

    # Crisp glass rim with subtle continuous specular border for 3-slice tiling
    border_mask = rounded_rect_border_mask(
        w,
        h,
        radius,
        stroke_width=max(1.2, 1.6 * scale),
        inset=0.0,
    )
    rim_layer = Image.new("RGBA", (w, h), (248, 246, 255, 0))

    # Bright top edge fading gently toward bottom so horizontal center tiles seamlessly
    grad = Image.new("L", (1, h))
    g_vals = []

    for y in range(h):
        t = y / max(1, h - 1)
        alpha = int(round(196 * ((1.0 - t) ** 1.1) + 78 * t))
        g_vals.append(max(0, min(255, alpha)))

    grad.putdata(g_vals)
    v_map = grad.resize((w, h), Image.Resampling.BILINEAR)
    rim_layer.putalpha(ImageChops.multiply(border_mask, v_map))
    pill.alpha_composite(rim_layer)

    return pill


def render_selection_slices(
    w: int,
    h: int,
    radius: int,
    scale: float = 1.0,
    mode: str = "dark",
) -> tuple[Image.Image, Image.Image, Image.Image]:
    """Generate 3-slice horizontal pixmaps (w, c, e) at exact item_height."""
    slice_w = max(radius + 6, int(round(26 * scale)))
    full_w = max(w, slice_w * 2 + 16)
    pill = render_selection_pill(full_w, h, radius, scale=scale, mode=mode)

    west = pill.crop((0, 0, slice_w, h))
    mid_x = full_w // 2
    center = pill.crop((mid_x - 2, 0, mid_x + 2, h))
    east = pill.crop((full_w - slice_w, 0, full_w, h))

    return west, center, east


def render_top_progress_slices(
    box_h: int = 24,
    line_h: int = 3,
    mode: str = "dark",
) -> tuple[Image.Image, Image.Image]:
    """Generate top-aligned hairline slices inside a 24px-tall GRUB 2 progress_bar box.

    Matches Zorin's proven technique: GRUB 2 enforces a minimum height on progress_bar,
    so padding the lower rows with transparency keeps the visible bar razor-thin at y=0.
    """
    box_w = 4
    visible_h = max(1, min(line_h, box_h))
    is_light = mode == "light"

    track_color = (18, 20, 36, 42) if is_light else (255, 255, 255, 36)
    hl_color = (18, 20, 36, 215) if is_light else (240, 238, 255, 245)
    glow_color = (18, 20, 36, 68) if is_light else (210, 204, 255, 90)

    track = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    track.paste(Image.new("RGBA", (box_w, visible_h), track_color), (0, 0))

    highlight = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    highlight.paste(Image.new("RGBA", (box_w, visible_h), hl_color), (0, 0))

    if visible_h < box_h:
        highlight.paste(Image.new("RGBA", (box_w, 1), glow_color), (0, visible_h))

    return track, highlight
