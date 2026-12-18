"""Backend-agnostic image transforms, perceptual sizing, and color contrast helpers.

All Pillow transforms return new RGBA images and never mutate their inputs, so
cached images in :class:`~nflplotpy.core.assets.AssetStore` remain untouched.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from PIL import Image, ImageDraw, ImageOps

if TYPE_CHECKING:
    from collections.abc import Iterable


@dataclass(frozen=True)
class ImageTransform:
    """Declarative visual transform pipeline for logos, wordmarks, and headshots.

    Attributes:
        grayscale: Convert RGB channels to luminance while preserving alpha.
        tint: Optional hex color (e.g. ``"#013369"``) blended into RGB channels.
        tint_strength: Blend weight for *tint* in ``[0.0, 1.0]``.
        alpha: Multiplicative opacity factor in ``[0.0, 1.0]``.
        circle_crop: Mask the image to an inscribed antialiased circle.
        border_color: Optional hex color for an outer border/ring.
        border_width: Border thickness in pixels (0 disables border).
        badge: Optional small PIL Image (e.g. team logo) overlaid in a corner.
        badge_scale: Badge width as a fraction of the base image width.
        badge_position: One of ``"bottom_right"``, ``"bottom_left"``,
            ``"top_right"``, ``"top_left"``.
        trim_transparent: Crop away fully transparent outer margins first.
    """

    grayscale: bool = False
    tint: str | None = None
    tint_strength: float = 0.0
    alpha: float = 1.0
    circle_crop: bool = False
    border_color: str | None = None
    border_width: int = 0
    badge: Image.Image | None = None
    badge_scale: float = 0.35
    badge_position: str = "bottom_right"
    trim_transparent: bool = False

    def is_identity(self) -> bool:
        """Return True when this transform makes no visual modifications."""
        return (
            not self.grayscale
            and not (self.tint and self.tint_strength > 0)
            and self.alpha >= 1.0
            and not self.circle_crop
            and not (self.border_color and self.border_width > 0)
            and self.badge is None
            and not self.trim_transparent
        )

    def _repr_html_(self) -> str:
        """Render active transform settings as compact HTML badges."""
        tags: list[str] = []
        if self.grayscale:
            tags.append("grayscale")
        if self.tint and self.tint_strength > 0:
            tags.append(f"tint={self.tint} ({self.tint_strength:.2f})")
        if self.alpha < 1.0:
            tags.append(f"alpha={self.alpha:.2f}")
        if self.circle_crop:
            tags.append("circle_crop")
        if self.border_color and self.border_width > 0:
            tags.append(f"border={self.border_color} {self.border_width}px")
        if self.badge is not None:
            tags.append(f"badge@{self.badge_position}")
        if self.trim_transparent:
            tags.append("trim")
        if not tags:
            tags.append("identity")
        pills = "".join(
            '<span style="display:inline-block;padding:2px 6px;margin:2px;'
            "border-radius:4px;background:#e2e8f0;color:#0f172a;font-size:11px;"
            f'font-family:monospace;">{t}</span>'
            for t in tags
        )
        return f"<div><b>ImageTransform</b> {pills}</div>"


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert ``#RGB`` or ``#RRGGBB`` hex color string to an ``(r, g, b)`` tuple."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(ch * 2 for ch in cleaned)
    if len(cleaned) != 6:
        msg = f"Invalid hex color: {hex_color!r}"
        raise ValueError(msg)
    return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def relative_luminance(hex_color: str) -> float:
    """Compute WCAG 2.1 relative luminance in ``[0.0, 1.0]``."""
    r, g, b = (c / 255.0 for c in hex_to_rgb(hex_color))

    def _linearize(channel: float) -> float:
        return (
            channel / 12.92
            if channel <= 0.03928
            else ((channel + 0.055) / 1.055) ** 2.4
        )

    return 0.2126 * _linearize(r) + 0.7152 * _linearize(g) + 0.0722 * _linearize(b)


def contrast_ratio(color_a: str, color_b: str) -> float:
    """Compute WCAG 2.1 contrast ratio between two hex colors (1.0 to 21.0)."""
    lum_a = relative_luminance(color_a)
    lum_b = relative_luminance(color_b)
    lighter, darker = max(lum_a, lum_b), min(lum_a, lum_b)
    return (lighter + 0.05) / (darker + 0.05)


def contrast_text_color(
    background: str, *, light: str = "#ffffff", dark: str = "#111827"
) -> str:
    """Pick *light* or *dark* text for the highest contrast on *background*."""
    if contrast_ratio(background, light) >= contrast_ratio(background, dark):
        return light
    return dark


def resolve_dark_mode_color(
    team: str,
    *,
    background: str = "#0f172a",
    min_contrast: float = 3.0,
) -> str:
    """Pick the first team color that meets *min_contrast* against *background*.

    Falls back to the highest-contrast color among the team's 4 colors, or
    ``"#e2e8f0"`` if none is sufficiently distinct.
    """
    from .registry import get_team_registry

    info = get_team_registry().get(team)
    candidates = [info.primary, info.secondary, info.tertiary, info.quaternary]
    best_color = candidates[0]
    best_ratio = -1.0
    for color in candidates:
        if not color or not color.startswith("#"):
            continue
        try:
            ratio = contrast_ratio(color, background)
        except ValueError:
            continue
        if ratio >= min_contrast:
            return color
        if ratio > best_ratio:
            best_ratio = ratio
            best_color = color
    return best_color if best_ratio >= 2.0 else "#e2e8f0"


def color_distance(color_a: str, color_b: str) -> float:
    """Compute perceptual RGB distance (redmean approximation, 0 to ~765)."""
    r1, g1, b1 = hex_to_rgb(color_a)
    r2, g2, b2 = hex_to_rgb(color_b)
    r_mean = (r1 + r2) * 0.5
    dr = r1 - r2
    dg = g1 - g2
    db = b1 - b2
    return math.sqrt(
        (2.0 + r_mean / 256.0) * dr * dr
        + 4.0 * dg * dg
        + (2.0 + (255.0 - r_mean) / 256.0) * db * db
    )


def resolve_matchup_colors(
    team_a: str,
    team_b: str,
    *,
    background: str = "#ffffff",
    min_distance: float = 160.0,
    min_contrast: float = 2.5,
) -> tuple[str, str]:
    """Choose a visually distinct, contrast-safe ``(color_a, color_b)`` pair.

    When two teams share a similar primary color (e.g. ``KC`` vs ``SF`` or
    ``BUF`` vs ``NE``), ``team_b`` is automatically shifted to its first
    secondary/tertiary/quaternary color that satisfies *min_distance* and
    *min_contrast* against *background*.
    """
    from .registry import get_team_registry

    registry = get_team_registry()
    info_a = registry.get(team_a)
    info_b = registry.get(team_b)

    color_a = resolve_dark_mode_color(
        info_a.abbr, background=background, min_contrast=min_contrast
    )

    candidates_b = [
        c
        for c in (info_b.primary, info_b.secondary, info_b.tertiary, info_b.quaternary)
        if c and c.startswith("#")
    ]

    best_b = info_b.secondary or "#64748b"
    best_score = -1.0
    for cand in candidates_b:
        try:
            dist = color_distance(color_a, cand)
            cont = contrast_ratio(cand, background)
        except ValueError:
            continue
        if dist >= min_distance and cont >= min_contrast:
            return (color_a, cand)
        # Prefer candidates with both strong separation and readable contrast
        score = dist + min(cont, 6.0) * 25.0
        if score > best_score:
            best_score = score
            best_b = cand

    return (color_a, best_b)


def compute_perceptual_size(
    width: int,
    height: int,
    target: float,
    mode: str = "equal_area",
) -> tuple[int, int]:
    """Compute target ``(width, height)`` in pixels using a perceptual sizing mode.

    Args:
        width: Original image width in pixels.
        height: Original image height in pixels.
        target: Target size in pixels.
        mode: One of ``"equal_area"`` (``sqrt(w*h) == target``), ``"width"``,
            ``"height"``, or ``"max_dim"``.
    """
    if width <= 0 or height <= 0:
        msg = f"Invalid image dimensions: {(width, height)}"
        raise ValueError(msg)
    if target <= 0:
        msg = f"target must be positive, got {target}"
        raise ValueError(msg)

    if mode == "equal_area":
        scale = target / math.sqrt(width * height)
    elif mode == "width":
        scale = target / width
    elif mode == "height":
        scale = target / height
    elif mode == "max_dim":
        scale = target / max(width, height)
    else:
        msg = (
            f"Unsupported size mode '{mode}'. "
            "Choose from 'equal_area', 'width', 'height', 'max_dim'."
        )
        raise ValueError(msg)

    return (max(1, round(width * scale)), max(1, round(height * scale)))


def compute_offset_zoom(
    image: Image.Image,
    fig_dpi: float,
    target_inches: float,
    mode: str = "equal_area",
) -> float:
    """Compute the ``matplotlib.offsetbox.OffsetImage`` zoom factor for a physical size.

    In matplotlib, ``OffsetImage`` maps 1 image pixel to 1/72 inch at ``zoom=1.0``
    regardless of figure DPI (when using the standard renderer transform). Using
    72 pt/in guarantees consistent physical dimensions across figure DPIs and
    across source PNGs with differing pixel resolutions.
    """
    _ = fig_dpi  # kept in signature for clarity and future renderer-aware scaling
    width, height = image.size
    target_points = target_inches * 72.0
    if width <= 0 or height <= 0:
        return 1.0
    if mode == "equal_area":
        return target_points / math.sqrt(width * height)
    if mode == "width":
        return target_points / width
    if mode == "height":
        return target_points / height
    if mode == "max_dim":
        return target_points / max(width, height)
    msg = (
        f"Unsupported size mode '{mode}'. "
        "Choose from 'equal_area', 'width', 'height', 'max_dim'."
    )
    raise ValueError(msg)


def _apply_circle_crop(
    image: Image.Image,
    border_color: str | None = None,
    border_width: int = 0,
) -> Image.Image:
    """Crop *image* to a centered, supersampled circle with an optional ring."""
    side = min(image.size)
    left = (image.width - side) // 2
    top = (image.height - side) // 2
    cropped = image.crop((left, top, left + side, top + side))

    supersample = 4
    mask = Image.new("L", (side * supersample, side * supersample), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, side * supersample - 1, side * supersample - 1), fill=255)
    mask = mask.resize((side, side), Image.Resampling.LANCZOS)

    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    out.paste(cropped, (0, 0), mask)

    if border_color and border_width > 0:
        bw = max(1, border_width)
        total = side + bw * 2
        ring_hi = Image.new(
            "RGBA", (total * supersample, total * supersample), (0, 0, 0, 0)
        )
        ring_draw = ImageDraw.Draw(ring_hi)
        r, g, b = hex_to_rgb(border_color)
        ring_draw.ellipse(
            (0, 0, total * supersample - 1, total * supersample - 1),
            outline=(r, g, b, 255),
            width=bw * supersample,
        )
        ring = ring_hi.resize((total, total), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (total, total), (0, 0, 0, 0))
        canvas.paste(out, (bw, bw), out)
        return Image.alpha_composite(canvas, ring)

    return out


def _apply_rect_border(
    image: Image.Image, border_color: str, border_width: int
) -> Image.Image:
    bw = max(1, border_width)
    r, g, b = hex_to_rgb(border_color)
    canvas = Image.new(
        "RGBA", (image.width + bw * 2, image.height + bw * 2), (r, g, b, 255)
    )
    canvas.paste(image, (bw, bw), image)
    return canvas


def _apply_badge(
    base: Image.Image,
    badge: Image.Image,
    scale: float,
    position: str,
) -> Image.Image:
    badge_rgba = badge.convert("RGBA")
    target_w = max(8, round(base.width * max(0.05, min(0.8, scale))))
    bw, bh = compute_perceptual_size(
        badge_rgba.width, badge_rgba.height, target_w, mode="max_dim"
    )
    resized = badge_rgba.resize((bw, bh), Image.Resampling.LANCZOS)

    pad = max(2, round(base.width * 0.02))
    if position == "bottom_right":
        xy = (base.width - bw - pad, base.height - bh - pad)
    elif position == "bottom_left":
        xy = (pad, base.height - bh - pad)
    elif position == "top_right":
        xy = (base.width - bw - pad, pad)
    elif position == "top_left":
        xy = (pad, pad)
    else:
        msg = f"Invalid badge_position: {position!r}"
        raise ValueError(msg)

    canvas = base.copy()
    canvas.paste(resized, xy, resized)
    return canvas


def apply_transform(
    image: Image.Image, transform: ImageTransform | None
) -> Image.Image:
    """Apply an :class:`ImageTransform` to *image*, returning a new RGBA image."""
    rgba = image.convert("RGBA")
    if transform is None or transform.is_identity():
        return rgba

    if transform.trim_transparent:
        bbox = rgba.getbbox()
        if bbox is not None:
            rgba = rgba.crop(bbox)

    if transform.grayscale:
        alpha_band = rgba.getchannel("A")
        gray = ImageOps.grayscale(rgba)
        rgba = Image.merge("RGBA", (gray, gray, gray, alpha_band))

    if transform.tint and transform.tint_strength > 0:
        strength = max(0.0, min(1.0, transform.tint_strength))
        tr, tg, tb = hex_to_rgb(transform.tint)
        alpha_band = rgba.getchannel("A")
        solid = Image.new("RGB", rgba.size, (tr, tg, tb))
        blended = Image.blend(rgba.convert("RGB"), solid, strength)
        rgba = blended.convert("RGBA")
        rgba.putalpha(alpha_band)

    if transform.circle_crop:
        rgba = _apply_circle_crop(
            rgba,
            border_color=transform.border_color,
            border_width=transform.border_width,
        )
    elif transform.border_color and transform.border_width > 0:
        rgba = _apply_rect_border(rgba, transform.border_color, transform.border_width)

    if transform.badge is not None:
        rgba = _apply_badge(
            rgba, transform.badge, transform.badge_scale, transform.badge_position
        )

    if transform.alpha < 1.0:
        factor = max(0.0, min(1.0, transform.alpha))
        alpha_band = rgba.getchannel("A").point(lambda v: round(v * factor))
        rgba.putalpha(alpha_band)

    return rgba


def create_headshot_silhouette(
    size: int = 200,
    *,
    bg_color: str = "#e2e8f0",
    fg_color: str = "#94a3b8",
) -> Image.Image:
    """Create a clean, neutral silhouette placeholder for missing headshots."""
    img = Image.new("RGBA", (size, size), (*hex_to_rgb(bg_color), 255))
    draw = ImageDraw.Draw(img)
    fg = (*hex_to_rgb(fg_color), 255)

    # Head circle
    head_r = int(size * 0.20)
    cx = size // 2
    cy = int(size * 0.36)
    draw.ellipse((cx - head_r, cy - head_r, cx + head_r, cy + head_r), fill=fg)

    # Shoulders ellipse
    sh_rx = int(size * 0.36)
    sh_ry = int(size * 0.28)
    sh_cy = int(size * 0.90)
    draw.ellipse((cx - sh_rx, sh_cy - sh_ry, cx + sh_rx, sh_cy + sh_ry), fill=fg)

    return img


def create_spotlight_transforms(
    teams: Iterable[str],
    highlight: Iterable[str],
    *,
    dim_alpha: float = 0.25,
    dim_grayscale: bool = True,
    base_zorder: int = 10,
    highlight_zorder: int = 20,
    base_transform: ImageTransform | None = None,
) -> dict[str, tuple[ImageTransform, int]]:
    """Build per-team ``(ImageTransform, zorder)`` pairs for spotlight emphasis.

    Highlighted teams keep full color and receive *highlight_zorder*; all other
    teams are dimmed using *dim_alpha* and *dim_grayscale*.
    """
    from .registry import get_team_registry

    registry = get_team_registry()
    highlighted_set: set[str] = set()
    for item in highlight:
        try:
            highlighted_set.add(registry.normalize(item))
        except ValueError:
            highlighted_set.add(item.strip().upper())

    base = base_transform or ImageTransform()
    result: dict[str, tuple[ImageTransform, int]] = {}
    for team in teams:
        try:
            norm = registry.normalize(team)
        except ValueError:
            norm = team.strip().upper()
        if norm in highlighted_set:
            result[team] = (base, highlight_zorder)
        else:
            dimmed = ImageTransform(
                grayscale=dim_grayscale or base.grayscale,
                tint=base.tint,
                tint_strength=base.tint_strength,
                alpha=base.alpha * dim_alpha,
                circle_crop=base.circle_crop,
                border_color=base.border_color,
                border_width=base.border_width,
                badge=base.badge,
                badge_scale=base.badge_scale,
                badge_position=base.badge_position,
                trim_transparent=base.trim_transparent,
            )
            result[team] = (dimmed, base_zorder)
    return result
