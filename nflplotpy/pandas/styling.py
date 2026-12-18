"""NFL table styling for pandas DataFrames.

Provides equivalent functionality to R's gt_nfl_logos, gt_nfl_headshots, etc.
for creating NFL-themed tables with team logos, player headshots, and styling.
"""

from __future__ import annotations

import base64
import warnings
from io import BytesIO
from pathlib import Path

import pandas as pd
from PIL import Image

from nflplotpy.core.colors import get_team_colors
from nflplotpy.core.logos import get_team_logo
from nflplotpy.core.utils import validate_teams


class NFLTableStyler:
    """Advanced styler for NFL-themed pandas tables."""

    def __init__(self, df: pd.DataFrame):
        """Initialize with a DataFrame.

        Args:
            df: pandas DataFrame to style
        """
        self.df = df.copy()
        self.styler = df.style

    def with_team_logos(
        self,
        columns: str | list[str],
        logo_height: int = 25,
        replace_text: bool = True,
    ) -> NFLTableStyler:
        """Add team logos to specified columns.

        Args:
            columns: Column name(s) containing team abbreviations
            logo_height: Height of logos in pixels
            replace_text: If True, replace text with logo; if False, add logo alongside

        Returns:
            Self for method chaining
        """
        if isinstance(columns, str):
            columns = [columns]

        for col in columns:
            if col not in self.df.columns:
                warnings.warn(f"Column '{col}' not found in DataFrame", stacklevel=2)
                continue

            # Apply logo formatting
            self.styler = self.styler.format(
                self._logo_formatter(logo_height, replace_text), subset=[col]
            )

        return self

    def with_team_colors(
        self,
        columns: str | list[str],
        team_column: str,
        color_type: str = "primary",
        apply_to: str = "background",
    ) -> NFLTableStyler:
        """Apply team colors to specified columns.

        Args:
            columns: Column name(s) to apply colors to
            team_column: Column containing team abbreviations
            color_type: Type of team color to use
            apply_to: Where to apply color ('background', 'text')

        Returns:
            Self for method chaining
        """
        if isinstance(columns, str):
            columns = [columns]

        if team_column not in self.df.columns:
            warnings.warn(f"Team column '{team_column}' not found", stacklevel=2)
            return self

        # Create color mapping
        teams = self.df[team_column].unique()
        valid_teams = []
        for team in teams:
            try:
                validate_teams(str(team))
                valid_teams.append(str(team))
            except ValueError:
                continue

        if not valid_teams:
            warnings.warn("No valid team abbreviations found", stacklevel=2)
            return self

        colors = get_team_colors(valid_teams, color_type)
        color_map = dict(zip(valid_teams, colors))

        def color_styler(row):
            team = str(row[team_column])
            if team in color_map:
                color = color_map[team]
                if apply_to == "background":
                    return [
                        f"background-color: {color}" if col in columns else ""
                        for col in row.index
                    ]
                # text
                return [
                    f"color: {color}" if col in columns else "" for col in row.index
                ]
            return ["" for _ in row.index]

        self.styler = self.styler.apply(color_styler, axis=1)
        return self

    def with_nfl_theme(
        self, alternating_rows: bool = True, header_style: str = "default"
    ) -> NFLTableStyler:
        """Apply NFL-themed styling to the entire table.

        Args:
            alternating_rows: Whether to alternate row colors
            header_style: Header styling ('default', 'bold', 'minimal')

        Returns:
            Self for method chaining
        """
        # Base styling
        styles = [
            {
                "selector": "th",
                "props": [
                    ("background-color", "#013369"),  # NFL blue
                    ("color", "white"),
                    ("font-weight", "bold"),
                    ("text-align", "center"),
                    ("border", "1px solid #ddd"),
                    ("padding", "8px"),
                ],
            },
            {
                "selector": "td",
                "props": [
                    ("text-align", "center"),
                    ("border", "1px solid #ddd"),
                    ("padding", "8px"),
                    ("vertical-align", "middle"),
                ],
            },
            {
                "selector": "table",
                "props": [
                    ("border-collapse", "collapse"),
                    ("margin", "25px 0"),
                    ("font-family", "Arial, sans-serif"),
                    ("min-width", "400px"),
                    ("border-radius", "5px 5px 0 0"),
                    ("overflow", "hidden"),
                ],
            },
        ]

        if alternating_rows:
            styles.append(
                {
                    "selector": "tr:nth-of-type(even)",
                    "props": [("background-color", "#f2f2f2")],
                }
            )

        # Apply styles
        for style in styles:
            self.styler = self.styler.set_table_styles([style], overwrite=False)

        return self

    def _logo_formatter(self, logo_height: int, replace_text: bool):
        """Create formatter function for team logos."""

        def format_cell(team_abbr):
            if pd.isna(team_abbr):
                return team_abbr

            try:
                team_abbr = str(team_abbr).upper()
                validate_teams(team_abbr)

                # Get logo image
                logo_img = get_team_logo(team_abbr)

                # Resize to specified height, maintaining aspect ratio
                aspect_ratio = logo_img.width / logo_img.height
                new_width = int(logo_height * aspect_ratio)
                logo_img = logo_img.resize(
                    (new_width, logo_height), Image.Resampling.LANCZOS
                )

                # Convert to base64 for HTML embedding
                img_buffer = BytesIO()
                logo_img.save(img_buffer, format="PNG")
                img_str = base64.b64encode(img_buffer.getvalue()).decode()

                # Create HTML img tag
                if replace_text:
                    return (
                        f'<img src="data:image/png;base64,{img_str}" '
                        f'height="{logo_height}px" alt="{team_abbr}">'
                    )
                return (
                    f'{team_abbr} <img src="data:image/png;base64,{img_str}" '
                    f'height="{logo_height}px" alt="{team_abbr}">'
                )

            except Exception as e:
                warnings.warn(f"Could not load logo for {team_abbr}: {e}", stacklevel=2)
                return team_abbr

        return format_cell

    def to_html(self, **kwargs) -> str:
        """Export to HTML string.

        Args:
            **kwargs: Arguments passed to pandas Styler.to_html()

        Returns:
            HTML string representation
        """
        return self.styler.to_html(escape=False, **kwargs)

    def _repr_html_(self) -> str:
        """Render styled table directly in Jupyter / marimo notebooks."""
        return self.to_html()

    def save_html(self, filename: str, **kwargs):
        """Save to HTML file.

        Args:
            filename: Output filename
            **kwargs: Arguments passed to to_html()
        """
        html_content = self.to_html(**kwargs)
        Path(filename).write_text(html_content, encoding="utf-8")


