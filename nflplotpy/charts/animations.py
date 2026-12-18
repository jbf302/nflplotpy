"""Animated season-progression charts with moving team logos and ghosted trails."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

from nflplotpy.core.dataframes import to_pandas, validate_required_columns
from nflplotpy.core.registry import get_team_registry
from nflplotpy.core.transforms import resolve_dark_mode_color
from nflplotpy.matplotlib.artists import add_nfl_logos

from .recipes import _get_palette, add_attribution_footer, apply_publication_theme

if TYPE_CHECKING:
    from collections.abc import Iterable


def plot_season_progression(
    data: Any,
    *,
    x: str = "off_epa",
    y: str = "def_epa",
    period_col: str = "week",
    team_column: str = "team",
    trail_length: int = 3,
    invert_y: bool = False,
    xlabel: str | None = None,
    ylabel: str | None = None,
    highlight: Iterable[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = "Data: nflreadpy",
    author: str | None = None,
    dark_mode: bool = False,
    figsize: tuple[float, float] = (10.5, 8.0),
    logo_size_inches: float = 0.48,
    interval_ms: int = 750,
    backend: str = "plotly",
) -> Any:
    """Animate week-by-week team trajectories with ghosted trail segments.

    Args:
        data: narwhals-compatible DataFrame with team, period, x, and y columns.
        x: X-axis metric column.
        y: Y-axis metric column.
        period_col: Ordered time-step column (e.g. ``"week"``).
        team_column: Team abbreviation column.
        trail_length: Number of previous periods to draw as fading trails (0 = none).
        invert_y: Invert y-axis (useful for Defensive EPA allowed).
        backend: ``"plotly"`` returns a ``go.Figure`` with animation frames and a
            Play/Pause slider; ``"matplotlib"`` returns a ``(fig, FuncAnimation)``
            tuple ready for ``anim.save("out.gif")`` or ``anim.save("out.mp4")``.
    """
    validate_required_columns(data, [team_column, period_col, x, y])
    df = to_pandas(data).dropna(subset=[team_column, period_col, x, y]).copy()
    if df.empty:
        msg = "No valid rows remaining after dropping NaN values."
        raise ValueError(msg)

    registry = get_team_registry()
    df["_team"] = [registry.normalize(str(t)) for t in df[team_column].tolist()]
    periods = sorted(df[period_col].unique().tolist())

    x_title = xlabel or x.replace("_", " ").title()
    y_title = ylabel or y.replace("_", " ").title()
    xv_all = df[x].to_numpy(dtype=float)
    yv_all = df[y].to_numpy(dtype=float)
    x_span = max(float(xv_all.max() - xv_all.min()), 1e-6)
    y_span = max(float(yv_all.max() - yv_all.min()), 1e-6)
    x_lo, x_hi = (
        float(xv_all.min()) - x_span * 0.14,
        float(xv_all.max()) + x_span * 0.14,
    )
    y_lo, y_hi = (
        float(yv_all.min()) - y_span * 0.14,
        float(yv_all.max()) + y_span * 0.14,
    )

    if backend == "plotly":
        return _progression_plotly(
            df=df,
            periods=periods,
            period_col=period_col,
            x=x,
            y=y,
            x_title=x_title,
            y_title=y_title,
            x_lo=x_lo,
            x_hi=x_hi,
            y_lo=y_lo,
            y_hi=y_hi,
            x_span=x_span,
            y_span=y_span,
            invert_y=invert_y,
            trail_length=trail_length,
            highlight=highlight,
            title=title,
            subtitle=subtitle,
            source=source,
            author=author,
            dark_mode=dark_mode,
            interval_ms=interval_ms,
        )

    if backend == "matplotlib":
        return _progression_matplotlib(
            df=df,
            periods=periods,
            period_col=period_col,
            x=x,
            y=y,
            x_title=x_title,
            y_title=y_title,
            x_lo=x_lo,
            x_hi=x_hi,
            y_lo=y_lo,
            y_hi=y_hi,
            invert_y=invert_y,
            trail_length=trail_length,
            highlight=highlight,
            title=title,
            subtitle=subtitle,
            source=source,
            author=author,
            dark_mode=dark_mode,
            figsize=figsize,
            logo_size_inches=logo_size_inches,
            interval_ms=interval_ms,
        )

    msg = f"Unsupported backend '{backend}'. Choose 'plotly' or 'matplotlib'."
    raise ValueError(msg)


def _progression_plotly(
    *,
    df: Any,
    periods: list[Any],
    period_col: str,
    x: str,
    y: str,
    x_title: str,
    y_title: str,
    x_lo: float,
    x_hi: float,
    y_lo: float,
    y_hi: float,
    x_span: float,
    y_span: float,
    invert_y: bool,
    trail_length: int,
    highlight: Iterable[str] | None,
    title: str | None,
    subtitle: str | None,
    source: str | None,
    author: str | None,
    dark_mode: bool,
    interval_ms: int,
) -> Any:
    import plotly.graph_objects as go

    pal = _get_palette(dark_mode)
    registry = get_team_registry()
    hl_set = {registry.normalize(t) for t in highlight} if highlight else None
    logo_size = min(x_span, y_span) * 0.11

    def _frame_payload(p_idx: int) -> tuple[list[Any], list[dict[str, Any]]]:
        period = periods[p_idx]
        cur = df[df[period_col] == period]
        trail_x: list[float | None] = []
        trail_y: list[float | None] = []
        if trail_length > 0 and p_idx > 0:
            window = periods[max(0, p_idx - trail_length) : p_idx + 1]
            hist = df[df[period_col].isin(window)]
            for team, grp in hist.groupby("_team"):
                if hl_set is not None and team not in hl_set:
                    continue
                ordered = grp.sort_values(period_col)
                trail_x.extend(ordered[x].tolist())
                trail_x.append(None)
                trail_y.extend(ordered[y].tolist())
                trail_y.append(None)

        traces = [
            go.Scatter(
                x=trail_x,
                y=trail_y,
                mode="lines",
                line={"color": pal["iso"], "width": 1.6},
                opacity=0.45,
                hoverinfo="skip",
                showlegend=False,
            ),
            go.Scatter(
                x=cur[x].tolist(),
                y=cur[y].tolist(),
                mode="markers",
                marker={"size": 24, "color": "rgba(0,0,0,0)"},
                text=[
                    f"<b>{t}</b> ({period_col.title()} {period})<br>"
                    f"{x_title}: {xi:.3f}<br>{y_title}: {yi:.3f}"
                    for t, xi, yi in zip(cur["_team"], cur[x], cur[y], strict=True)
                ],
                hovertemplate="%{text}<extra></extra>",
                showlegend=False,
            ),
        ]

        images: list[dict[str, Any]] = []
        for t, xi, yi in zip(cur["_team"], cur[x], cur[y], strict=True):
            is_hl = hl_set is None or t in hl_set
            images.append(
                {
                    "source": registry.logo_url(t),
                    "xref": "x",
                    "yref": "y",
                    "x": float(xi),
                    "y": float(yi),
                    "sizex": logo_size,
                    "sizey": logo_size,
                    "sizing": "contain",
                    "opacity": 1.0 if is_hl else 0.22,
                    "layer": "above",
                    "xanchor": "center",
                    "yanchor": "middle",
                }
            )
        return traces, images

    init_traces, init_images = _frame_payload(0)
    frames = []
    steps = []
    for idx, period in enumerate(periods):
        f_traces, f_images = _frame_payload(idx)
        name = str(period)
        frames.append(go.Frame(data=f_traces, layout={"images": f_images}, name=name))
        steps.append(
            {
                "label": name,
                "method": "animate",
                "args": [
                    [name],
                    {
                        "frame": {"duration": interval_ms, "redraw": True},
                        "mode": "immediate",
                    },
                ],
            }
        )

    fig = go.Figure(data=init_traces, frames=frames)
    full_title = title or ""
    if subtitle:
        full_title = (
            f"{full_title}<br><sup>{subtitle}</sup>" if full_title else subtitle
        )

    fig.update_layout(
        title={"text": full_title, "x": 0.02, "font": {"color": pal["text"]}},
        images=init_images,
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
        updatemenus=[
            {
                "type": "buttons",
                "showactive": False,
                "x": 0.0,
                "y": -0.16,
                "buttons": [
                    {
                        "label": "Play",
                        "method": "animate",
                        "args": [
                            None,
                            {
                                "frame": {"duration": interval_ms, "redraw": True},
                                "fromcurrent": True,
                            },
                        ],
                    },
                    {
                        "label": "Pause",
                        "method": "animate",
                        "args": [
                            [None],
                            {
                                "frame": {"duration": 0, "redraw": False},
                                "mode": "immediate",
                            },
                        ],
                    },
                ],
            }
        ],
        sliders=[
            {
                "active": 0,
                "x": 0.14,
                "len": 0.86,
                "y": -0.14,
                "currentvalue": {"prefix": f"{period_col.title()}: "},
                "steps": steps,
            }
        ],
        margin={"l": 70, "r": 30, "t": 85 if full_title else 35, "b": 100},
    )

    parts = [p for p in (source, f"Chart: {author}" if author else None) if p]
    if parts:
        fig.add_annotation(
            x=1.0,
            y=1.06,
            xref="paper",
            yref="paper",
            text="  |  ".join(parts),
            showarrow=False,
            xanchor="right",
            font={"size": 10, "color": pal["muted"]},
        )
    return fig


def _progression_matplotlib(
    *,
    df: Any,
    periods: list[Any],
    period_col: str,
    x: str,
    y: str,
    x_title: str,
    y_title: str,
    x_lo: float,
    x_hi: float,
    y_lo: float,
    y_hi: float,
    invert_y: bool,
    trail_length: int,
    highlight: Iterable[str] | None,
    title: str | None,
    subtitle: str | None,
    source: str | None,
    author: str | None,
    dark_mode: bool,
    figsize: tuple[float, float],
    logo_size_inches: float,
    interval_ms: int,
) -> tuple[Any, FuncAnimation]:
    fig, ax = plt.subplots(figsize=figsize)
    pal = _get_palette(dark_mode)
    registry = get_team_registry()
    hl_set = {registry.normalize(t) for t in highlight} if highlight else None

    def _draw_frame(p_idx: int) -> list[Any]:
        ax.clear()
        apply_publication_theme(fig, ax, dark_mode=dark_mode)
        ax.set_xlim(x_lo, x_hi)
        ax.set_ylim(y_hi, y_lo) if invert_y else ax.set_ylim(y_lo, y_hi)

        period = periods[p_idx]
        if trail_length > 0 and p_idx > 0:
            window = periods[max(0, p_idx - trail_length) : p_idx + 1]
            hist = df[df[period_col].isin(window)]
            for team, grp in hist.groupby("_team"):
                is_hl = hl_set is None or team in hl_set
                ordered = grp.sort_values(period_col)
                xs = ordered[x].to_numpy(dtype=float)
                ys = ordered[y].to_numpy(dtype=float)
                color = (
                    resolve_dark_mode_color(str(team), background=pal["ax_bg"])
                    if dark_mode
                    else registry.color(str(team), "primary")
                )
                for seg in range(len(xs) - 1):
                    fade = ((seg + 1) / max(1, len(xs) - 1)) * (0.55 if is_hl else 0.12)
                    ax.plot(
                        xs[seg : seg + 2],
                        ys[seg : seg + 2],
                        color=color,
                        alpha=fade,
                        linewidth=1.8,
                        zorder=2,
                    )

        cur = df[df[period_col] == period]
        add_nfl_logos(
            ax,
            cur["_team"].tolist(),
            cur[x].to_numpy(dtype=float),
            cur[y].to_numpy(dtype=float),
            size_inches=logo_size_inches,
            highlight=highlight,
        )
        ax.text(
            0.985,
            0.02,
            f"{period_col.title()} {period}",
            transform=ax.transAxes,
            fontsize=18,
            fontweight="bold",
            color=pal["muted"],
            alpha=0.55,
            ha="right",
            va="bottom",
        )
        ax.set_xlabel(x_title, fontsize=11, fontweight="semibold")
        ax.set_ylabel(y_title, fontsize=11, fontweight="semibold")
        return []

    _draw_frame(0)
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
    anim = FuncAnimation(
        fig, _draw_frame, frames=len(periods), interval=interval_ms, blit=False
    )
    return fig, anim
