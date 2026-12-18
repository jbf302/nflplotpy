# nflplotpy

**Python NFL Visualization Package - Inspired by R's nflplotR**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/release/python-3100/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

nflplotpy is a Python visualization package for NFL data analysis, inspired by R's `nflplotR` package. Built for the NFL analytics community, it integrates with matplotlib, plotly, seaborn, and pandas to add team logos, wordmarks, colors, and player headshots to your plots and tables.

*Inspired by and building upon the amazing work of the nflverse ecosystem and nflplotR package.*

## 🚀 Quick Start

```bash
pip install git+https://github.com/jbf302/nflplotpy.git
```

```python
import nflplotpy as nflplot
import matplotlib.pyplot as plt
import pandas as pd

# Create a simple team performance scatter plot
fig, ax = plt.subplots(figsize=(12, 8))

# Add team logos at coordinates
nflplot.add_nfl_logo(ax, 'KC', x=0.5, y=0.5, width=0.1)
nflplot.add_nfl_logo(ax, 'BUF', x=0.3, y=0.7, width=0.1)

# Apply NFL theme
nflplot.apply_nfl_theme(ax, team='KC')
plt.show()
```

## 🖼️ Gallery & Examples

*All visuals below are generated directly from live 2025–2026 `nflreadpy` data (through Week 15, 2026) via [`examples/v1_gallery_2026.py`](examples/v1_gallery_2026.py).*

<table>
  <tr>
    <td align="center" width="50%">
      <strong>Team Efficiency (Dark Mode + Repulsion)</strong><br/>
      <img src="examples/gallery_2026/epa_scatter_dark.png" alt="2026 NFL Team Efficiency" />
    </td>
    <td align="center" width="50%">
      <strong>Net-EPA Team Tiers</strong><br/>
      <img src="examples/gallery_2026/team_tiers_dark.png" alt="2026 NFL Net-EPA Tiers" />
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>Weekly Rank Trajectory (Bump Chart)</strong><br/>
      <img src="examples/gallery_2026/bump_chart_2026.png" alt="2026 NFC North Rank Trajectory" />
    </td>
    <td align="center" width="50%">
      <strong>Win Probability (Clash-Resolved Colors)</strong><br/>
      <img src="examples/gallery_2026/win_probability_2026.png" alt="2026 Win Probability Chart" />
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>Great Tables QB Leaders</strong><br/>
      <img src="examples/gallery_2026/qb_leaders_table_2026.png" alt="2026 NFL QB Efficiency Leaders" />
    </td>
    <td align="center" width="50%">
      <strong>Year-over-Year Shift (2025 → 2026)</strong><br/>
      <img src="examples/gallery_2026/epa_dumbbell_2025_2026.png" alt="2025 to 2026 Net EPA Shift" />
    </td>
  </tr>
</table>

<details>
<summary><strong>More gallery visuals</strong> (Spotlight, Lollipop, Matchup Field, Image Transforms)</summary>
<br/>
<table>
  <tr>
    <td align="center" width="50%">
      <strong>Spotlight Highlighting</strong><br/>
      <img src="examples/gallery_2026/epa_scatter_spotlight.png" alt="2026 Top-4 Contenders Spotlight" />
    </td>
    <td align="center" width="50%">
      <strong>Logo-Tipped Lollipop</strong><br/>
      <img src="examples/gallery_2026/net_epa_lollipop.png" alt="2026 Net EPA per Play Lollipop" />
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <strong>Matchup Field Canvas (Clash-Resolved End Zones)</strong><br/>
      <img src="examples/gallery_2026/field_kc_vs_sf.png" alt="KC vs SF Matchup Field" width="80%" />
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <strong>ImageTransform Showcase</strong><br/>
      <img src="examples/gallery_2026/image_transforms_showcase.png" alt="ImageTransform Showcase" width="85%" />
    </td>
  </tr>
</table>
</details>

### 📚 **Comprehensive Examples Available**

Check out our [examples directory](examples/) for detailed code and documentation:

- **[`v1_gallery_2026.py`](examples/v1_gallery_2026.py)**: Generates the full v1.0.0 showcase — EPA scatter, spotlight, tiers, lollipop, 2025→2026 dumbbell, bump chart, win probability, field canvas, `ImageTransform`, interactive Plotly scatter & animated progression, and Great Tables QB leaders (supports `--offline`)
- **[`nfl_examples.py`](examples/nfl_examples.py)**: NFL EPA analysis with team logos
- **[`nflplotpy_demo.py`](examples/nflplotpy_demo.py)**: Feature demonstrations (colors, logos, themes)
- **[`qb_headshots_analysis.py`](examples/qb_headshots_analysis.py)**: QB efficiency scatter plot with player headshots
- **[`team_wordmarks_matplotlib.py`](examples/team_wordmarks_matplotlib.py)**: Bar chart with team wordmark axis labels
- **[`interactive_team_wordmarks.py`](examples/interactive_team_wordmarks.py)**: Interactive multi-year Plotly chart
- **[`table_examples.py`](examples/table_examples.py)**: NFL table styling examples

➤ **[View Full Examples Documentation](examples/README.md)** for detailed tutorials and customization guides.

