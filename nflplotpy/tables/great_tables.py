"""Great Tables integration for nflplotpy.

Provides ``nflplotR``-style helpers (``fmt_nfl_logo``, ``fmt_nfl_wordmark``,
``fmt_nfl_headshot``, ``cols_label_nfl``, ``fmt_pct_bar``, ``style_nfl_table``,
and ``save_nfl_table``) for Posit's ``great-tables`` library.

``great-tables`` is an optional dependency (``pip install nflplotpy[tables]``).
The lower-level ``render_*_html`` helpers work without ``great-tables``.
"""

from __future__ import annotations

import base64
import html
import math
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING, Any

from nflplotpy.core.logos import get_asset_manager
from nflplotpy.core.registry import get_player_resolver, get_team_registry
from nflplotpy.core.transforms import (
    ImageTransform,
    apply_transform,
    contrast_text_color,
)

if TYPE_CHECKING:
    from PIL import Image


def _require_great_tables() -> Any:
    try:
        import great_tables
    except ImportError as exc:
        msg = (
            "great-tables is required for this function. "
            "Install it with: pip install nflplotpy[tables]"
        )
        raise ImportError(msg) from exc
    return great_tables


def _image_to_data_uri(image: Image.Image) -> str:
    buf = BytesIO()
    image.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _resolve_logo_src(
    team: str,
    *,
    source: str = "url",
    transform: ImageTransform | None = None,
) -> str:
    if source == "base64" or (transform is not None and not transform.is_identity()):
        img = get_asset_manager().get_logo(team)
        img = apply_transform(img, transform)
        return _image_to_data_uri(img)
    return get_team_registry().logo_url(team)


def _resolve_wordmark_src(
    team: str,
    *,
    source: str = "url",
    transform: ImageTransform | None = None,
) -> str:
    if source == "base64" or (transform is not None and not transform.is_identity()):
        img = get_asset_manager().get_wordmark(team)
        img = apply_transform(img, transform)
        return _image_to_data_uri(img)
    return get_team_registry().wordmark_url(team)


def _resolve_headshot_src(
    player_id: str,
    *,
    source: str = "url",
    transform: ImageTransform | None = None,
) -> str | None:
    if source == "base64" or (transform is not None and not transform.is_identity()):
        img = get_asset_manager().get_headshot(player_id)
        img = apply_transform(img, transform)
        return _image_to_data_uri(img)
    return get_player_resolver().headshot_url(player_id)


def render_logo_html(
    team: str,
    *,
    height: int = 28,
    show_text: bool = False,
    source: str = "url",
    transform: ImageTransform | None = None,
) -> str:
    """Render an inline HTML snippet for an NFL team logo."""
    if team is None or not str(team).strip():
        return ""
    label = str(team).strip()
    try:
        src = _resolve_logo_src(label, source=source, transform=transform)
    except Exception:
        return html.escape(label)

    escaped_alt = html.escape(label)
    img_tag = (
        f'<img src="{html.escape(src, quote=True)}" alt="{escaped_alt}" '
        f'style="height:{int(height)}px;width:auto;vertical-align:middle;object-fit:contain;" />'
    )
    if show_text:
        return (
            '<span style="display:inline-flex;align-items:center;gap:6px;">'
            f"{img_tag}<span>{escaped_alt}</span></span>"
        )
    return img_tag


def render_wordmark_html(
    team: str,
    *,
    height: int = 22,
    show_text: bool = False,
    source: str = "url",
    transform: ImageTransform | None = None,
) -> str:
    """Render an inline HTML snippet for an NFL team wordmark."""
    if team is None or not str(team).strip():
        return ""
    label = str(team).strip()
    try:
        src = _resolve_wordmark_src(label, source=source, transform=transform)
    except Exception:
        return html.escape(label)

    if not src:
        return html.escape(label)
    escaped_alt = html.escape(label)
    img_tag = (
        f'<img src="{html.escape(src, quote=True)}" alt="{escaped_alt}" '
        f'style="height:{int(height)}px;width:auto;vertical-align:middle;object-fit:contain;" />'
    )
    if show_text:
        return (
            '<span style="display:inline-flex;align-items:center;gap:6px;">'
            f"{img_tag}<span>{escaped_alt}</span></span>"
        )
    return img_tag


