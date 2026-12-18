"""Tests for wave-2 features: repulsion, clash resolver, GT player/bars, recipes, accessor, lazy mpl."""

from __future__ import annotations

import builtins
import importlib
import sys
import types
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import polars as pl
import pytest
from matplotlib.animation import FuncAnimation
from PIL import Image

import nflplotpy as nflplot
from nflplotpy.charts import (
    create_nfl_field,
    plot_epa_scatter,
    plot_season_progression,
    plot_team_bump_chart,
    plot_team_lollipop,
    plot_win_probability,
)
from nflplotpy.core.accessor import register_accessors
from nflplotpy.core.layout import repel_positions
from nflplotpy.core.registry import TeamRegistry
from nflplotpy.core.transforms import (
    ImageTransform,
    color_distance,
    resolve_matchup_colors,
)
from nflplotpy.matplotlib.artists import add_nfl_logos
from nflplotpy.pandas.styling import NFLTableStyler
from nflplotpy.tables import (
    fmt_nfl_player,
    fmt_pct_bar,
    render_player_cell_html,
)


def _img(size=(60, 60), color=(200, 40, 40, 255)) -> Image.Image:
    return Image.new("RGBA", size, color)


# ---------------------------------------------------------------------------
# Collision avoidance & color-clash resolution
# ---------------------------------------------------------------------------


class TestLayoutAndColors:
    def test_repel_separates_exact_overlaps(self):
        x = np.array([0.0, 0.0, 0.0])
        y = np.array([0.0, 0.0, 0.0])
        nx, ny = repel_positions(x, y, radius_x=0.1, radius_y=0.1, padding=0.0)
        assert not (np.allclose(nx, 0.0) and np.allclose(ny, 0.0))
        # No pair should still be overlapping
        for i in range(3):
            for j in range(i + 1, 3):
                assert abs(nx[i] - nx[j]) >= 0.19 or abs(ny[i] - ny[j]) >= 0.19

    def test_repel_respects_bounds_and_inverted_bounds(self):
        nx, ny = repel_positions(
            [0.5, 0.5], [0.5, 0.5], radius_x=0.2, radius_y=0.2, bounds=(0.0, 1.0, 1.0, 0.0)
        )
        assert np.all((nx >= 0.0) & (nx <= 1.0))
        assert np.all((ny >= 0.0) & (ny <= 1.0))

    def test_add_nfl_logos_with_repel_draws_leader_lines(self):
        fig, ax = plt.subplots(figsize=(6, 6))
        ax.set_xlim(-1, 1)
        ax.set_ylim(-1, 1)
        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_img()):
            boxes = add_nfl_logos(
                ax,
                ["KC", "BUF", "SF"],
                [0.0, 0.0, 0.0],
                [0.0, 0.0, 0.0],
                size_inches=0.6,
                repel=True,
                leader_lines=True,
            )
            assert len(boxes) == 3
            assert len(ax.lines) >= 1  # displaced logos get leader lines
        plt.close(fig)

    def test_resolve_matchup_colors_avoids_clash(self):
        reg = TeamRegistry(source="offline")
        kc_primary = reg.color("KC", "primary")
        sf_primary = reg.color("SF", "primary")
        raw_dist = color_distance(kc_primary, sf_primary)
        c_kc, c_sf = resolve_matchup_colors("KC", "SF", background="#ffffff")
        assert c_kc == kc_primary
        # KC vs SF share red primaries; SF should shift away from KC's red
        assert c_sf != sf_primary
        assert color_distance(c_kc, c_sf) > raw_dist


# ---------------------------------------------------------------------------
# Great Tables enhancements (row-level fmt stub)
# ---------------------------------------------------------------------------


