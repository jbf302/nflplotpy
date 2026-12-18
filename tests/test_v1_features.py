"""Tests for v1.0 features: registry, AssetStore, narwhals, transforms, Plotly, tables, recipes."""

from __future__ import annotations

import builtins
import math
import os
import sys
import time
import types
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from PIL import Image

go = pytest.importorskip("plotly.graph_objects")
pl = pytest.importorskip("polars")

import nflplotpy as nflplot
from nflplotpy.charts import (
    plot_epa_scatter,
    plot_team_dumbbell,
    plot_team_tiers,
)
from nflplotpy.core.assets import AssetStore
from nflplotpy.core.dataframes import (
    column_to_list,
    is_dataframe_like,
    replace_column_values,
    to_pandas,
)
from nflplotpy.core.registry import PlayerResolver, TeamRegistry
from nflplotpy.core.transforms import (
    ImageTransform,
    apply_transform,
    compute_offset_zoom,
    compute_perceptual_size,
    contrast_ratio,
    contrast_text_color,
    create_headshot_silhouette,
    create_spotlight_transforms,
    resolve_dark_mode_color,
)
from nflplotpy.core.utils import clean_team_abbreviations
from nflplotpy.matplotlib.artists import add_nfl_headshot, add_nfl_logo, add_nfl_logos
from nflplotpy.plotly.traces import (
    _DATA_URI_CACHE,
    add_nfl_logo_trace,
    add_nfl_logos_trace,
)
from nflplotpy.tables import (
    cols_label_nfl,
    fmt_nfl_headshot,
    fmt_nfl_logo,
    fmt_nfl_wordmark,
    fmt_pct_bar,
    render_headshot_html,
    render_logo_html,
    render_pct_bar_html,
    render_wordmark_html,
    save_nfl_table,
    style_nfl_table,
)


def _make_img(size: tuple[int, int] = (100, 100), color=(220, 40, 40, 255)) -> Image.Image:
    return Image.new("RGBA", size, color)


# ---------------------------------------------------------------------------
# Step 1: TeamRegistry, PlayerResolver, AssetStore, narwhals
# ---------------------------------------------------------------------------


class TestRegistryAndResolver:
    def test_offline_registry_basics(self):
        reg = TeamRegistry(source="offline")
        assert len(reg.all_teams()) == 32
        assert reg.loaded_from == "offline"
        assert "JAX" in reg.all_teams()
        assert "LA" in reg.all_teams()
        assert "JAC" in reg.all_teams(style="nflplotpy")
        assert "LAR" in reg.all_teams(style="nflplotpy")

    def test_normalize_aliases_and_names(self):
        reg = TeamRegistry(source="offline")
        assert reg.normalize("kc") == "KC"
        assert reg.normalize("JAC") == "JAX"
        assert reg.normalize("LAR") == "LA"
        assert reg.normalize("OAK") == "LV"
        assert reg.normalize("SD") == "LAC"
        assert reg.normalize("Chiefs") == "KC"
        assert reg.normalize("Kansas City Chiefs") == "KC"
        assert reg.normalize("San Diego Chargers") == "LAC"
        assert reg.normalize("AFC") == "AFC"
        with pytest.raises(ValueError, match="Invalid team identifier"):
            reg.normalize("NOTATEAM")

    def test_conferences_and_divisions(self):
        reg = TeamRegistry(source="offline")
        assert len(reg.by_conference("AFC")) == 16
        assert len(reg.by_conference("NFC")) == 16
        assert set(reg.by_division("AFC West")) == {"DEN", "KC", "LAC", "LV"}

    def test_nflreadpy_source_and_fallback(self):
        fake_teams = pl.DataFrame(
            {
                "team_abbr": ["KC", "LA"],
                "team_name": ["Kansas City Chiefs", "Los Angeles Rams"],
                "team_nick": ["Chiefs", "Rams"],
                "team_conf": ["AFC", "NFC"],
                "team_division": ["AFC West", "NFC West"],
                "team_color": ["#e31837", "#003594"],
                "team_color2": ["#ffb612", "#ffd100"],
                "team_logo_espn": [
                    "https://example.com/kc.png",
                    "https://example.com/lar.png",
                ],
                "team_wordmark": [
                    "https://example.com/kc_wm.png",
                    "https://example.com/lar_wm.png",
                ],
            }
        )
        fake_mod = types.SimpleNamespace(load_teams=lambda: fake_teams)
        with patch.dict(sys.modules, {"nflreadpy": fake_mod}):
            reg = TeamRegistry(source="auto")
            assert reg.loaded_from == "nflreadpy"
            assert reg.logo_url("KC") == "https://example.com/kc.png"
            assert reg.logo_url("LAR") == "https://example.com/lar.png"

        def _boom():
            raise ConnectionError("offline")

        broken_mod = types.SimpleNamespace(load_teams=_boom)
        with patch.dict(sys.modules, {"nflreadpy": broken_mod}):
            with pytest.warns(UserWarning, match="offline"):
                reg_auto = TeamRegistry(source="auto")
                assert reg_auto.loaded_from == "offline"
            with pytest.raises(RuntimeError, match="Failed to load teams"):
                TeamRegistry(source="nflreadpy").all_teams()

    def test_player_resolver_espn_url_and_mocked_players(self):
        resolver = PlayerResolver()
        assert resolver.headshot_url("https://example.com/p.png") == "https://example.com/p.png"
        assert "3139477.png" in (resolver.headshot_url("3139477") or "")

        fake_players = pl.DataFrame(
            {
                "gsis_id": ["00-0033873"],
                "espn_id": ["3139477"],
                "display_name": ["Patrick Mahomes"],
                "latest_team": ["KC"],
                "headshot": ["https://example.com/mahomes.png"],
            }
        )
        fake_mod = types.SimpleNamespace(load_players=lambda: fake_players)
        with patch.dict(sys.modules, {"nflreadpy": fake_mod}):
            res2 = PlayerResolver()
            assert res2.headshot_url("00-0033873") == "https://example.com/mahomes.png"
            assert res2.headshot_url("Patrick Mahomes") == "https://example.com/mahomes.png"