def style_with_logos(
    df: pd.DataFrame,
    team_columns: str | list[str],
    logo_height: int = 25,
    replace_text: bool = True,
):
    """Add team logos to DataFrame columns.

    Equivalent to R's gt_nfl_logos().

    Args:
        df: pandas DataFrame
        team_columns: Column name(s) containing team abbreviations
        logo_height: Height of logos in pixels
        replace_text: If True, replace text with logo

    Returns:
        pandas Styler with logo formatting

    Example:
        >>> df = pd.DataFrame({'team': ['KC', 'BUF'], 'wins': [14, 13]})
        >>> styled = style_with_logos(df, 'team')
        >>> styled.to_html('nfl_table.html')
    """
    styler = NFLTableStyler(df)
    return styler.with_team_logos(team_columns, logo_height, replace_text).styler


def style_with_headshots(
    df: pd.DataFrame,
    player_columns: str | list[str],
    headshot_height: int = 30,
    id_type: str = "auto",
    replace_text: bool = True,
):
    """Add player headshots to DataFrame columns.

    Equivalent to R's gt_nfl_headshots().

    Args:
        df: pandas DataFrame
        player_columns: Column name(s) containing player IDs/names
        headshot_height: Height of headshots in pixels
        id_type: Type of player identifier ('espn', 'gsis', 'name', 'auto')
        replace_text: If True, replace text with headshot; if False, add headshot alongside

    Returns:
        pandas Styler with headshot formatting
    """
    from nflplotpy.core.urls import get_player_headshot_urls

    if isinstance(player_columns, str):
        player_columns = [player_columns]

    styler = df.style

    def headshot_formatter(player_id):
        if pd.isna(player_id):
            return player_id

        try:
            player_id_str = str(player_id)

            # Get headshot URLs
            urls = get_player_headshot_urls(player_id_str, id_type=id_type)

            if "espn_full" in urls:
                headshot_url = urls["espn_full"]

                # Create HTML img tag for headshot
                if replace_text:
                    return (
                        f'<img src="{headshot_url}" '
                        f'height="{headshot_height}px" alt="{player_id_str}" '
                        f'style="vertical-align: middle; border-radius: 50%;">'
                    )
                return (
                    f'{player_id_str} <img src="{headshot_url}" '
                    f'height="{headshot_height}px" alt="{player_id_str}" '
                    f'style="vertical-align: middle; border-radius: 50%;">'
                )
            # Fall back to placeholder if no URL found
            return f"👤 {player_id_str}" if replace_text else f"{player_id_str} 👤"

        except Exception as e:
            warnings.warn(f"Could not load headshot for {player_id}: {e}", stacklevel=2)
            # Fall back to placeholder on error
            return f"👤 {player_id}" if replace_text else f"{player_id} 👤"

    for col in player_columns:
        if col in df.columns:
            styler = styler.format(headshot_formatter, subset=[col])

    return styler


