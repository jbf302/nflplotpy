"""High-level, publication-ready NFL chart recipes for nflplotpy."""

from .advanced import (
    plot_team_bump_chart,
    plot_team_lollipop,
    plot_win_probability,
)
from .animations import plot_season_progression
from .field import add_nfl_field_logos, create_nfl_field
from .recipes import (
    add_attribution_footer,
    apply_publication_theme,
    plot_epa_scatter,
    plot_team_dumbbell,
    plot_team_tiers,
)

__all__ = [
    "add_attribution_footer",
    "add_nfl_field_logos",
    "apply_publication_theme",
    "create_nfl_field",
    "plot_epa_scatter",
    "plot_season_progression",
    "plot_team_bump_chart",
    "plot_team_dumbbell",
    "plot_team_lollipop",
    "plot_team_tiers",
    "plot_win_probability",
]
