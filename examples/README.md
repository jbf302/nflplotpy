# nflplotpy Examples

Runnable scripts demonstrating `nflplotpy` v1.0.0 with live `nflreadpy` data (2025 historical season and 2026 current season).

## Quick Start

```bash
pip install -e ".[all]"

# Generate the complete v1.0.0 showcase gallery (add --offline to use sample data)
python examples/v1_gallery_2026.py --season 2026 --prev-season 2025
```

## Flagship Showcase: `v1_gallery_2026.py`

Writes all static PNGs, interactive Plotly HTML dashboards, and the Great Tables QB leaderboard into `examples/gallery_2026/`:

| Output | Feature Demonstrated |
|---|---|
| `epa_scatter_dark.png` | `df.nflplot.epa_scatter()` — dark mode, diagonal iso-lines, logo repulsion & leader lines |
| `epa_scatter_spotlight.png` | `highlight=[...]` — spotlight selected teams while dimming/grayscaling the field |
| `team_tiers_dark.png` | `plot_team_tiers()` — ranked team logo tier chart |
| `net_epa_lollipop.png` | `df.nflplot.team_lollipop()` — logo-tipped horizontal lollipop chart with value labels |
| `epa_dumbbell_2025_2026.png` | `plot_team_dumbbell()` — 2025 full season vs. 2026 current season net EPA shift |
| `bump_chart_2026.png` | `plot_team_bump_chart()` — weekly cumulative rank trajectory (NFC North) |
| `win_probability_2026.png` | `plot_win_probability()` — game win probability curve with clash-resolved colors & scoring logos |
| `field_kc_vs_sf.png` | `create_nfl_field()` — NFL field canvas with clash-resolved end zones and midfield logo |
| `image_transforms_showcase.png` | `ImageTransform` & `apply_transform()` — grayscale, tint, circle crop, border, corner badge |
| `epa_scatter_interactive.html` | Interactive Plotly EPA scatter (`backend="plotly"`, CDN JS) |
| `season_progression_2026.html` | `plot_season_progression()` — animated weekly Plotly scatter with trails |
| `qb_leaders_table_2026.html` / `.png` | `nflplotpy.tables` (`fmt_nfl_player`, `fmt_pct_bar`, `style_nfl_table`) with Great Tables |

## Additional Scripts

| Script | What It Covers |
|---|---|
| [`nfl_examples.py`](nfl_examples.py) | All-teams, division, and conference EPA scatter plots using `add_nfl_logos()` |
| [`nflplotpy_demo.py`](nflplotpy_demo.py) | Team colors, palettes, caching, dots vs. logos, and `plot_team_stats()` |
| [`qb_headshots_analysis.py`](qb_headshots_analysis.py) | QB efficiency scatter plot using ESPN/GSIS player headshots |
| [`team_wordmarks_matplotlib.py`](team_wordmarks_matplotlib.py) | Matplotlib bar chart with team wordmark x-axis labels |
| [`interactive_team_wordmarks.py`](interactive_team_wordmarks.py) | Multi-year animated Plotly chart with team wordmarks (`interactive_team_wordmarks.html`) |
| [`table_examples.py`](table_examples.py) | Pandas `Styler` tables with `style_with_logos()` and `create_nfl_table()` |
| [`pandas_tables_showcase.py`](pandas_tables_showcase.py) | Extended pandas `Styler` styling showcase |
| [`advanced_features_demo.py`](advanced_features_demo.py) | Color scales, reference lines, quantile/confidence bands, and `nfl_preview()` |
| [`validate_player_ids.py`](validate_player_ids.py) | Player ID discovery and GSIS ↔ ESPN mapping verification via `nflreadpy` |