## ✨ Core Features

### 🎨 **Team Colors & Branding**
```python
# Get team colors
nflplot.get_team_colors('KC', 'primary')  # '#e31837'
nflplot.get_team_colors(['KC', 'BUF', 'GB'])  # Multiple teams

# Create color palettes
palette = nflplot.NFLColorPalette()
afc_colors = palette.create_conference_palette('AFC')
gradient = palette.create_gradient('KC', 'SF', n_colors=10)
```

### 🏈 **NFL Elements**
```python
import matplotlib.pyplot as plt

fig, ax = plt.subplots()

# Add team logos
nflplot.add_nfl_logo(ax, 'KC', x=0.5, y=0.5, width=0.1)

# Add team wordmarks
nflplot.add_nfl_wordmark(ax, 'KC', x=0.3, y=0.8, width=0.12)

# Add player headshots
nflplot.add_nfl_headshot(ax, 'Patrick Mahomes', x=0.7, y=0.2, width=0.1)

# Add reference lines
nflplot.add_median_lines(ax, data, axis='both')

# Apply NFL theme
nflplot.apply_nfl_theme(ax, team='KC', style='default')
```

### 📊 **High-Level Plotting**
```python
# Team performance scatter plot
fig = nflplot.plot_team_stats(
    data, x='offensive_epa', y='defensive_epa',
    show_logos=True, add_reference_lines=True
)

# Player comparison radar chart
fig = nflplot.plot_player_comparison(
    player_data, players=['Josh Allen', 'Patrick Mahomes'],
    metrics=['passing_yards', 'passing_tds', 'qbr'],
    plot_type='radar'
)
```

### 📋 **NFL Tables**
```python
# Style pandas DataFrames with team logos
styled = nflplot.style_with_logos(df, 'team')
styled.to_html('nfl_table.html')

# 🆕 Add team wordmarks to tables
styled_wm = nflplot.style_with_wordmarks(df, 'team', wordmark_height=25)

# 🆕 Add player headshots to tables  
styled_hs = nflplot.style_with_headshots(
    player_df, 'player', id_type='name', headshot_height=40
)

# Comprehensive NFL-themed tables
table = nflplot.create_nfl_table(
    standings_df, 
    team_column='team',
    title='2026 NFL Standings'
)
table.save_html('standings.html')
```

### 🔍 **Plot Preview**
```python
# Preview plots with specified dimensions
nflplot.nfl_preview(fig, width=12, height=8, dpi=150)

# Quick preview with presets
nflplot.preview_with_dimensions(fig, 'presentation')  # 16:9 format
```

### 🏷️ **Advanced Elements**
```python
# Add logos to axis labels
nflplot.set_xlabel_with_logos(ax, ['KC', 'BUF', 'NE', 'NYJ'])

# Add logo watermarks
nflplot.add_logo_watermark(ax, 'KC', position='bottom_right')

# Create team comparison layouts
left_ax, right_ax = nflplot.create_team_comparison_axes(fig, 'KC', 'BUF')
```

### 🚀 **Modern Python & Beyond `nflplotR`**

- **Polars & DataFrame-agnostic (`narwhals`):** Pass `nflreadpy` Polars DataFrames, pandas DataFrames, PyArrow tables, or DuckDB relations directly — no `.to_pandas()` required.
- **`df.nflplot` accessor:** Pipe directly from pandas or Polars DataFrames:

```python
import nflplotpy as nflplot

fig, ax = epa_df.nflplot.epa_scatter(
    repel=True,                 # force-directed logo overlap avoidance + leader lines
    highlight=["KC", "DET"],    # spotlight selected teams (others grayscale + dimmed)
    dark_mode=True,
    title="2026 NFL Team Efficiency",
    author="@yourhandle",
)

# More recipes: plot_team_tiers, plot_team_dumbbell, plot_team_lollipop,
# plot_team_bump_chart, plot_win_probability, plot_season_progression, create_nfl_field
fig, ax = epa_df.nflplot.team_lollipop("net_epa", show_values=True, dark_mode=True)
anim_fig = weekly_df.nflplot.season_progression(backend="plotly", trail_length=4)
```

- **Great Tables integration (`pip install "nflplotpy[tables] @ git+https://github.com/jbf302/nflplotpy.git"`):**

```python
from great_tables import GT
from nflplotpy.tables import (
    fmt_nfl_logo, fmt_nfl_player, fmt_pct_bar, style_nfl_table, save_nfl_table
)

gt = GT(df)
gt = fmt_nfl_player(gt, "player", player_id_column="espn_id", team_column="team", position_column="pos")
gt = fmt_pct_bar(gt, "win_pct", team_column="team", dark_mode=True)
gt = style_nfl_table(gt, title="2026 QB Leaders", subtitle="Through Week 15", dark_mode=True)
save_nfl_table(gt, "qb_leaders.png")
```