class _RowAwareFakeGT:
    def __init__(self, df: pd.DataFrame):
        self._tbl_data = df.copy()
        self.cells: dict[tuple[str, int], str] = {}

    def fmt(self, fn, columns, rows=None):
        cols = [columns] if isinstance(columns, str) else list(columns)
        indices = list(range(len(self._tbl_data))) if rows is None else list(rows)
        for col in cols:
            for idx in indices:
                self.cells[(col, idx)] = fn(self._tbl_data[col].iloc[idx])
        return self


class TestGreatTablesEnhancements:
    def test_render_player_cell_html(self):
        snippet = render_player_cell_html(
            "Patrick Mahomes",
            player_id="3139477",
            team="KC",
            position="QB",
            dark_mode=True,
        )
        assert "Patrick Mahomes" in snippet
        assert "KC · QB" in snippet
        assert "3139477.png" in snippet

    def test_fmt_nfl_player_and_team_colored_pct_bar(self):
        fake_mod = types.SimpleNamespace(GT=_RowAwareFakeGT, html=lambda s: s)
        df = pd.DataFrame(
            {
                "player": ["Patrick Mahomes", "Josh Allen"],
                "espn_id": ["3139477", "3918298"],
                "team": ["KC", "BUF"],
                "pos": ["QB", "QB"],
                "win_pct": [0.85, 0.78],
            }
        )
        with patch.dict(sys.modules, {"great_tables": fake_mod}):
            gt = _RowAwareFakeGT(df)
            gt = fmt_nfl_player(
                gt,
                "player",
                player_id_column="espn_id",
                team_column="team",
                position_column="pos",
            )
            gt = fmt_pct_bar(gt, "win_pct", team_column="team")
            assert "KC · QB" in gt.cells[("player", 0)]
            assert "BUF · QB" in gt.cells[("player", 1)]
            # KC and BUF bars get distinct team colors
            assert gt.cells[("win_pct", 0)] != gt.cells[("win_pct", 1)]
            reg = TeamRegistry(source="offline")
            assert reg.color("KC", "primary").lower() in gt.cells[("win_pct", 0)].lower()
            assert reg.color("BUF", "primary").lower() in gt.cells[("win_pct", 1)].lower()


# ---------------------------------------------------------------------------
# New chart recipes, animations, and field canvas
# ---------------------------------------------------------------------------


class TestNewRecipesAndAnimations:
    def test_epa_scatter_with_repel(self):
        df = pl.DataFrame(
            {"team": ["KC", "BUF", "SF"], "off_epa": [0.1, 0.1, 0.1], "def_epa": [0.0, 0.0, 0.0]}
        )
        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_img()):
            fig, _ = plot_epa_scatter(df, repel=True, title="Repelled")
            assert isinstance(fig, plt.Figure)
            plt.close(fig)

    def test_bump_chart(self):
        df = pl.DataFrame(
            {
                "team": ["KC", "KC", "KC", "BUF", "BUF", "BUF"],
                "week": [1, 2, 3, 1, 2, 3],
                "rank": [1, 2, 1, 3, 1, 2],
            }
        )
        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_img()):
            fig, ax = plot_team_bump_chart(df, highlight=["KC"], title="Power Ranks")
            assert ax.yaxis_inverted()
            plt.close(fig)

    def test_lollipop_horizontal_and_vertical(self):
        df = pl.DataFrame({"team": ["KC", "BUF", "SF"], "epa": [0.15, 0.12, -0.05]})
        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_img()):
            fig_h, _ = plot_team_lollipop(df, "epa", orientation="horizontal", show_values=True)
            plt.close(fig_h)
            fig_v, _ = plot_team_lollipop(df, "epa", orientation="vertical", dark_mode=True)
            plt.close(fig_v)

    def test_win_probability(self):
        df = pl.DataFrame(
            {
                "play_number": [1, 2, 3, 4],
                "home_wp": [0.5, 0.65, 0.42, 0.88],
                "scoring_team": [None, "KC", "SF", "KC"],
            }
        )
        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_img()):
            fig, _ = plot_win_probability(
                df, home_team="KC", away_team="SF", scoring_team_col="scoring_team", dark_mode=True
            )
            assert isinstance(fig, plt.Figure)
            plt.close(fig)

    def test_season_progression_plotly_and_matplotlib(self):
        df = pl.DataFrame(
            {
                "team": ["KC", "KC", "BUF", "BUF"],
                "week": [1, 2, 1, 2],
                "off_epa": [0.1, 0.18, 0.12, 0.14],
                "def_epa": [-0.05, -0.08, -0.02, -0.06],
            }
        )
        pfig = plot_season_progression(df, backend="plotly", title="Progression")
        assert isinstance(pfig, go.Figure)
        assert len(pfig.frames) == 2

        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_img()):
            mfig, anim = plot_season_progression(df, backend="matplotlib", dark_mode=True)
            assert isinstance(mfig, plt.Figure)
            assert isinstance(anim, FuncAnimation)
            plt.close(mfig)

    def test_create_nfl_field(self):
        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_img()):
            fig, ax = create_nfl_field(home_team="KC", away_team="SF")
            assert ax.get_xlim() == (0.0, 120.0)
            assert ax.get_ylim() == pytest.approx((0.0, 53.3))
            plt.close(fig)