def style_with_wordmarks(
    df: pd.DataFrame,
    team_columns: str | list[str],
    wordmark_height: int = 20,
    replace_text: bool = True,
):
    """Add team wordmarks to DataFrame columns.

    Equivalent to R's gt_nfl_wordmarks().

    Args:
        df: pandas DataFrame
        team_columns: Column name(s) containing team abbreviations
        wordmark_height: Height of wordmarks in pixels
        replace_text: If True, replace text with wordmark; if False, add wordmark alongside

    Returns:
        pandas Styler with wordmark formatting
    """
    from nflplotpy.core.urls import get_url_manager

    if isinstance(team_columns, str):
        team_columns = [team_columns]

    styler = df.style
    manager = get_url_manager()

    def wordmark_formatter(team_abbr):
        if pd.isna(team_abbr):
            return team_abbr

        try:
            team_abbr = str(team_abbr).upper()
            validate_teams(team_abbr)

            # Get wordmark URL
            wordmark_url = manager.get_wordmark_url(team_abbr)

            # Create HTML img tag for wordmark
            if replace_text:
                return (
                    f'<img src="{wordmark_url}" '
                    f'height="{wordmark_height}px" alt="{team_abbr}" '
                    f'style="vertical-align: middle;">'
                )
            return (
                f'{team_abbr} <img src="{wordmark_url}" '
                f'height="{wordmark_height}px" alt="{team_abbr}" '
                f'style="vertical-align: middle;">'
            )

        except Exception as e:
            warnings.warn(f"Could not load wordmark for {team_abbr}: {e}", stacklevel=2)
            return team_abbr

    for col in team_columns:
        if col in df.columns:
            styler = styler.format(wordmark_formatter, subset=[col])

    return styler


def create_nfl_table(
    df: pd.DataFrame,
    team_column: str | None = None,
    logo_columns: str | list[str] | None = None,
    color_columns: str | list[str] | None = None,
    title: str | None = None,
    **kwargs,
) -> NFLTableStyler:
    """Create a comprehensive NFL-styled table.

    High-level function for creating professional NFL tables with logos,
    colors, and styling.

    Args:
        df: pandas DataFrame
        team_column: Column containing team abbreviations
        logo_columns: Columns to add logos to (defaults to team_column)
        color_columns: Columns to apply team colors to
        title: Table title
        **kwargs: Additional styling arguments

    Returns:
        NFLTableStyler for further customization

    Example:
        >>> standings = pd.DataFrame({
        ...     'team': ['KC', 'BUF', 'CIN'],
        ...     'wins': [14, 13, 12],
        ...     'losses': [3, 4, 5]
        ... })
        >>> table = create_nfl_table(
        ...     standings,
        ...     team_column='team',
        ...     title='2024 AFC Standings'
        ... )
        >>> table.save_html('standings.html')
    """
    styler = NFLTableStyler(df)

    # Apply NFL theme
    styler = styler.with_nfl_theme(**kwargs)

    if team_column and team_column in df.columns:
        # Add logos
        if logo_columns is None:
            logo_columns = team_column
        if isinstance(logo_columns, str):
            logo_columns = [logo_columns]

        for col in logo_columns:
            if col in df.columns:
                styler = styler.with_team_logos(col)

        # Add team colors
        if color_columns:
            styler = styler.with_team_colors(color_columns, team_column)

    return styler