class TestAssetStore:
    def test_memory_lru_and_ttl(self, tmp_path):
        store = AssetStore(cache_dir=tmp_path, max_memory_items=2, cache_ttl_seconds=60)
        kc_img = _make_img((80, 80), (200, 0, 0, 255))

        calls = 0

        def fake_download(url, cache_path, timeout=None):
            nonlocal calls
            calls += 1
            kc_img.save(cache_path)
            return kc_img.copy()

        with patch.object(store, "_download_image", side_effect=fake_download):
            img1 = store.get_logo("KC")
            img2 = store.get_logo("KC")  # memory cache hit
            assert calls == 1
            assert img1 is not img2  # returns copy

            store.get_logo("BUF")
            store.get_logo("SF")  # evicts KC from memory LRU (size 2)
            assert store.get_cache_info()["memory_items"] == 2

            # Expire disk file for KC
            kc_path = store.logos_dir / "KC_logo.png"
            old = time.time() - 120
            os.utime(kc_path, (old, old))
            store.get_logo("KC")
            assert calls == 4

    def test_prefetch_logos_and_clear(self, tmp_path):
        store = AssetStore(cache_dir=tmp_path)
        with patch.object(store, "get_logo", return_value=_make_img()) as mock_get:
            res = store.prefetch_logos(["KC", "BUF", "KC", "SF"], max_workers=3)
            assert set(res.keys()) == {"KC", "BUF", "SF"}
            assert all(isinstance(v, Image.Image) for v in res.values())
            assert mock_get.call_count == 3

        store.clear_cache("logos")
        assert store.get_cache_info()["memory_items"] == 0

    def test_headshot_silhouette_fallback(self, tmp_path):
        store = AssetStore(cache_dir=tmp_path)
        with patch(
            "nflplotpy.core.registry.PlayerResolver.headshot_url", return_value=None
        ):
            img = store.get_headshot("unknown-player-xyz")
            assert img.mode == "RGBA"
            assert img.size == (200, 200)


class TestNarwhalsInterop:
    def test_dataframe_helpers_pandas_and_polars(self):
        pdf = pd.DataFrame({"team": ["JAC", "LAR", "KC"], "val": [1, 2, 3]})
        pldf = pl.DataFrame({"team": ["JAC", "LAR", "KC"], "val": [1, 2, 3]})

        assert is_dataframe_like(pdf)
        assert is_dataframe_like(pldf)
        assert not is_dataframe_like({"a": [1]})

        assert column_to_list(pldf, "team") == ["JAC", "LAR", "KC"]
        assert isinstance(to_pandas(pldf), pd.DataFrame)

        pl_clean = clean_team_abbreviations(pldf, "team")
        assert isinstance(pl_clean, pl.DataFrame)
        assert pl_clean["team"].to_list() == ["JAX", "LA", "KC"]

        pd_clean = clean_team_abbreviations(pdf, "team")
        assert isinstance(pd_clean, pd.DataFrame)
        assert pd_clean["team"].tolist() == ["JAX", "LA", "KC"]

        replaced = replace_column_values(pldf, "val", [10, 20, 30])
        assert isinstance(replaced, pl.DataFrame)
        assert replaced["val"].to_list() == [10, 20, 30]