# ---------------------------------------------------------------------------
# Notebook ergonomics: _repr_html_, df.nflplot accessor, lazy matplotlib
# ---------------------------------------------------------------------------


class TestNotebookErgonomics:
    def test_repr_html_methods(self):
        reg = TeamRegistry(source="offline")
        assert "Kansas City Chiefs" in reg.get("KC")._repr_html_()
        assert "TeamRegistry" in reg._repr_html_()
        assert "grayscale" in ImageTransform(grayscale=True)._repr_html_()
        assert "identity" in ImageTransform()._repr_html_()
        styler = NFLTableStyler(pd.DataFrame({"team": ["KC"], "val": [1]}))
        assert "<table" in styler._repr_html_()

    def test_dataframe_accessors_pandas_and_polars(self):
        register_accessors()
        pdf = pd.DataFrame({"team": ["JAC", "LAR"], "off_epa": [0.1, 0.2], "def_epa": [0.0, -0.1]})
        pldf = pl.DataFrame({"team": ["JAC", "LAR"], "off_epa": [0.1, 0.2], "def_epa": [0.0, -0.1]})

        assert pdf.nflplot.clean_teams()["team"].tolist() == ["JAX", "LA"]
        assert pldf.nflplot.clean_teams()["team"].to_list() == ["JAX", "LA"]

        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_img()):
            fig, _ = pldf.nflplot.epa_scatter()
            assert isinstance(fig, plt.Figure)
            plt.close(fig)

    def test_core_modules_import_without_matplotlib(self):
        real_import = builtins.__import__

        def block_mpl(name, *args, **kwargs):
            if name == "matplotlib" or name.startswith("matplotlib."):
                raise ImportError("matplotlib blocked")
            return real_import(name, *args, **kwargs)

        with patch.object(builtins, "__import__", side_effect=block_mpl):
            colors_mod = importlib.reload(importlib.import_module("nflplotpy.core.colors"))
            grad = colors_mod.NFLColorPalette().create_gradient("KC", "BUF", n_colors=3)
            assert len(grad) == 3
            assert all(c.startswith("#") for c in grad)
            importlib.reload(importlib.import_module("nflplotpy.core.plotting"))
            importlib.reload(importlib.import_module("nflplotpy.core.layout"))

    def test_new_top_level_exports(self):
        for name in (
            "repel_positions",
            "color_distance",
            "resolve_matchup_colors",
            "plot_team_bump_chart",
            "plot_team_lollipop",
            "plot_win_probability",
            "plot_season_progression",
            "create_nfl_field",
            "add_nfl_field_logos",
            "register_accessors",
            "NFLPlotAccessor",
        ):
            assert hasattr(nflplot, name), f"Missing export: {name}"
