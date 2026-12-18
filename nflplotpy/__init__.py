"""
nflplotpy - Python NFL Visualization Package

A Python equivalent to R's nflplotR package, providing NFL-specific
plotting capabilities with matplotlib, plotly, and seaborn integration.
"""

__version__ = "0.9.0"
__author__ = "Joel Feinberg"

# Core functionality
from .charts import (
    add_attribution_footer,
    add_nfl_field_logos,
    apply_publication_theme,
    create_nfl_field,
    plot_epa_scatter,
    plot_season_progression,
    plot_team_bump_chart,
    plot_team_dumbbell,
    plot_team_lollipop,
    plot_team_tiers,
    plot_win_probability,
)
from .core.accessor import NFLPlotAccessor, register_accessors
from .core.assets import AssetStore
from .core.colors import NFL_TEAM_COLORS, NFLColorPalette, get_team_colors
from .core.layout import repel_positions
from .core.logos import NFLAssetManager, get_available_teams

# High-level plotting functions
from .core.plotting import plot_player_comparison, plot_team_stats
from .core.registry import (
    PlayerResolver,
    TeamInfo,
    TeamRegistry,
    get_player_resolver,
    get_team_registry,
)
from .core.transforms import (
    ImageTransform,
    apply_transform,
    color_distance,
    compute_offset_zoom,
    compute_perceptual_size,
    contrast_text_color,
    resolve_dark_mode_color,
    resolve_matchup_colors,
)

# Enhanced URL management
from .core.urls import (
    AssetURLManager,
    discover_player_id,
    get_player_headshot_urls,
    get_team_wordmark_url,
)
from .core.utils import (
    clear_all_cache,
    get_division_rivals,
    get_nflverse_info,
    get_team_conference,
    get_team_division,
    get_teams_by_conference,
    get_teams_by_division,
    nfl_sitrep,
    team_factor,
    team_tiers,
    validate_player_ids,
    validate_teams,
)

# Matplotlib integration
from .matplotlib.artists import (
    add_image_from_path,
    add_images_from_paths,
    add_iqr_lines,
    add_mean_lines,
    add_median_lines,
    add_multiple_reference_lines,
    add_nfl_headshot,
    add_nfl_league_averages,
    add_nfl_logo,
    add_nfl_wordmark,
    add_percentile_lines,
    add_quantile_lines,
    add_reference_band,
    add_std_lines,
)
from .matplotlib.elements import (
    add_logo_to_colorbar,
    add_logo_watermark,
    add_player_headshot,
    add_team_wordmark,
    create_logo_legend,
    create_team_comparison_axes,
    replace_legend_text_with_logos,
    replace_tick_labels_with_images,
    set_facet_labels_with_logos,
    set_title_with_logos,
    set_xlabel_with_logos,
    set_ylabel_with_logos,
)
from .matplotlib.preview import ggpreview, nfl_preview, preview_with_dimensions
from .matplotlib.scales import (
    apply_nfl_color_scale,
    apply_nfl_theme,
    create_nfl_color_palette,
    nfl_color_scale,
    scale_color_conference,
    scale_color_division,
    scale_color_nfl,
    scale_fill_nfl,
)

# Pandas integration
from .pandas.styling import (
    NFLTableStyler,
    create_nfl_table,
    style_with_headshots,
    style_with_logos,
    style_with_wordmarks,
)

__all__ = [
    "NFL_TEAM_COLORS",
    "AssetStore",
    "AssetURLManager",
    "ImageTransform",
    "NFLAssetManager",
    "NFLColorPalette",
    "NFLPlotAccessor",
    "NFLTableStyler",
    "PlayerResolver",
    "TeamInfo",
    "TeamRegistry",
    "add_attribution_footer",
    "add_image_from_path",
    "add_images_from_paths",
    "add_iqr_lines",
    "add_logo_to_colorbar",
    "add_logo_watermark",
    "add_mean_lines",
    "add_median_lines",
    "add_multiple_reference_lines",
    "add_nfl_field_logos",
    "add_nfl_headshot",
    "add_nfl_league_averages",
    "add_nfl_logo",
    "add_nfl_wordmark",
    "add_percentile_lines",
    "add_player_headshot",
    "add_quantile_lines",
    "add_reference_band",
    "add_std_lines",
    "add_team_wordmark",
    "apply_nfl_color_scale",
    "apply_nfl_theme",
    "apply_publication_theme",
    "apply_transform",
    "clear_all_cache",
    "color_distance",
    "compute_offset_zoom",
    "compute_perceptual_size",
    "contrast_text_color",
    "create_logo_legend",
    "create_nfl_color_palette",
    "create_nfl_field",
    "create_nfl_table",
    "create_team_comparison_axes",
    "discover_player_id",
    "get_available_teams",
    "get_division_rivals",
    "get_nflverse_info",
    "get_player_headshot_urls",
    "get_player_resolver",
    "get_team_colors",
    "get_team_conference",
    "get_team_division",
    "get_team_registry",
    "get_team_wordmark_url",
    "get_teams_by_conference",
    "get_teams_by_division",
    "ggpreview",
    "nfl_color_scale",
    "nfl_preview",
    "nfl_sitrep",
    "plot_epa_scatter",
    "plot_player_comparison",
    "plot_season_progression",
    "plot_team_bump_chart",
    "plot_team_dumbbell",
    "plot_team_lollipop",
    "plot_team_stats",
    "plot_team_tiers",
    "plot_win_probability",
    "preview_with_dimensions",
    "register_accessors",
    "repel_positions",
    "replace_legend_text_with_logos",
    "replace_tick_labels_with_images",
    "resolve_dark_mode_color",
    "resolve_matchup_colors",
    "scale_color_conference",
    "scale_color_division",
    "scale_color_nfl",
    "scale_fill_nfl",
    "set_facet_labels_with_logos",
    "set_title_with_logos",
    "set_xlabel_with_logos",
    "set_ylabel_with_logos",
    "style_with_headshots",
    "style_with_logos",
    "style_with_wordmarks",
    "team_factor",
    "team_tiers",
    "validate_player_ids",
    "validate_teams",
]

# Register df.nflplot accessor on pandas (and polars when installed)
register_accessors()