# ---------------------------------------------------------------------------
# Step 2: ImageTransform, perceptual sizing, matplotlib & Plotly
# ---------------------------------------------------------------------------


class TestTransformsAndSizing:
    def test_apply_transform_variants(self):
        base = _make_img((100, 60), (200, 50, 20, 255))
        assert ImageTransform().is_identity()

        gray = apply_transform(base, ImageTransform(grayscale=True, alpha=0.5))
        r, g, b, a = gray.getpixel((50, 30))
        assert r == g == b
        assert 120 <= a <= 135

        tinted = apply_transform(base, ImageTransform(tint="#0000ff", tint_strength=1.0))
        assert tinted.getpixel((50, 30))[:3] == (0, 0, 255)

        circled = apply_transform(
            base, ImageTransform(circle_crop=True, border_color="#ffb612", border_width=4)
        )
        assert circled.size == (68, 68)
        assert circled.getpixel((0, 0))[3] == 0  # transparent corner

        badged = apply_transform(base, ImageTransform(badge=_make_img((20, 20), (0, 255, 0, 255))))
        assert badged.size == base.size

        # Trim transparent border
        padded = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
        padded.paste(_make_img((20, 20)), (40, 40))
        trimmed = apply_transform(padded, ImageTransform(trim_transparent=True))
        assert trimmed.size == (20, 20)

    def test_perceptual_sizing_and_zoom(self):
        w1, h1 = compute_perceptual_size(100, 100, 50, mode="equal_area")
        w2, h2 = compute_perceptual_size(200, 50, 50, mode="equal_area")
        assert math.isclose(math.sqrt(w1 * h1), 50, abs_tol=1.5)
        assert math.isclose(math.sqrt(w2 * h2), 50, abs_tol=1.5)

        assert compute_perceptual_size(200, 100, 50, mode="width") == (50, 25)
        assert compute_perceptual_size(200, 100, 50, mode="height") == (100, 50)
        assert compute_perceptual_size(200, 100, 50, mode="max_dim") == (50, 25)

        z1 = compute_offset_zoom(_make_img((100, 100)), 100.0, 0.5, mode="equal_area")
        z2 = compute_offset_zoom(_make_img((400, 100)), 100.0, 0.5, mode="equal_area")
        assert math.isclose(z1, 0.36)
        assert math.isclose(z2, 0.18)

    def test_contrast_and_dark_mode_colors(self):
        assert contrast_ratio("#000000", "#ffffff") == pytest.approx(21.0)
        assert contrast_text_color("#000000") == "#ffffff"
        assert contrast_text_color("#ffffff") == "#111827"
        lv_dark = resolve_dark_mode_color("LV", background="#0f172a")
        assert contrast_ratio(lv_dark, "#0f172a") >= 3.0

    def test_spotlight_transforms(self):
        spot = create_spotlight_transforms(["KC", "BUF", "SF"], highlight=["kc"])
        kc_tf, kc_z = spot["KC"]
        buf_tf, buf_z = spot["BUF"]
        assert kc_tf.is_identity()
        assert buf_tf.grayscale is True
        assert buf_tf.alpha == 0.25
        assert kc_z > buf_z

    def test_silhouette_creation(self):
        sil = create_headshot_silhouette(120)
        assert sil.size == (120, 120)
        assert sil.mode == "RGBA"


