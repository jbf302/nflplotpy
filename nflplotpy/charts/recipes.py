"""Flagship NFL visualization recipes built on nflplotpy primitives.

All recipes accept any narwhals-compatible DataFrame (Polars, pandas, PyArrow,
DuckDB) and support perceptual logo sizing, spotlight highlighting, light/dark
publication themes, and consistent attribution headers/footers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

from nflplotpy.core.dataframes import (
    is_dataframe_like,
    to_pandas,
    validate_required_columns,
)
from nflplotpy.core.registry import get_team_registry
from nflplotpy.core.transforms import (
    contrast_text_color,
    resolve_dark_mode_color,
)
from nflplotpy.matplotlib.artists import (
    add_mean_lines,
    add_median_lines,
    add_nfl_logos,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

_LIGHT_PALETTE = {
    "fig_bg": "#ffffff",
    "ax_bg": "#ffffff",
    "text": "#0f172a",
    "muted": "#475569",
    "grid": "#e2e8f0",
    "spine": "#cbd5e1",
    "iso": "#94a3b8",
    "ref": "#64748b",
}

_DARK_PALETTE = {
    "fig_bg": "#0f172a",
    "ax_bg": "#0f172a",
    "text": "#f8fafc",
    "muted": "#94a3b8",
    "grid": "#1e293b",
    "spine": "#334155",
    "iso": "#475569",
    "ref": "#94a3b8",
}

_DEFAULT_TIER_COLORS_LIGHT = [
    "#dcfce7",  # Tier 1 - green tint
    "#dbeafe",  # Tier 2 - blue tint
    "#fef9c3",  # Tier 3 - amber tint
    "#ffedd5",  # Tier 4 - orange tint
    "#fee2e2",  # Tier 5 - red tint
    "#f1f5f9",  # Tier 6+ - slate tint
]

_DEFAULT_TIER_COLORS_DARK = [
    "#14532d",
    "#1e3a5f",
    "#422006",
    "#431407",
    "#450a0a",
    "#1e293b",
]


def _get_palette(dark_mode: bool) -> dict[str, str]:
    return _DARK_PALETTE if dark_mode else _LIGHT_PALETTE


def apply_publication_theme(
    fig: Figure,
    ax: Axes,
    *,
    dark_mode: bool = False,
    grid_axis: Literal["both", "x", "y", "none"] = "both",
) -> None:
    """Apply a clean, minimal light or dark publication theme to *fig* and *ax*."""
    pal = _get_palette(dark_mode)
    fig.patch.set_facecolor(pal["fig_bg"])
    ax.set_facecolor(pal["ax_bg"])

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(pal["spine"])
    ax.spines["bottom"].set_color(pal["spine"])

    ax.tick_params(colors=pal["muted"], labelsize=10)
    ax.xaxis.label.set_color(pal["text"])
    ax.yaxis.label.set_color(pal["text"])
    ax.title.set_color(pal["text"])

    if grid_axis in {"both", "x", "y"}:
        ax.grid(True, axis=grid_axis, color=pal["grid"], linewidth=0.8, alpha=0.9)
        ax.set_axisbelow(True)
    else:
        ax.grid(False)


def add_attribution_footer(
    fig: Figure,
    *,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = "Data: nflreadpy",
    author: str | None = None,
    dark_mode: bool = False,
    left: float = 0.06,
    right: float = 0.96,
) -> None:
    """Add a cohesive title/subtitle header and attribution footer to *fig*."""
    pal = _get_palette(dark_mode)

    if title:
        fig.text(
            left,
            0.955,
            title,
            fontsize=17,
            fontweight="bold",
            color=pal["text"],
            ha="left",
            va="top",
        )
    if subtitle:
        fig.text(
            left,
            0.915 if title else 0.955,
            subtitle,
            fontsize=11,
            color=pal["muted"],
            ha="left",
            va="top",
        )

    parts = [p for p in (source, f"Chart: {author}" if author else None) if p]
    if parts:
        fig.text(
            right,
            0.015,
            "  |  ".join(parts),
            fontsize=9,
            color=pal["muted"],
            ha="right",
            va="bottom",
            style="italic",
        )


def plot_team_tiers(
    tiers_or_df: Mapping[Any, Iterable[str]] | Any,
    *,
    team_column: str = "team",
    tier_column: str = "tier",
    value_column: str | None = None,
    ascending: bool = False,
    tier_labels: Mapping[Any, str] | None = None,
    tier_colors: list[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = "Data: nflreadpy",
    author: str | None = None,
    dark_mode: bool = False,
    highlight: Iterable[str] | None = None,
    figsize: tuple[float, float] | None = None,
    logo_size_inches: float = 0.55,
) -> tuple[Figure, Axes]:
    """Render a visual horizontal NFL team-tier chart with shaded bands.

    Args:
        tiers_or_df: Either a mapping ``{tier_label: [team, ...]}`` or a
            narwhals-compatible DataFrame (Polars/pandas) with *team_column* and
            *tier_column*.
        team_column: Column name for team abbreviations (when DataFrame).
        tier_column: Column name for tier keys (when DataFrame).
        value_column: Optional numeric column to order teams within each tier.
        ascending: Sort direction for *value_column* (default False = highest first).
        tier_labels: Optional mapping from tier key to display label.
        tier_colors: Optional list of hex row-background colors.
        title: Figure title.
        subtitle: Figure subtitle.
        source: Footer data source caption.
        author: Optional author/handle caption.
        dark_mode: Use dark publication palette.
        highlight: Optional team abbreviations to spotlight.
        figsize: Optional ``(width, height)`` in inches.
        logo_size_inches: Perceptual equal-area logo size in inches.
    """
    ordered_tiers: list[tuple[str, list[str]]] = []
    if is_dataframe_like(tiers_or_df):
        validate_required_columns(tiers_or_df, [team_column, tier_column])
        df = to_pandas(tiers_or_df)
        if value_column is not None:
            validate_required_columns(df, [value_column])
        for tier_key, group in df.groupby(tier_column, sort=True):
            sub = (
                group.sort_values(value_column, ascending=ascending)
                if value_column is not None
                else group
            )
            label = (
                tier_labels[tier_key]
                if tier_labels and tier_key in tier_labels
                else str(tier_key)
            )
            ordered_tiers.append((label, sub[team_column].astype(str).tolist()))
    elif isinstance(tiers_or_df, dict) or hasattr(tiers_or_df, "items"):
        for tier_key, teams in tiers_or_df.items():
            label = (
                tier_labels[tier_key]
                if tier_labels and tier_key in tier_labels
                else str(tier_key)
            )
            ordered_tiers.append((label, list(teams)))
    else:
        msg = "tiers_or_df must be a mapping or a DataFrame."
        raise TypeError(msg)

    if not ordered_tiers:
        msg = "Cannot plot empty tiers."
        raise ValueError(msg)

    n_tiers = len(ordered_tiers)
    max_cols = max((len(teams) for _, teams in ordered_tiers), default=1)
    max_cols = max(max_cols, 1)

    if figsize is None:
        width = max(8.5, 2.2 + max_cols * max(0.85, logo_size_inches * 1.45))
        height = max(4.0, 1.8 + n_tiers * 1.15)
        figsize = (min(width, 16.0), min(height, 14.0))

    fig, ax = plt.subplots(figsize=figsize)
    pal = _get_palette(dark_mode)
    apply_publication_theme(fig, ax, dark_mode=dark_mode, grid_axis="none")
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    band_colors = tier_colors or (
        _DEFAULT_TIER_COLORS_DARK if dark_mode else _DEFAULT_TIER_COLORS_LIGHT
    )

    label_col_width = 1.6
    all_teams: list[str] = []
    all_x: list[float] = []
    all_y: list[float] = []

    for idx, (label, teams) in enumerate(ordered_tiers):
        y_center = n_tiers - 1 - idx
        bg = band_colors[idx % len(band_colors)]
        txt_color = contrast_text_color(bg)

        # Tier row background
        row_rect = mpatches.FancyBboxPatch(
            (0.0, y_center - 0.42),
            label_col_width + max_cols,
            0.84,
            boxstyle="round,pad=0.02,rounding_size=0.12",
            facecolor=bg,
            edgecolor=pal["spine"],
            linewidth=0.8,
            alpha=0.85 if dark_mode else 0.75,
            zorder=1,
        )
        ax.add_patch(row_rect)

        # Tier label badge
        ax.text(
            label_col_width * 0.5,
            y_center,
            label,
            fontsize=11,
            fontweight="bold",
            color=txt_color,
            ha="center",
            va="center",
            zorder=3,
        )

        # Divider between label and logos
        ax.plot(
            [label_col_width, label_col_width],
            [y_center - 0.34, y_center + 0.34],
            color=pal["spine"],
            linewidth=1.0,
            alpha=0.7,
            zorder=2,
        )

        for col_idx, team in enumerate(teams):
            all_teams.append(team)
            all_x.append(label_col_width + 0.5 + col_idx)
            all_y.append(float(y_center))

    ax.set_xlim(-0.15, label_col_width + max_cols + 0.15)
    ax.set_ylim(-0.6, n_tiers - 0.4)

    if all_teams:
        add_nfl_logos(
            ax,
            all_teams,
            all_x,
            all_y,
            size_inches=logo_size_inches,
            highlight=highlight,
        )

    top_margin = 0.84 if (title and subtitle) else (0.90 if title else 0.96)
    fig.subplots_adjust(left=0.03, right=0.97, top=top_margin, bottom=0.06)
    add_attribution_footer(
        fig,
        title=title,
        subtitle=subtitle,
        source=source,
        author=author,
        dark_mode=dark_mode,
        left=0.03,
        right=0.97,
    )
    return fig, ax


def plot_epa_scatter(
    data: Any,
    *,
    x: str = "off_epa",
    y: str = "def_epa",
    team_column: str = "team",
    xlabel: str | None = None,
    ylabel: str | None = None,
    invert_y: bool = True,
    add_iso_lines: bool = True,
    iso_step: float = 0.05,
    iso_slope: float = 1.0,
    add_reference_lines: bool = True,
    reference_type: str = "mean",
    quadrant_labels: tuple[str, str, str, str] | None = None,
    highlight: Iterable[str] | None = None,
    repel: bool = False,
    repel_padding: float = 0.08,
    leader_lines: bool = True,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = "Data: nflreadpy",
    author: str | None = None,
    dark_mode: bool = False,
    figsize: tuple[float, float] = (11.0, 8.5),
    logo_size_inches: float = 0.52,
    backend: str = "matplotlib",
) -> tuple[Figure, Axes] | Any:
    """Create a diagonal iso-line EPA/efficiency scatter plot with team logos.

    Supports any narwhals-compatible DataFrame (Polars, pandas, etc.) and both
    ``"matplotlib"`` and ``"plotly"`` backends.

    Args:
        data: DataFrame containing team stats.
        x: X-axis column (default ``"off_epa"``).
        y: Y-axis column (default ``"def_epa"``).
        team_column: Column with team abbreviations.
        xlabel: Custom x-axis label.
        ylabel: Custom y-axis label.
        invert_y: Invert y-axis (standard for Defensive EPA allowed where lower is better).
        add_iso_lines: Draw diagonal net-efficiency reference lines.
        iso_step: Vertical spacing between iso-lines (in y units).
        iso_slope: Slope of iso-lines (1.0 matches ``off_epa - def_epa = const``).
        add_reference_lines: Draw horizontal and vertical average lines.
        reference_type: ``"mean"``, ``"median"``, or ``"both"``.
        quadrant_labels: Optional 4-tuple ``(top_right, top_left, bottom_right, bottom_left)``
            in visual screen corners. Defaults to NFL offense/defense labels.
        highlight: Optional team abbreviations to spotlight.
        title: Figure title.
        subtitle: Figure subtitle.
        source: Footer data source caption.
        author: Optional author/handle caption.
        dark_mode: Use dark publication palette.
        figsize: Figure size for matplotlib backend.
        logo_size_inches: Perceptual equal-area logo size in inches (matplotlib).
        backend: ``"matplotlib"`` or ``"plotly"``.
    """
    validate_required_columns(data, [x, y, team_column])
    df = to_pandas(data).dropna(subset=[x, y, team_column]).copy()
    if df.empty:
        msg = "No valid rows remaining after dropping NaN values."
        raise ValueError(msg)

    registry = get_team_registry()
    teams = [registry.normalize(str(t)) for t in df[team_column].tolist()]
    xv = df[x].to_numpy(dtype=float)
    yv = df[y].to_numpy(dtype=float)

    x_title = xlabel or x.replace("_", " ").title()
    y_title = ylabel or y.replace("_", " ").title()

    if quadrant_labels is None:
        if invert_y:
            quadrant_labels = (
                "Good Offense\nGood Defense",
                "Bad Offense\nGood Defense",
                "Good Offense\nBad Defense",
                "Bad Offense\nBad Defense",
            )
        else:
            quadrant_labels = (
                "High X\nHigh Y",
                "Low X\nHigh Y",
                "High X\nLow Y",
                "Low X\nLow Y",
            )

    if backend == "plotly":
        return _plot_epa_scatter_plotly(
            teams=teams,
            xv=xv,
            yv=yv,
            x_title=x_title,
            y_title=y_title,
            invert_y=invert_y,
            add_iso_lines=add_iso_lines,
            iso_step=iso_step,
            iso_slope=iso_slope,
            add_reference_lines=add_reference_lines,
            reference_type=reference_type,
            quadrant_labels=quadrant_labels,
            highlight=highlight,
            title=title,
            subtitle=subtitle,
            source=source,
            author=author,
            dark_mode=dark_mode,
        )

    if backend != "matplotlib":
        msg = f"Unsupported backend '{backend}'. Choose 'matplotlib' or 'plotly'."
        raise ValueError(msg)

    fig, ax = plt.subplots(figsize=figsize)
    pal = _get_palette(dark_mode)
    apply_publication_theme(fig, ax, dark_mode=dark_mode)

    x_span = max(float(xv.max() - xv.min()), 1e-6)
    y_span = max(float(yv.max() - yv.min()), 1e-6)
    x_pad, y_pad = x_span * 0.14, y_span * 0.14
    x_lo, x_hi = float(xv.min()) - x_pad, float(xv.max()) + x_pad
    y_lo, y_hi = float(yv.min()) - y_pad, float(yv.max()) + y_pad

    ax.set_xlim(x_lo, x_hi)
    if invert_y:
        ax.set_ylim(y_hi, y_lo)
    else:
        ax.set_ylim(y_lo, y_hi)

    # Diagonal iso-lines: y = iso_slope * x + intercept
    if add_iso_lines and iso_step > 0:
        corners_x = np.array([x_lo, x_hi, x_lo, x_hi])
        corners_y = np.array([y_lo, y_lo, y_hi, y_hi])
        intercepts = corners_y - iso_slope * corners_x
        c_min = np.floor(intercepts.min() / iso_step) * iso_step
        c_max = np.ceil(intercepts.max() / iso_step) * iso_step
        xs_line = np.array([x_lo, x_hi])
        for c_val in np.arange(c_min, c_max + iso_step * 0.5, iso_step):
            ax.plot(
                xs_line,
                iso_slope * xs_line + c_val,
                linestyle="--",
                linewidth=0.85,
                color=pal["iso"],
                alpha=0.45,
                zorder=1,
            )

    if add_reference_lines:
        if reference_type in {"mean", "both"}:
            add_mean_lines(
                ax, xv, axis="x", color=pal["ref"], alpha=0.65, linewidth=1.2
            )
            add_mean_lines(
                ax, yv, axis="y", color=pal["ref"], alpha=0.65, linewidth=1.2
            )
        if reference_type in {"median", "both"}:
            add_median_lines(
                ax, xv, axis="x", color=pal["ref"], alpha=0.5, linewidth=1.0
            )
            add_median_lines(
                ax, yv, axis="y", color=pal["ref"], alpha=0.5, linewidth=1.0
            )

    # Quadrant corner labels in axes coordinates
    tr, tl, br, bl = quadrant_labels
    corner_specs = [
        (0.985, 0.98, tr, "right", "top"),
        (0.015, 0.98, tl, "left", "top"),
        (0.985, 0.02, br, "right", "bottom"),
        (0.015, 0.02, bl, "left", "bottom"),
    ]
    for cx, cy, text, ha, va in corner_specs:
        if text:
            ax.text(
                cx,
                cy,
                text,
                transform=ax.transAxes,
                fontsize=9.5,
                fontweight="semibold",
                color=pal["muted"],
                alpha=0.75,
                ha=ha,
                va=va,
                zorder=2,
            )

    add_nfl_logos(
        ax,
        teams,
        xv,
        yv,
        size_inches=logo_size_inches,
        highlight=highlight,
        repel=repel,
        repel_padding=repel_padding,
        leader_lines=leader_lines,
    )

    ax.set_xlabel(x_title, fontsize=11.5, fontweight="semibold", labelpad=8)
    ax.set_ylabel(y_title, fontsize=11.5, fontweight="semibold", labelpad=8)

    top_margin = 0.86 if (title and subtitle) else (0.91 if title else 0.96)
    fig.subplots_adjust(left=0.09, right=0.96, top=top_margin, bottom=0.10)
    add_attribution_footer(
        fig,
        title=title,
        subtitle=subtitle,
        source=source,
        author=author,
        dark_mode=dark_mode,
        left=0.09,
        right=0.96,
    )
    return fig, ax


def _plot_epa_scatter_plotly(
    *,
    teams: list[str],
    xv: np.ndarray,
    yv: np.ndarray,
    x_title: str,
    y_title: str,
    invert_y: bool,
    add_iso_lines: bool,
    iso_step: float,
    iso_slope: float,
    add_reference_lines: bool,
    reference_type: str,
    quadrant_labels: tuple[str, str, str, str],
    highlight: Iterable[str] | None,
    title: str | None,
    subtitle: str | None,
    source: str | None,
    author: str | None,
    dark_mode: bool,
) -> Any:
    import plotly.graph_objects as go

    from nflplotpy.plotly.traces import add_nfl_logos_trace

    pal = _get_palette(dark_mode)
    fig = go.Figure()

    x_span = max(float(xv.max() - xv.min()), 1e-6)
    y_span = max(float(yv.max() - yv.min()), 1e-6)
    x_lo, x_hi = float(xv.min()) - x_span * 0.14, float(xv.max()) + x_span * 0.14
    y_lo, y_hi = float(yv.min()) - y_span * 0.14, float(yv.max()) + y_span * 0.14

    if add_iso_lines and iso_step > 0:
        corners_x = np.array([x_lo, x_hi, x_lo, x_hi])
        corners_y = np.array([y_lo, y_lo, y_hi, y_hi])
        intercepts = corners_y - iso_slope * corners_x
        c_min = np.floor(intercepts.min() / iso_step) * iso_step
        c_max = np.ceil(intercepts.max() / iso_step) * iso_step
        for c_val in np.arange(c_min, c_max + iso_step * 0.5, iso_step):
            fig.add_shape(
                type="line",
                x0=x_lo,
                y0=iso_slope * x_lo + c_val,
                x1=x_hi,
                y1=iso_slope * x_hi + c_val,
                line={"color": pal["iso"], "width": 1, "dash": "dash"},
                opacity=0.45,
                layer="below",
            )

    if add_reference_lines:
        if reference_type in {"mean", "both"}:
            fig.add_vline(x=float(xv.mean()), line_color=pal["ref"], line_dash="dot")
            fig.add_hline(y=float(yv.mean()), line_color=pal["ref"], line_dash="dot")
        if reference_type in {"median", "both"}:
            fig.add_vline(
                x=float(np.median(xv)), line_color=pal["ref"], line_dash="dash"
            )
            fig.add_hline(
                y=float(np.median(yv)), line_color=pal["ref"], line_dash="dash"
            )

    registry = get_team_registry()
    hover_texts = [
        f"<b>{registry.get(t).name} ({t})</b><br>"
        f"{x_title}: {xi:.3f}<br>{y_title}: {yi:.3f}"
        for t, xi, yi in zip(teams, xv, yv, strict=True)
    ]

    add_nfl_logos_trace(
        fig,
        teams=teams,
        x=xv.tolist(),
        y=yv.tolist(),
        size=min(x_span, y_span) * 0.11,
        hover_texts=hover_texts,
        highlight=highlight,
        add_hover_trace=True,
    )

    tr, tl, br, bl = quadrant_labels
    for ax_x, ax_y, text, xanchor, yanchor in [
        (0.99, 0.99, tr, "right", "top"),
        (0.01, 0.99, tl, "left", "top"),
        (0.99, 0.01, br, "right", "bottom"),
        (0.01, 0.01, bl, "left", "bottom"),
    ]:
        if text:
            fig.add_annotation(
                x=ax_x,
                y=ax_y,
                xref="paper",
                yref="paper",
                text=text.replace("\n", "<br>"),
                showarrow=False,
                xanchor=xanchor,
                yanchor=yanchor,
                font={"size": 11, "color": pal["muted"]},
                opacity=0.75,
            )

    full_title = title or ""
    if subtitle:
        full_title = (
            f"{full_title}<br><sup>{subtitle}</sup>" if full_title else subtitle
        )

    fig.update_layout(
        title={"text": full_title, "x": 0.02, "font": {"color": pal["text"]}},
        paper_bgcolor=pal["fig_bg"],
        plot_bgcolor=pal["ax_bg"],
        font={"color": pal["text"]},
        xaxis={
            "title": x_title,
            "range": [x_lo, x_hi],
            "gridcolor": pal["grid"],
            "zeroline": False,
        },
        yaxis={
            "title": y_title,
            "range": [y_hi, y_lo] if invert_y else [y_lo, y_hi],
            "gridcolor": pal["grid"],
            "zeroline": False,
        },
        margin={"l": 70, "r": 30, "t": 85 if full_title else 35, "b": 65},
    )

    parts = [p for p in (source, f"Chart: {author}" if author else None) if p]
    if parts:
        fig.add_annotation(
            x=1.0,
            y=-0.12,
            xref="paper",
            yref="paper",
            text="  |  ".join(parts),
            showarrow=False,
            xanchor="right",
            font={"size": 10, "color": pal["muted"]},
        )

    return fig


def plot_team_dumbbell(
    data: Any,
    start_col: str,
    end_col: str,
    *,
    team_column: str = "team",
    start_label: str | None = None,
    end_label: str | None = None,
    xlabel: str | None = None,
    sort_by: str = "end",
    ascending: bool = False,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = "Data: nflreadpy",
    author: str | None = None,
    dark_mode: bool = False,
    highlight: Iterable[str] | None = None,
    figsize: tuple[float, float] | None = None,
    logo_size_inches: float = 0.28,
) -> tuple[Figure, Axes]:
    """Create a ranked horizontal dumbbell chart comparing two metrics per team.

    Connectors use dark-mode-safe team colors; endpoints distinguish *start_col*
    (hollow/muted dot) from *end_col* (filled dot + team logo).
    """
    validate_required_columns(data, [team_column, start_col, end_col])
    df = to_pandas(data).dropna(subset=[team_column, start_col, end_col]).copy()
    if df.empty:
        msg = "No valid rows remaining after dropping NaN values."
        raise ValueError(msg)

    df["_delta"] = df[end_col] - df[start_col]
    sort_map = {"start": start_col, "end": end_col, "delta": "_delta"}
    if sort_by not in sort_map:
        msg = f"Invalid sort_by '{sort_by}'. Choose from 'start', 'end', 'delta'."
        raise ValueError(msg)
    df = df.sort_values(sort_map[sort_by], ascending=not ascending).reset_index(
        drop=True
    )

    n = len(df)
    if figsize is None:
        figsize = (10.0, max(4.5, 1.5 + n * 0.34))

    fig, ax = plt.subplots(figsize=figsize)
    pal = _get_palette(dark_mode)
    apply_publication_theme(fig, ax, dark_mode=dark_mode, grid_axis="x")

    registry = get_team_registry()
    teams = [registry.normalize(str(t)) for t in df[team_column].tolist()]
    starts = df[start_col].to_numpy(dtype=float)
    ends = df[end_col].to_numpy(dtype=float)
    ys = np.arange(n, dtype=float)

    hl_set = {registry.normalize(t) for t in highlight} if highlight else None

    for y_i, team, s_val, e_val in zip(ys, teams, starts, ends, strict=True):
        is_hl = hl_set is None or team in hl_set
        line_color = (
            resolve_dark_mode_color(team, background=pal["ax_bg"])
            if dark_mode
            else registry.color(team, "primary")
        )
        alpha = 0.9 if is_hl else 0.2
        ax.plot(
            [s_val, e_val],
            [y_i, y_i],
            color=line_color,
            linewidth=2.6 if is_hl else 1.6,
            alpha=alpha,
            zorder=2,
        )
        ax.scatter(
            [s_val],
            [y_i],
            s=42,
            facecolor=pal["ax_bg"],
            edgecolor=line_color,
            linewidth=1.8,
            alpha=alpha,
            zorder=3,
        )
        ax.scatter(
            [e_val],
            [y_i],
            s=48,
            facecolor=line_color,
            edgecolor=pal["ax_bg"],
            linewidth=0.8,
            alpha=alpha,
            zorder=4,
        )

    all_vals = np.concatenate([starts, ends])
    span = max(float(all_vals.max() - all_vals.min()), 1e-6)
    x_lo = float(all_vals.min()) - span * 0.14
    x_hi = float(all_vals.max()) + span * 0.10
    ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(-0.7, n - 0.3)

    logo_x = np.full(n, x_lo + span * 0.045)
    add_nfl_logos(
        ax,
        teams,
        logo_x,
        ys,
        size_inches=logo_size_inches,
        highlight=highlight,
    )

    ax.set_yticks(ys)
    ax.set_yticklabels(teams, fontsize=8.5, fontweight="semibold")
    ax.set_xlabel(
        xlabel or f"{start_label or start_col}  →  {end_label or end_col}",
        fontsize=11,
        fontweight="semibold",
        labelpad=8,
    )

    # Legend proxies
    s_lbl = start_label or start_col.replace("_", " ").title()
    e_lbl = end_label or end_col.replace("_", " ").title()
    handles = [
        ax.scatter(
            [],
            [],
            s=50,
            facecolor=pal["ax_bg"],
            edgecolor=pal["text"],
            linewidth=1.8,
            label=s_lbl,
        ),
        ax.scatter(
            [],
            [],
            s=54,
            facecolor=pal["text"],
            edgecolor=pal["ax_bg"],
            linewidth=0.8,
            label=e_lbl,
        ),
    ]
    legend = ax.legend(
        handles=handles,
        loc="upper right",
        frameon=False,
        ncol=2,
        fontsize=9.5,
    )
    for text_item in legend.get_texts():
        text_item.set_color(pal["text"])

    top_margin = 0.87 if (title and subtitle) else (0.92 if title else 0.96)
    fig.subplots_adjust(left=0.09, right=0.96, top=top_margin, bottom=0.09)
    add_attribution_footer(
        fig,
        title=title,
        subtitle=subtitle,
        source=source,
        author=author,
        dark_mode=dark_mode,
        left=0.09,
        right=0.96,
    )
    return fig, ax