def render_headshot_html(
    player_id: str,
    *,
    height: int = 36,
    circle_crop: bool = True,
    border_color: str | None = None,
    source: str = "url",
) -> str:
    """Render an inline HTML snippet for an NFL player headshot."""
    if player_id is None or not str(player_id).strip():
        return ""
    label = str(player_id).strip()
    try:
        src = _resolve_headshot_src(label, source=source)
    except Exception:
        src = None
    if not src:
        return html.escape(label)

    radius = "50%" if circle_crop else "4px"
    border_css = f"border:2px solid {border_color};" if border_color else ""
    return (
        f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(label)}" '
        f'style="height:{int(height)}px;width:{int(height)}px;border-radius:{radius};'
        f'object-fit:cover;object-position:top center;vertical-align:middle;{border_css}" />'
    )


def render_pct_bar_html(
    value: float | None,
    *,
    color: str = "#013369",
    background: str = "#e5e7eb",
    height: int = 16,
    width: int = 100,
    show_label: bool = True,
    label_format: str = "{:.1%}",
    domain: tuple[float, float] = (0.0, 1.0),
) -> str:
    """Render an inline HTML percentage bar (equivalent to ``nflplotR::gt_pct_bar``)."""
    if value is None:
        return ""
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return html.escape(str(value))
    if math.isnan(numeric):
        return ""

    lo, hi = domain
    span = hi - lo if hi != lo else 1.0
    pct = max(0.0, min(100.0, ((numeric - lo) / span) * 100.0))

    label_html = ""
    if show_label:
        text = html.escape(label_format.format(numeric))
        text_color = (
            contrast_text_color(color)
            if pct >= 45.0
            else contrast_text_color(background)
        )
        label_html = (
            f'<span style="position:absolute;inset:0;display:flex;align-items:center;'
            f"justify-content:center;font-size:11px;font-weight:600;color:{text_color};"
            f'line-height:1;pointer-events:none;">{text}</span>'
        )

    return (
        f'<div style="position:relative;display:inline-block;width:{int(width)}px;'
        f"height:{int(height)}px;background:{background};border-radius:4px;"
        f'overflow:hidden;vertical-align:middle;">'
        f'<div style="width:{pct:.1f}%;height:100%;background:{color};'
        f'transition:width 0.2s ease;"></div>'
        f"{label_html}</div>"
    )


def fmt_nfl_logo(
    gt: Any,
    columns: str | list[str],
    *,
    height: int = 28,
    show_text: bool = False,
    source: str = "url",
    transform: ImageTransform | None = None,
) -> Any:
    """Format team abbreviation column(s) in a ``GT`` table as NFL logos."""
    _require_great_tables()
    return gt.fmt(
        lambda val: render_logo_html(
            val, height=height, show_text=show_text, source=source, transform=transform
        ),
        columns=columns,
    )


def fmt_nfl_wordmark(
    gt: Any,
    columns: str | list[str],
    *,
    height: int = 22,
    show_text: bool = False,
    source: str = "url",
    transform: ImageTransform | None = None,
) -> Any:
    """Format team abbreviation column(s) in a ``GT`` table as NFL wordmarks."""
    _require_great_tables()
    return gt.fmt(
        lambda val: render_wordmark_html(
            val, height=height, show_text=show_text, source=source, transform=transform
        ),
        columns=columns,
    )


def fmt_nfl_headshot(
    gt: Any,
    columns: str | list[str],
    *,
    height: int = 36,
    circle_crop: bool = True,
    border_color: str | None = None,
    source: str = "url",
) -> Any:
    """Format player ID/name column(s) in a ``GT`` table as NFL headshots."""
    _require_great_tables()
    return gt.fmt(
        lambda val: render_headshot_html(
            val,
            height=height,
            circle_crop=circle_crop,
            border_color=border_color,
            source=source,
        ),
        columns=columns,
    )


