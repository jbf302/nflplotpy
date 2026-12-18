"""Lightweight NFL football field canvas with optional sportypy delegation."""

from __future__ import annotations

from typing import TYPE_CHECKING

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt

from nflplotpy.core.registry import get_team_registry
from nflplotpy.core.transforms import contrast_text_color, resolve_matchup_colors
from nflplotpy.matplotlib.artists import add_nfl_logo

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure


def create_nfl_field(
    *,
    home_team: str | None = None,
    away_team: str | None = None,
    midfield_logo: str = "home",
    show_yard_numbers: bool = True,
    turf_color: str = "#2e6f40",
    line_color: str = "#ffffff",
    figsize: tuple[float, float] = (12.0, 6.0),
    use_sportypy: bool = False,
) -> tuple[Figure, Axes]:
    """Create a 120x53.3-yard NFL field in Next Gen Stats coordinates (0..120, 0..53.3).

    When ``use_sportypy=True`` and ``sportypy`` is installed, delegates the base
    surface rendering to ``sportypy.surfaces.football.NFLField``; otherwise draws
    a clean, dependency-free matplotlib field.
    """
    fig, ax = plt.subplots(figsize=figsize)
    fig.patch.set_facecolor(turf_color)
    ax.set_facecolor(turf_color)

    if use_sportypy:
        try:
            from sportypy.surfaces.football import NFLField

            NFLField().draw(ax=ax, display_range="full")
            add_nfl_field_logos(
                ax,
                home_team=home_team,
                away_team=away_team,
                midfield_logo=midfield_logo,
            )
            return fig, ax
        except ImportError:
            pass

    # Base turf (0..120 yards including 10-yard end zones, 0..53.3 yards wide)
    ax.add_patch(
        mpatches.Rectangle(
            (0, 0),
            120,
            53.3,
            facecolor=turf_color,
            edgecolor=line_color,
            linewidth=2.0,
            zorder=0,
        )
    )

    home_color, away_color = "#1e3a5f", "#334155"
    if home_team and away_team:
        home_color, away_color = resolve_matchup_colors(
            home_team, away_team, background=turf_color
        )
    elif home_team:
        home_color = get_team_registry().color(home_team, "primary")
    elif away_team:
        away_color = get_team_registry().color(away_team, "primary")

    # End zones
    ax.add_patch(
        mpatches.Rectangle(
            (0, 0),
            10,
            53.3,
            facecolor=home_color,
            alpha=0.85,
            edgecolor=line_color,
            linewidth=1.8,
            zorder=1,
        )
    )
    ax.add_patch(
        mpatches.Rectangle(
            (110, 0),
            10,
            53.3,
            facecolor=away_color,
            alpha=0.85,
            edgecolor=line_color,
            linewidth=1.8,
            zorder=1,
        )
    )

    # Yard lines every 5 yards
    for yd in range(10, 111, 5):
        lw = 1.6 if yd % 10 == 0 else 0.9
        ax.plot(
            [yd, yd], [0, 53.3], color=line_color, linewidth=lw, alpha=0.85, zorder=2
        )

    # Hash marks
    for yd in range(11, 110):
        if yd % 5 == 0:
            continue
        for hy in (0.4, 23.1, 30.0, 52.3):
            ax.plot(
                [yd, yd],
                [hy, hy + 0.6],
                color=line_color,
                linewidth=0.7,
                alpha=0.65,
                zorder=2,
            )

    # Yard numbers
    if show_yard_numbers:
        for yd in range(20, 101, 10):
            num = str(yd - 10 if yd <= 60 else 110 - yd)
            ax.text(
                yd,
                6.5,
                num,
                color=line_color,
                fontsize=14,
                fontweight="bold",
                ha="center",
                va="center",
                alpha=0.75,
                zorder=2,
            )
            ax.text(
                yd,
                46.8,
                num,
                color=line_color,
                fontsize=14,
                fontweight="bold",
                ha="center",
                va="center",
                rotation=180,
                alpha=0.75,
                zorder=2,
            )

    # End-zone text labels
    registry = get_team_registry()
    if home_team:
        h_info = registry.get(home_team)
        ax.text(
            5,
            26.65,
            h_info.nickname.upper(),
            color=contrast_text_color(home_color),
            fontsize=18,
            fontweight="bold",
            rotation=90,
            ha="center",
            va="center",
            alpha=0.9,
            zorder=3,
        )
    if away_team:
        a_info = registry.get(away_team)
        ax.text(
            115,
            26.65,
            a_info.nickname.upper(),
            color=contrast_text_color(away_color),
            fontsize=18,
            fontweight="bold",
            rotation=270,
            ha="center",
            va="center",
            alpha=0.9,
            zorder=3,
        )

    ax.set_xlim(0, 120)
    ax.set_ylim(0, 53.3)
    ax.set_aspect("equal")
    ax.axis("off")

    add_nfl_field_logos(
        ax,
        home_team=home_team,
        away_team=away_team,
        midfield_logo=midfield_logo,
    )
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    return fig, ax


def add_nfl_field_logos(
    ax: Axes,
    *,
    home_team: str | None = None,
    away_team: str | None = None,
    midfield_logo: str = "home",
    midfield_xy: tuple[float, float] = (60.0, 26.65),
    midfield_size_inches: float = 1.15,
    midfield_alpha: float = 0.85,
) -> None:
    """Overlay a midfield team/NFL logo onto an existing football field axes."""
    target: str | None = None
    if midfield_logo == "home":
        target = home_team
    elif midfield_logo == "away":
        target = away_team
    elif midfield_logo and midfield_logo.lower() != "none":
        target = midfield_logo

    if target:
        add_nfl_logo(
            ax,
            target,
            midfield_xy[0],
            midfield_xy[1],
            size_inches=midfield_size_inches,
            alpha=midfield_alpha,
            zorder=3,
        )