class TestMatplotlibAndPlotlyUpgrades:
    def test_matplotlib_perceptual_sizing_and_highlight(self):
        fig, ax = plt.subplots()
        with patch(
            "nflplotpy.matplotlib.artists.get_team_logo",
            side_effect=lambda t: _make_img((200, 100) if t == "KC" else (100, 100)),
        ):
            ab = add_nfl_logo(ax, "KC", 0.5, 0.5, size_inches=0.5, image_transform=ImageTransform(grayscale=True))
            assert ab is not None

            boxes = add_nfl_logos(
                ax,
                ["KC", "BUF"],
                [0.1, 0.9],
                [0.2, 0.8],
                size_inches=0.5,
                highlight=["BUF"],
            )
            assert len(boxes) == 2
            assert boxes[1].zorder > boxes[0].zorder
        plt.close(fig)

    def test_matplotlib_headshot_transform(self):
        fig, ax = plt.subplots()
        with patch(
            "nflplotpy.core.assets.NFLAssetManager.get_headshot",
            return_value=_make_img((100, 100)),
        ):
            ab = add_nfl_headshot(
                ax,
                "3139477",
                0.5,
                0.5,
                size_inches=0.5,
                image_transform=ImageTransform(circle_crop=True),
            )
            assert ab is not None
        plt.close(fig)

    def test_plotly_url_mode_base64_cache_and_hover(self):
        _DATA_URI_CACHE.clear()
        fig = go.Figure()
        add_nfl_logos_trace(
            fig,
            ["KC", "BUF"],
            [0.1, 0.2],
            [-0.1, -0.05],
            size=0.05,
            source_mode="url",
            hover_texts=["Chiefs", "Bills"],
        )
        assert len(fig.layout.images) == 2
        assert fig.layout.images[0].source.startswith("http")
        assert len(fig.data) == 1
        assert list(fig.data[0].text) == ["Chiefs", "Bills"]

        fig2 = go.Figure()
        with patch("nflplotpy.plotly.traces.get_team_logo", return_value=_make_img((40, 40))):
            add_nfl_logo_trace(fig2, "KC", 0.0, 0.0, source_mode="base64", hover_text="KC")
            add_nfl_logo_trace(fig2, "KC", 1.0, 1.0, source_mode="base64")
            assert len(fig2.layout.images) == 2
            assert fig2.layout.images[0].source.startswith("data:image/png;base64,")
            assert fig2.layout.images[0].source == fig2.layout.images[1].source
            assert len(fig2.data) == 1


# ---------------------------------------------------------------------------
# Step 3: Great Tables integration
# ---------------------------------------------------------------------------


class _FakeGT:
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.formatted: dict[str, list[str]] = {}
        self.labels: dict[str, object] = {}
        self.header = None
        self.source_notes: list[str] = []
        self.options: dict[str, object] = {}
        self.saved_args = None

    def fmt(self, fn, columns):
        cols = [columns] if isinstance(columns, str) else list(columns)
        for col in cols:
            self.formatted[col] = [fn(v) for v in self.df[col].tolist()]
        return self

    def cols_label(self, **kwargs):
        self.labels.update(kwargs)
        return self

    def tab_header(self, title=None, subtitle=None):
        self.header = (title, subtitle)
        return self

    def tab_source_note(self, note):
        self.source_notes.append(note)
        return self

    def tab_options(self, **kwargs):
        self.options.update(kwargs)
        return self

    def as_raw_html(self, make_page=False):
        return f"<html><body>{self.header}</body></html>" if make_page else "<table></table>"

    def save(self, path, scale=1.0, **kwargs):
        self.saved_args = (path, scale, kwargs)
        with open(path, "wb") as fh:
            fh.write(b"PNG")


class TestGreatTablesIntegration:
    def test_html_renderers(self):
        logo_html = render_logo_html("KC", height=30, show_text=True)
        assert "<img " in logo_html and "height:30px" in logo_html and "KC" in logo_html

        wm_html = render_wordmark_html("BUF", height=20)
        assert "<img " in wm_html

        hs_html = render_headshot_html("3139477", height=40, circle_crop=True, border_color="#e31837")
        assert "border-radius:50%" in hs_html and "#e31837" in hs_html

        bar_html = render_pct_bar_html(0.75, color="#013369")
        assert "75.0%" in bar_html and "width:75.0%" in bar_html
        assert render_pct_bar_html(None) == ""
        assert render_pct_bar_html(float("nan")) == ""
        assert "100.0%" in render_pct_bar_html(1.5)  # clamped width

    def test_missing_dependency_error(self):
        real_import = builtins.__import__

        def fake_import(name, *args, **kwargs):
            if name == "great_tables":
                raise ImportError("no great_tables")
            return real_import(name, *args, **kwargs)

        with patch.object(builtins, "__import__", side_effect=fake_import):
            with pytest.raises(ImportError, match="nflplotpy\\[tables\\]"):
                fmt_nfl_logo(object(), "team")

    def test_gt_wrappers_and_save(self, tmp_path):
        fake_mod = types.SimpleNamespace(GT=_FakeGT, html=lambda s: f"HTML({s})")
        df = pd.DataFrame({"team": ["KC", "BUF"], "player": ["3139477", "3918298"], "win_pct": [0.8, 0.7]})
        with patch.dict(sys.modules, {"great_tables": fake_mod}):
            gt = _FakeGT(df)
            gt = fmt_nfl_logo(gt, "team")
            gt = fmt_nfl_wordmark(gt, "team")
            gt = fmt_nfl_headshot(gt, "player")
            gt = fmt_pct_bar(gt, "win_pct")
            gt = cols_label_nfl(gt, {"team": "KC"}, asset_type="logo")
            gt = style_nfl_table(gt, title="2026 Ranks", subtitle="Week 15", dark_mode=True)

            assert len(gt.formatted["win_pct"]) == 2
            assert str(gt.labels["team"]).startswith("HTML(<img ")
            assert gt.options["table_background_color"] == "#0f172a"
            assert "Data: nflreadpy" in gt.source_notes

            html_path = save_nfl_table(gt, tmp_path / "out.html")
            assert html_path.exists()
            png_path = save_nfl_table(gt, tmp_path / "out.png", scale=2.0)
            assert png_path.exists()
            assert gt.saved_args[1] == 2.0