def cols_label_nfl(
    gt: Any,
    mapping: dict[str, str],
    *,
    asset_type: str = "logo",
    height: int = 28,
    source: str = "url",
) -> Any:
    """Replace ``GT`` column labels with NFL logos, wordmarks, or headshots.

    Args:
        gt: A ``great_tables.GT`` instance.
        mapping: Dict mapping column name -> team abbreviation (or player ID).
        asset_type: ``"logo"``, ``"wordmark"``, or ``"headshot"``.
        height: Rendered image height in pixels.
        source: ``"url"`` or ``"base64"``.
    """
    gt_mod = _require_great_tables()
    labels: dict[str, Any] = {}
    for col, identifier in mapping.items():
        if asset_type == "logo":
            snippet = render_logo_html(identifier, height=height, source=source)
        elif asset_type == "wordmark":
            snippet = render_wordmark_html(identifier, height=height, source=source)
        elif asset_type == "headshot":
            snippet = render_headshot_html(identifier, height=height, source=source)
        else:
            msg = f"Unsupported asset_type '{asset_type}'."
            raise ValueError(msg)
        labels[col] = gt_mod.html(snippet)
    return gt.cols_label(**labels)


def fmt_pct_bar(
    gt: Any,
    columns: str | list[str],
    *,
    color: str = "#013369",
    background: str = "#e5e7eb",
    height: int = 16,
    width: int = 100,
    show_label: bool = True,
    label_format: str = "{:.1%}",
    domain: tuple[float, float] = (0.0, 1.0),
) -> Any:
    """Format numeric column(s) in a ``GT`` table as inline percentage bars."""
    _require_great_tables()
    return gt.fmt(
        lambda val: render_pct_bar_html(
            val,
            color=color,
            background=background,
            height=height,
            width=width,
            show_label=show_label,
            label_format=label_format,
            domain=domain,
        ),
        columns=columns,
    )


def style_nfl_table(
    gt: Any,
    *,
    title: str | None = None,
    subtitle: str | None = None,
    source_note: str | None = "Data: nflreadpy",
    dark_mode: bool = False,
) -> Any:
    """Apply clean publication styling, optional header/footer, and dark mode."""
    _require_great_tables()
    out = gt
    if title is not None:
        out = out.tab_header(title=title, subtitle=subtitle)
    if source_note:
        out = out.tab_source_note(source_note)

    if dark_mode:
        out = out.tab_options(
            table_background_color="#0f172a",
            table_font_color="#f1f5f9",
            heading_background_color="#0f172a",
            column_labels_background_color="#1e293b",
            table_body_hlines_color="#334155",
            table_border_top_color="#334155",
            table_border_bottom_color="#334155",
            source_notes_background_color="#0f172a",
            source_notes_font_size="11px",
        )
    else:
        out = out.tab_options(
            table_background_color="#ffffff",
            table_font_color="#0f172a",
            column_labels_background_color="#f8fafc",
            table_body_hlines_color="#e2e8f0",
            table_border_top_color="#cbd5e1",
            table_border_bottom_color="#cbd5e1",
            source_notes_font_size="11px",
        )
    return out


def save_nfl_table(
    gt: Any, path: str | Path, *, scale: float = 2.0, **kwargs: Any
) -> Path:
    """Save a ``GT`` table to ``.html`` or a raster/vector image (``.png``, ``.pdf``).

    For HTML files, writes ``gt.as_raw_html(make_page=True)`` directly.
    For PNG/PDF/WebP, delegates to ``gt.save(str(path), scale=scale, **kwargs)``.
    """
    _require_great_tables()
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.suffix.lower() in {".html", ".htm"}:
        output.write_text(gt.as_raw_html(make_page=True), encoding="utf-8")
        return output

    try:
        gt.save(str(output), scale=scale, **kwargs)
    except Exception as exc:
        msg = (
            f"Failed to export table to {output}: {exc}. "
            "PNG export in great-tables requires selenium + a headless browser "
            "(or install great-tables[extra])."
        )
        raise RuntimeError(msg) from exc
    return output
