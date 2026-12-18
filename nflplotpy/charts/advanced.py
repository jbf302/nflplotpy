"""Additional flagship NFL chart recipes: bump, lollipop, and win probability."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import matplotlib.pyplot as plt
import numpy as np

from nflplotpy.core.dataframes import to_pandas, validate_required_columns
from nflplotpy.core.registry import get_team_registry
from nflplotpy.core.transforms import (
    resolve_dark_mode_color,
    resolve_matchup_colors,
)
from nflplotpy.matplotlib.artists import add_nfl_logos

from .recipes import _get_palette, add_attribution_footer, apply_publication_theme

if TYPE_CHECKING:
    from collections.abc import Iterable

    from matplotlib.axes import Axes
    from matplotlib.figure import Figure


def _team_line_color(team: str, dark_mode: bool, bg: str) -> str:
    registry = get_team_registry()
    if dark_mode:
        return resolve_dark_mode_color(team, background=bg)
    return registry.color(team, "primary")


def _smooth_curve(
    xs: np.ndarray, ys: np.ndarray, points_per_seg: int = 16
) -> tuple[np.ndarray, np.ndarray]:
    """Generate a smooth cosine-interpolated curve between consecutive points."""
    if len(xs) < 2:
        return xs, ys
    out_x: list[np.ndarray] = []
    out_y: list[np.ndarray] = []
    t = np.linspace(0.0, 1.0, points_per_seg, endpoint=False)
    mu = (1.0 - np.cos(t * np.pi)) * 0.5
    for i in range(len(xs) - 1):
        out_x.append(xs[i] + (xs[i + 1] - xs[i]) * t)
        out_y.append(ys[i] + (ys[i + 1] - ys[i]) * mu)
    out_x.append(np.array([xs[-1]]))
    out_y.append(np.array([ys[-1]]))
    return np.concatenate(out_x), np.concatenate(out_y)


def plot_team_bump_chart(
    data: Any,
    *,
    period_col: str = "week",
    value_col: str = "rank",
    team_column: str = "team",
    invert_y: bool = True,
    smooth: bool = True,
    show_start_logos: bool = True,
    show_end_logos: bool = True,
    xlabel: str | None = None,
    ylabel: str | None = None,
    highlight: Iterable[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = "Data: nflreadpy",
    author: str | None = None,
    dark_mode: bool = False,
    figsize: tuple[float, float] = (12.0, 7.5),
    logo_size_inches: float = 0.34,
) -> tuple[Figure, Axes]:
    """Create a weekly bump / slope chart with team-colored ribbons and end logos."""
    validate_required_columns(data, [team_column, period_col, value_col])
    df = to_pandas(data).dropna(subset=[team_column, period_col, value_col]).copy()
    if df.empty:
        msg = "No valid rows remaining after dropping NaN values."
        raise ValueError(msg)

    registry = get_team_registry()
    df["_team"] = [registry.normalize(str(t)) for t in df[team_column].tolist()]
    periods = sorted(df[period_col].unique().tolist())
    period_to_x = {p: float(i) for i, p in enumerate(periods)}
    df["_x"] = df[period_col].map(period_to_x)

    fig, ax = plt.subplots(figsize=figsize)
    pal = _get_palette(dark_mode)
    apply_publication_theme(fig, ax, dark_mode=dark_mode, grid_axis="x")

    hl_set = {registry.normalize(t) for t in highlight} if highlight else None
    start_teams: list[str] = []
    start_x: list[float] = []
    start_y: list[float] = []
    end_teams: list[str] = []
    end_x: list[float] = []
    end_y: list[float] = []

    for team, group in df.groupby("_team", sort=True):
        sub = group.sort_values("_x")
        xs = sub["_x"].to_numpy(dtype=float)
        ys = sub[value_col].to_numpy(dtype=float)
        is_hl = hl_set is None or team in hl_set
        color = _team_line_color(str(team), dark_mode, pal["ax_bg"])
        alpha = 0.9 if is_hl else 0.16
        lw = 3.0 if is_hl else 1.5
        z = 4 if is_hl else 2

        cx, cy = _smooth_curve(xs, ys) if smooth else (xs, ys)
        ax.plot(
            cx,
            cy,
            color=color,
            linewidth=lw,
            alpha=alpha,
            solid_capstyle="round",
            zorder=z,
        )
        ax.scatter(xs, ys, s=18 if is_hl else 8, color=color, alpha=alpha, zorder=z + 1)

        if show_start_logos:
            start_teams.append(str(team))
            start_x.append(float(xs[0]))
            start_y.append(float(ys[0]))
        if show_end_logos and len(xs) > 1:
            end_teams.append(str(team))
            end_x.append(float(xs[-1]))
            end_y.append(float(ys[-1]))

    n_periods = len(periods)
    pad_x = max(0.35, n_periods * 0.05)
    ax.set_xlim(-pad_x, max(0, n_periods - 1) + pad_x)
    y_vals = df[value_col].to_numpy(dtype=float)
    y_span = max(float(y_vals.max() - y_vals.min()), 1.0)
    y_pad = y_span * 0.08
    if invert_y:
        ax.set_ylim(float(y_vals.max()) + y_pad, float(y_vals.min()) - y_pad)
    else:
        ax.set_ylim(float(y_vals.min()) - y_pad, float(y_vals.max()) + y_pad)

    logo_teams = start_teams + end_teams
    logo_x = start_x + end_x
    logo_y = start_y + end_y
    if logo_teams:
        add_nfl_logos(
            ax,
            logo_teams,
            logo_x,
            logo_y,
            size_inches=logo_size_inches,
            highlight=highlight,
        )

    ax.set_xticks([float(i) for i in range(n_periods)])
    ax.set_xticklabels([str(p) for p in periods], fontsize=9.5)
    ax.set_xlabel(
        xlabel or period_col.replace("_", " ").title(),
        fontsize=11,
        fontweight="semibold",
    )
    ax.set_ylabel(
        ylabel or value_col.replace("_", " ").title(),
        fontsize=11,
        fontweight="semibold",
    )

    top_margin = 0.87 if (title and subtitle) else (0.92 if title else 0.96)
    fig.subplots_adjust(left=0.08, right=0.96, top=top_margin, bottom=0.10)
    add_attribution_footer(
        fig,
        title=title,
        subtitle=subtitle,
        source=source,
        author=author,
        dark_mode=dark_mode,
        left=0.08,
        right=0.96,
    )
    return fig, ax


def plot_team_lollipop(
    data: Any,
    value_col: str,
    *,
    team_column: str = "team",
    orientation: str = "horizontal",
    ascending: bool = False,
    baseline: float = 0.0,
    show_values: bool = False,
    value_format: str = "{:.2f}",
    xlabel: str | None = None,
    ylabel: str | None = None,
    highlight: Iterable[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = "Data: nflreadpy",
    author: str | None = None,
    dark_mode: bool = False,
    figsize: tuple[float, float] | None = None,
    logo_size_inches: float = 0.34,
) -> tuple[Figure, Axes]:
    """Create a ranked logo-tipped lollipop chart (horizontal or vertical)."""
    if orientation not in {"horizontal", "vertical"}:
        msg = "orientation must be 'horizontal' or 'vertical'."
        raise ValueError(msg)

    validate_required_columns(data, [team_column, value_col])
    df = to_pandas(data).dropna(subset=[team_column, value_col]).copy()
    if df.empty:
        msg = "No valid rows remaining after dropping NaN values."
        raise ValueError(msg)

    # For horizontal, highest goes to top (largest y) when ascending=False
    sort_asc = (not ascending) if orientation == "horizontal" else ascending
    df = df.sort_values(value_col, ascending=sort_asc).reset_index(drop=True)

    registry = get_team_registry()
    teams = [registry.normalize(str(t)) for t in df[team_column].tolist()]
    vals = df[value_col].to_numpy(dtype=float)
    n = len(teams)
    idx = np.arange(n, dtype=float)

    if figsize is None:
        if orientation == "horizontal":
            figsize = (10.0, max(4.5, 1.5 + n * 0.34))
        else:
            figsize = (max(8.5, 1.8 + n * 0.42), 6.5)

    fig, ax = plt.subplots(figsize=figsize)
    pal = _get_palette(dark_mode)
    apply_publication_theme(
        fig,
        ax,
        dark_mode=dark_mode,
        grid_axis="x" if orientation == "horizontal" else "y",
    )

    hl_set = {registry.normalize(t) for t in highlight} if highlight else None
    val_min = min(float(vals.min()), baseline)
    val_max = max(float(vals.max()), baseline)
    span = max(val_max - val_min, 1e-6)

    for i, team, val in zip(idx, teams, vals, strict=True):
        is_hl = hl_set is None or team in hl_set
        color = _team_line_color(team, dark_mode, pal["ax_bg"])
        alpha = 0.9 if is_hl else 0.2
        if orientation == "horizontal":
            ax.plot(
                [baseline, val],
                [i, i],
                color=color,
                linewidth=3.0,
                alpha=alpha,
                zorder=2,
            )
            if show_values:
                offset = span * 0.045 if val >= baseline else -span * 0.045
                ax.text(
                    val + offset,
                    i,
                    value_format.format(val),
                    fontsize=8.5,
                    color=pal["muted"],
                    va="center",
                    ha="left" if val >= baseline else "right",
                    alpha=alpha,
                )
        else:
            ax.plot(
                [i, i],
                [baseline, val],
                color=color,
                linewidth=3.0,
                alpha=alpha,
                zorder=2,
            )
            if show_values:
                offset = span * 0.05 if val >= baseline else -span * 0.05
                ax.text(
                    i,
                    val + offset,
                    value_format.format(val),
                    fontsize=8.0,
                    color=pal["muted"],
                    ha="center",
                    va="bottom" if val >= baseline else "top",
                    alpha=alpha,
                )

    if orientation == "horizontal":
        ax.axvline(
            baseline,
            color=pal["ref"],
            linewidth=1.0,
            linestyle="--",
            alpha=0.7,
            zorder=1,
        )
        ax.set_xlim(val_min - span * 0.14, val_max + span * 0.14)
        ax.set_ylim(-0.7, n - 0.3)
        ax.set_yticks(idx)
        ax.set_yticklabels(teams, fontsize=8.5, fontweight="semibold")
        ax.set_xlabel(
            xlabel or value_col.replace("_", " ").title(),
            fontsize=11,
            fontweight="semibold",
        )
        add_nfl_logos(
            ax, teams, vals, idx, size_inches=logo_size_inches, highlight=highlight
        )
    else:
        ax.axhline(
            baseline,
            color=pal["ref"],
            linewidth=1.0,
            linestyle="--",
            alpha=0.7,
            zorder=1,
        )
        ax.set_ylim(val_min - span * 0.14, val_max + span * 0.14)
        ax.set_xlim(-0.7, n - 0.3)
        ax.set_xticks(idx)
        ax.set_xticklabels(
            teams, fontsize=8.0, fontweight="semibold", rotation=45, ha="right"
        )
        ax.set_ylabel(
            ylabel or value_col.replace("_", " ").title(),
            fontsize=11,
            fontweight="semibold",
        )
        add_nfl_logos(
            ax, teams, idx, vals, size_inches=logo_size_inches, highlight=highlight
        )

    top_margin = 0.87 if (title and subtitle) else (0.92 if title else 0.96)
    fig.subplots_adjust(left=0.09, right=0.96, top=top_margin, bottom=0.11)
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


def plot_win_probability(
    data: Any,
    *,
    home_team: str,
    away_team: str,
    x_col: str = "play_number",
    home_wp_col: str = "home_wp",
    scoring_team_col: str | None = None,
    invert_x: bool = False,
    xlabel: str | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = "Data: nflreadpy",
    author: str | None = None,
    dark_mode: bool = False,
    figsize: tuple[float, float] = (12.0, 6.2),
    logo_size_inches: float = 0.38,
) -> tuple[Figure, Axes]:
    """Create a win-probability chart with clash-resolved team fills & scoring logos."""
    validate_required_columns(data, [x_col, home_wp_col])
    df = to_pandas(data).dropna(subset=[x_col, home_wp_col]).copy()
    if df.empty:
        msg = "No valid rows remaining after dropping NaN values."
        raise ValueError(msg)

    registry = get_team_registry()
    home = registry.normalize(home_team)
    away = registry.normalize(away_team)

    fig, ax = plt.subplots(figsize=figsize)
    pal = _get_palette(dark_mode)
    apply_publication_theme(fig, ax, dark_mode=dark_mode, grid_axis="y")

    home_color, away_color = resolve_matchup_colors(home, away, background=pal["ax_bg"])

    xs = df[x_col].to_numpy(dtype=float)
    wp = np.clip(df[home_wp_col].to_numpy(dtype=float), 0.0, 1.0)

    ax.axhline(
        0.5, color=pal["ref"], linestyle="--", linewidth=1.0, alpha=0.7, zorder=1
    )
    ax.fill_between(
        xs,
        0.5,
        wp,
        where=wp >= 0.5,
        interpolate=True,
        color=home_color,
        alpha=0.32,
        zorder=2,
    )
    ax.fill_between(
        xs,
        0.5,
        wp,
        where=wp < 0.5,
        interpolate=True,
        color=away_color,
        alpha=0.32,
        zorder=2,
    )
    ax.plot(xs, wp, color=pal["text"], linewidth=1.9, alpha=0.9, zorder=3)

    if scoring_team_col and scoring_team_col in df.columns:
        mask = df[scoring_team_col].notna() & (
            df[scoring_team_col].astype(str).str.strip() != ""
        )
        scored = df[mask]
        if not scored.empty:
            s_teams = [
                registry.normalize(str(t)) for t in scored[scoring_team_col].tolist()
            ]
            s_x = scored[x_col].to_numpy(dtype=float)
            s_y = np.clip(scored[home_wp_col].to_numpy(dtype=float), 0.0, 1.0)
            ax.scatter(s_x, s_y, s=36, color=pal["text"], zorder=4)
            add_nfl_logos(ax, s_teams, s_x, s_y, size_inches=logo_size_inches)

    x_lo, x_hi = float(xs.min()), float(xs.max())
    if invert_x:
        ax.set_xlim(x_hi, x_lo)
    else:
        ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(-0.02, 1.02)
    ax.set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])

    ax.text(
        0.01,
        0.96,
        f"{home} Win Prob",
        transform=ax.transAxes,
        fontsize=10,
        fontweight="bold",
        color=home_color,
        va="top",
        ha="left",
    )
    ax.text(
        0.01,
        0.04,
        f"{away} Win Prob",
        transform=ax.transAxes,
        fontsize=10,
        fontweight="bold",
        color=away_color,
        va="bottom",
        ha="left",
    )

    ax.set_xlabel(
        xlabel or x_col.replace("_", " ").title(), fontsize=11, fontweight="semibold"
    )
    ax.set_ylabel(f"{home} Win Probability", fontsize=11, fontweight="semibold")

    default_title = title or f"{away} at {home} — Win Probability"
    top_margin = 0.85 if subtitle else 0.90
    fig.subplots_adjust(left=0.08, right=0.96, top=top_margin, bottom=0.11)
    add_attribution_footer(
        fig,
        title=default_title,
        subtitle=subtitle,
        source=source,
        author=author,
        dark_mode=dark_mode,
        left=0.08,
        right=0.96,
    )
    return fig, ax