# ---------------------------------------------------------------------------
# Step 4: Flagship chart recipes
# ---------------------------------------------------------------------------


class TestChartRecipes:
    def test_plot_team_tiers_dict_and_polars(self):
        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_make_img((60, 60))):
            fig, ax = plot_team_tiers(
                {"Tier 1": ["KC", "BUF"], "Tier 2": ["SF", "DET"]},
                title="2026 Tiers",
                subtitle="Through Week 15",
                author="@joel",
                dark_mode=True,
                highlight=["KC"],
            )
            assert isinstance(fig, plt.Figure)
            assert len(ax.patches) == 2
            plt.close(fig)

            pldf = pl.DataFrame(
                {"team": ["KC", "BUF", "SF"], "tier": [1, 1, 2], "epa": [0.2, 0.18, 0.1]}
            )
            fig2, _ = plot_team_tiers(pldf, value_column="epa", tier_labels={1: "Elite", 2: "Contenders"})
            assert isinstance(fig2, plt.Figure)
            plt.close(fig2)

    def test_plot_epa_scatter_matplotlib_and_plotly(self):
        pldf = pl.DataFrame(
            {
                "team": ["KC", "BUF", "SF", "DET"],
                "off_epa": [0.15, 0.18, 0.08, 0.20],
                "def_epa": [-0.08, -0.05, -0.02, -0.10],
            }
        )
        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_make_img((60, 60))):
            fig, ax = plot_epa_scatter(
                pldf,
                title="2026 Efficiency",
                subtitle="EPA/play",
                dark_mode=False,
                highlight=["DET"],
                invert_y=True,
            )
            assert ax.yaxis_inverted()
            plt.close(fig)

        with patch("nflplotpy.plotly.traces.get_team_logo", return_value=_make_img((60, 60))):
            pfig = plot_epa_scatter(
                pldf,
                title="2026 Efficiency",
                dark_mode=True,
                backend="plotly",
            )
            assert isinstance(pfig, go.Figure)
            assert len(pfig.layout.images) == 4
            assert len(pfig.data) == 1

    def test_plot_team_dumbbell(self):
        pldf = pl.DataFrame(
            {
                "team": ["KC", "BUF", "SF"],
                "early": [0.05, 0.10, -0.02],
                "late": [0.18, 0.14, 0.09],
            }
        )
        with patch("nflplotpy.matplotlib.artists.get_team_logo", return_value=_make_img((60, 60))):
            fig, ax = plot_team_dumbbell(
                pldf,
                "early",
                "late",
                start_label="Wks 1-8",
                end_label="Wks 9-15",
                title="Second-Half Surge",
                dark_mode=True,
            )
            assert isinstance(fig, plt.Figure)
            assert len(ax.get_yticklabels()) == 3
            plt.close(fig)

    def test_top_level_exports(self):
        for name in (
            "AssetStore",
            "TeamRegistry",
            "TeamInfo",
            "PlayerResolver",
            "ImageTransform",
            "apply_transform",
            "compute_perceptual_size",
            "plot_team_tiers",
            "plot_epa_scatter",
            "plot_team_dumbbell",
        ):
            assert hasattr(nflplot, name), f"Missing export: {name}"