- **Perceptual sizing, transforms & smart colors:** `size_inches` + `ImageTransform` (`grayscale`, `tint`, `circle_crop`, `border_color`, corner `badge`), `TeamRegistry` + concurrent `AssetStore` (LRU memory + TTL disk cache via `platformdirs`), `resolve_dark_mode_color()`, `resolve_matchup_colors()` (auto-swaps clashing primaries like `KC` vs `SF`), and rich `_repr_html_()` previews in Jupyter/marimo.

## API Reference

### Main Functions

| Function | Description | nflplotR Equivalent |
|----------|-------------|-------------------|
| `get_team_colors()` | Get NFL team colors | `team_colors` |
| `add_nfl_logo()` | Add team logo to plot | `geom_nfl_logos()` |
| `add_median_lines()` | Add reference lines | `geom_median_lines()` |
| `style_with_logos()` | Add logos to tables | `gt_nfl_logos()` |
| `nfl_preview()` | Preview plots | `ggpreview()` |
| `nfl_sitrep()` | System information | `nflverse_sitrep` |
| `plot_team_stats()` | High-level team plots | Custom implementation |
| `team_factor()` | Ordered team factors | `nfl_team_factor()` |
| `team_tiers()` | Group teams by tiers | `nfl_team_tiers()` |

### Classes

- **`NFLAssetManager`**: Manages logo caching and asset downloads
- **`NFLColorPalette`**: Advanced color palette management
- **`NFLTableStyler`**: Pandas DataFrame styling with NFL elements
- **`AssetURLManager`**: Comprehensive URL management for all NFL assets

### Visualization Backends

- **Matplotlib**: `nflplotpy.matplotlib.*`
- **Plotly**: `nflplotpy.plotly.*` 
- **Seaborn**: `nflplotpy.seaborn.*`

## 📦 Installation Options

```bash
# Basic installation (matplotlib + pandas styling)
pip install git+https://github.com/jbf302/nflplotpy.git

# With plotly support
pip install "nflplotpy[plotly] @ git+https://github.com/jbf302/nflplotpy.git"

# With seaborn support
pip install "nflplotpy[seaborn] @ git+https://github.com/jbf302/nflplotpy.git"

# With nflreadpy for live NFL data & player ID lookups
pip install "nflplotpy[nflreadpy] @ git+https://github.com/jbf302/nflplotpy.git"

# With Great Tables support (fmt_nfl_logo, fmt_nfl_player, fmt_pct_bar, PNG export)
pip install "nflplotpy[tables] @ git+https://github.com/jbf302/nflplotpy.git"

# Complete installation with all optional dependencies
pip install "nflplotpy[all] @ git+https://github.com/jbf302/nflplotpy.git"
```

## 📖 Documentation

- [Getting Started Tutorial](docs/GETTING_STARTED_TUTORIAL.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Advanced Features Guide](docs/ADVANCED_FEATURES_GUIDE.md)
- [Examples Directory](examples/README.md)

## 🏗️ Package Structure

```
nflplotpy/
├── core/           # Registry, AssetStore, narwhals interop, transforms, layout, accessor
├── charts/         # Flagship recipes (EPA scatter, tiers, dumbbell, lollipop, bump, WP, animations, field)
├── matplotlib/     # Matplotlib integration (artists, scales, preview, elements)
├── plotly/         # Plotly integration (URL/base64 deduplication, hover markers, spotlight)
├── seaborn/        # Seaborn integration
├── tables/         # Great Tables integration (logos, player cards, team-colored pct bars)
├── pandas/         # Pandas table styling integration
├── data/           # Team metadata
├── docs/           # Guides and API documentation
├── examples/       # Usage examples and gallery scripts
└── tests/          # Test suite
```

## 🤝 Contributing

nflplotpy welcomes contributions! Here's how you can help:

1. **Report Issues**: Found a bug? [Open an issue](https://github.com/jbf302/nflplotpy/issues)
2. **Feature Requests**: Have an idea? We'd love to hear it!
3. **Code Contributions**: Fork, develop, and submit a pull request
4. **Documentation**: Help improve our docs and examples

### Development Setup

```bash
git clone https://github.com/jbf302/nflplotpy.git
cd nflplotpy
pip install -e ".[dev,all]"
pytest tests/
```

## 🌟 Community & Support

- **Discord**: Join the [nflverse Discord](https://discord.gg/5Er2FBnnQa)  
- **Issues**: [GitHub Issues](https://github.com/jbf302/nflplotpy/issues)
- **Discussions**: [GitHub Discussions](https://github.com/jbf302/nflplotpy/discussions)

## ⚡ Requirements

- **Python**: 3.10+
- **Core Dependencies**: matplotlib, pandas, numpy, pillow, requests, jinja2, platformdirs, narwhals
- **Optional**: nflreadpy (0.1+), plotly (5.0+), seaborn (0.12+), great-tables (0.15+)

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

*This package is inspired by and builds upon the amazing work of the nflverse ecosystem and nflplotR package.*

## 🙏 Acknowledgments

- **nflplotR**: Original R package that inspired this work
- **nflverse**: Amazing NFL data ecosystem and community
- **NFL Analytics Community**: For continuous feedback and support

---

**Built for the NFL analytics community** 🏈

*Compatible with `nflreadpy` (pandas & Polars DataFrames), `nflfastR`, and other nflverse tools.*