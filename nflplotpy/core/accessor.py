"""DataFrame accessors (``df.nflplot``) for pandas and Polars DataFrames."""

from __future__ import annotations

import warnings
from typing import Any


class NFLPlotAccessor:
    """Fluent plotting and cleaning accessor attached as ``df.nflplot``."""

    def __init__(self, df: Any) -> None:
        self._df = df

    def clean_teams(self, team_column: str = "team") -> Any:
        """Normalize team abbreviations, returning the same DataFrame type."""
        from nflplotpy.core.utils import clean_team_abbreviations

        return clean_team_abbreviations(self._df, team_column=team_column)

    def epa_scatter(self, **kwargs: Any) -> Any:
        """Delegate to :func:`nflplotpy.charts.plot_epa_scatter`."""
        from nflplotpy.charts.recipes import plot_epa_scatter

        return plot_epa_scatter(self._df, **kwargs)

    def team_tiers(self, **kwargs: Any) -> Any:
        """Delegate to :func:`nflplotpy.charts.plot_team_tiers`."""
        from nflplotpy.charts.recipes import plot_team_tiers

        return plot_team_tiers(self._df, **kwargs)

    def team_dumbbell(self, start_col: str, end_col: str, **kwargs: Any) -> Any:
        """Delegate to :func:`nflplotpy.charts.plot_team_dumbbell`."""
        from nflplotpy.charts.recipes import plot_team_dumbbell

        return plot_team_dumbbell(self._df, start_col, end_col, **kwargs)

    def team_lollipop(self, value_col: str, **kwargs: Any) -> Any:
        """Delegate to :func:`nflplotpy.charts.plot_team_lollipop`."""
        from nflplotpy.charts.advanced import plot_team_lollipop

        return plot_team_lollipop(self._df, value_col, **kwargs)

    def team_bump_chart(self, **kwargs: Any) -> Any:
        """Delegate to :func:`nflplotpy.charts.plot_team_bump_chart`."""
        from nflplotpy.charts.advanced import plot_team_bump_chart

        return plot_team_bump_chart(self._df, **kwargs)

    def season_progression(self, **kwargs: Any) -> Any:
        """Delegate to :func:`nflplotpy.charts.plot_season_progression`."""
        from nflplotpy.charts.animations import plot_season_progression

        return plot_season_progression(self._df, **kwargs)

    def win_probability(self, *, home_team: str, away_team: str, **kwargs: Any) -> Any:
        """Delegate to :func:`nflplotpy.charts.plot_win_probability`."""
        from nflplotpy.charts.advanced import plot_win_probability

        return plot_win_probability(
            self._df, home_team=home_team, away_team=away_team, **kwargs
        )


def register_accessors() -> None:
    """Idempotently register the ``.nflplot`` accessor on pandas and Polars."""
    try:
        import pandas as pd

        if not hasattr(pd.DataFrame, "nflplot"):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pd.api.extensions.register_dataframe_accessor("nflplot")(
                    NFLPlotAccessor
                )
    except Exception:
        pass

    try:
        import polars as pl

        if not hasattr(pl.DataFrame, "nflplot"):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pl.api.register_dataframe_namespace("nflplot")(NFLPlotAccessor)
    except Exception:
        pass
