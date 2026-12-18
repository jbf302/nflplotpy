"""NFL team colors and color palette management."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import matplotlib.colors as mcolors


def _hex_to_rgb_unit(hex_color: str) -> tuple[float, float, float]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(ch * 2 for ch in cleaned)
    return (
        int(cleaned[0:2], 16) / 255.0,
        int(cleaned[2:4], 16) / 255.0,
        int(cleaned[4:6], 16) / 255.0,
    )


def _rgb_unit_to_hex(rgb: tuple[float, float, float]) -> str:
    r, g, b = (max(0, min(255, round(c * 255.0))) for c in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


# NFL team colors synced with official nflverse teams_colors_logos dataset
# Derived from nflreadpy load_teams()
NFL_TEAM_COLORS: dict[str, dict[str, str]] = {
    "ARI": {
        "primary": "#97233f",
        "secondary": "#000000",
        "tertiary": "#ffb612",
        "quaternary": "#a5acaf",
    },
    "ARZ": {
        "primary": "#97233f",
        "secondary": "#000000",
        "tertiary": "#ffb612",
        "quaternary": "#a5acaf",
    },
    "ATL": {
        "primary": "#a71930",
        "secondary": "#000000",
        "tertiary": "#a5acaf",
        "quaternary": "#a30d2d",
    },
    "BAL": {
        "primary": "#241773",
        "secondary": "#9e7c0c",
        "tertiary": "#9e7c0c",
        "quaternary": "#c60c30",
    },
    "BLT": {
        "primary": "#241773",
        "secondary": "#9e7c0c",
        "tertiary": "#9e7c0c",
        "quaternary": "#c60c30",
    },
    "BUF": {
        "primary": "#00338d",
        "secondary": "#c60c30",
        "tertiary": "#0c2e82",
        "quaternary": "#d50a0a",
    },
    "CAR": {
        "primary": "#0085ca",
        "secondary": "#000000",
        "tertiary": "#bfc0bf",
        "quaternary": "#0085ca",
    },
    "CHI": {
        "primary": "#0b162a",
        "secondary": "#e64100",
        "tertiary": "#0b162a",
        "quaternary": "#e64100",
    },
    "CIN": {
        "primary": "#fb4f14",
        "secondary": "#000000",
        "tertiary": "#000000",
        "quaternary": "#d32f1e",
    },
    "CLE": {
        "primary": "#ff3c00",
        "secondary": "#311d00",
        "tertiary": "#a5acaf",
        "quaternary": "#d32f1e",
    },
    "CLV": {
        "primary": "#ff3c00",
        "secondary": "#311d00",
        "tertiary": "#a5acaf",
        "quaternary": "#d32f1e",
    },
    "DAL": {
        "primary": "#002244",
        "secondary": "#b0b7bc",
        "tertiary": "#acc0c6",
        "quaternary": "#a5acaf",
    },
    "DEN": {
        "primary": "#002244",
        "secondary": "#fb4f14",
        "tertiary": "#00234c",
        "quaternary": "#ff5200",
    },
    "DET": {
        "primary": "#0076b6",
        "secondary": "#b0b7bc",
        "tertiary": "#000000",
        "quaternary": "#004e89",
    },
    "GB": {
        "primary": "#203731",
        "secondary": "#ffb612",
        "tertiary": "#1c2d25",
        "quaternary": "#eead1e",
    },
    "GNB": {
        "primary": "#203731",
        "secondary": "#ffb612",
        "tertiary": "#1c2d25",
        "quaternary": "#eead1e",
    },
    "HOU": {
        "primary": "#03202f",
        "secondary": "#a71930",
        "tertiary": "#00071c",
        "quaternary": "#a30d2d",
    },
    "HST": {
        "primary": "#03202f",
        "secondary": "#a71930",
        "tertiary": "#00071c",
        "quaternary": "#a30d2d",
    },
    "IND": {
        "primary": "#002c5f",
        "secondary": "#a5acaf",
        "tertiary": "#013369",
        "quaternary": "#9ba1a2",
    },
    "JAC": {
        "primary": "#006778",
        "secondary": "#000000",
        "tertiary": "#9f792c",
        "quaternary": "#d7a22a",
    },
    "JAX": {
        "primary": "#006778",
        "secondary": "#000000",
        "tertiary": "#9f792c",
        "quaternary": "#d7a22a",
    },
    "KAN": {
        "primary": "#e31837",
        "secondary": "#ffb612",
        "tertiary": "#000000",
        "quaternary": "#e31837",
    },
    "KC": {
        "primary": "#e31837",
        "secondary": "#ffb612",
        "tertiary": "#000000",
        "quaternary": "#e31837",
    },
    "LA": {
        "primary": "#003594",
        "secondary": "#ffd100",
        "tertiary": "#001532",
        "quaternary": "#af925d",
    },
    "LAC": {
        "primary": "#007bc7",
        "secondary": "#ffc20e",
        "tertiary": "#ffb612",
        "quaternary": "#001532",
    },
    "LAR": {
        "primary": "#003594",
        "secondary": "#ffd100",
        "tertiary": "#001532",
        "quaternary": "#af925d",
    },
    "LV": {
        "primary": "#000000",
        "secondary": "#a5acaf",
        "tertiary": "#a6aeb0",
        "quaternary": "#000000",
    },
    "LVR": {
        "primary": "#000000",
        "secondary": "#a5acaf",
        "tertiary": "#a6aeb0",
        "quaternary": "#000000",
    },
    "MIA": {
        "primary": "#008e97",
        "secondary": "#f58220",
        "tertiary": "#005778",
        "quaternary": "#008e97",
    },
    "MIN": {
        "primary": "#4f2683",
        "secondary": "#ffc62f",
        "tertiary": "#e9bf9b",
        "quaternary": "#000000",
    },
    "NE": {
        "primary": "#002244",
        "secondary": "#c60c30",
        "tertiary": "#b0b7bc",
        "quaternary": "#001532",
    },
    "NO": {
        "primary": "#d3bc8d",
        "secondary": "#000000",
        "tertiary": "#9f8958",
        "quaternary": "#000000",
    },
    "NOR": {
        "primary": "#d3bc8d",
        "secondary": "#000000",
        "tertiary": "#9f8958",
        "quaternary": "#000000",
    },
    "NOS": {
        "primary": "#d3bc8d",
        "secondary": "#000000",
        "tertiary": "#9f8958",
        "quaternary": "#000000",
    },
    "NYG": {
        "primary": "#0b2265",
        "secondary": "#a71930",
        "tertiary": "#a5acaf",
        "quaternary": "#012352",
    },
    "NYJ": {
        "primary": "#003f2d",
        "secondary": "#000000",
        "tertiary": "#ffffff",
        "quaternary": "#000000",
    },
    "OAK": {
        "primary": "#000000",
        "secondary": "#a5acaf",
        "tertiary": "#a6aeb0",
        "quaternary": "#000000",
    },
    "PHI": {
        "primary": "#004c54",
        "secondary": "#a5acaf",
        "tertiary": "#acc0c6",
        "quaternary": "#000000",
    },
    "PIT": {
        "primary": "#000000",
        "secondary": "#ffb612",
        "tertiary": "#c60c30",
        "quaternary": "#00539b",
    },
    "SD": {
        "primary": "#007bc7",
        "secondary": "#ffc20e",
        "tertiary": "#ffb612",
        "quaternary": "#001532",
    },
    "SDG": {
        "primary": "#007bc7",
        "secondary": "#ffc20e",
        "tertiary": "#ffb612",
        "quaternary": "#001532",
    },
    "SEA": {
        "primary": "#002244",
        "secondary": "#69be28",
        "tertiary": "#a5acaf",
        "quaternary": "#001532",
    },
    "SF": {
        "primary": "#aa0000",
        "secondary": "#b3995d",
        "tertiary": "#000000",
        "quaternary": "#a5acaf",
    },
    "SFO": {
        "primary": "#aa0000",
        "secondary": "#b3995d",
        "tertiary": "#000000",
        "quaternary": "#a5acaf",
    },
    "STL": {
        "primary": "#003594",
        "secondary": "#ffd100",
        "tertiary": "#001532",
        "quaternary": "#af925d",
    },
    "TB": {
        "primary": "#a71930",
        "secondary": "#322f2b",
        "tertiary": "#000000",
        "quaternary": "#ff7900",
    },
    "TEN": {
        "primary": "#4495d2",
        "secondary": "#d50a0a",
        "tertiary": "#ffffff",
        "quaternary": "#d50a0a",
    },
    "WAS": {
        "primary": "#5a1414",
        "secondary": "#ffb612",
        "tertiary": "#000000",
        "quaternary": "#5b2b2f",
    },
    "WSH": {
        "primary": "#5a1414",
        "secondary": "#ffb612",
        "tertiary": "#000000",
        "quaternary": "#5b2b2f",
    },
}


class NFLColorPalette:
    """Manages NFL team colors and creates color palettes for visualization."""

    def __init__(self):
        """Initialize the color palette manager."""
        self.team_colors = NFL_TEAM_COLORS

    def get_team_colors(
        self, teams: str | list[str], color_type: str = "primary"
    ) -> str | list[str]:
        """Get colors for specified teams.

        Args:
            teams: Team abbreviation(s)
            color_type: Type of color ('primary', 'secondary', 'tertiary', 'quaternary')

        Returns:
            Color hex code(s)

        Raises:
            ValueError: If team or color_type is invalid
        """
        if color_type not in ["primary", "secondary", "tertiary", "quaternary"]:
            msg = f"Invalid color_type: {color_type}"
            raise ValueError(msg)

        if isinstance(teams, str):
            teams = [teams]

        colors = []
        for team in teams:
            team = team.upper()
            if team not in self.team_colors:
                msg = f"Invalid team abbreviation: {team}"
                raise ValueError(msg)
            colors.append(self.team_colors[team][color_type])

        return colors[0] if len(colors) == 1 else colors

    def get_team_color_dict(self, team: str) -> dict[str, str]:
        """Get all colors for a team.

        Args:
            team: Team abbreviation

        Returns:
            Dictionary with all color types for the team

        Raises:
            ValueError: If team is invalid
        """
        team = team.upper()
        if team not in self.team_colors:
            msg = f"Invalid team abbreviation: {team}"
            raise ValueError(msg)

        return self.team_colors[team].copy()

    def create_team_palette(
        self, teams: list[str], color_type: str = "primary"
    ) -> list[str]:
        """Create color palette for multiple teams.

        Args:
            teams: List of team abbreviations
            color_type: Type of color to use

        Returns:
            List of hex color codes
        """
        return self.get_team_colors(teams, color_type)

    def create_gradient(
        self, team1: str, team2: str, n_colors: int = 10, color_type: str = "primary"
    ) -> list[str]:
        """Create gradient between two team colors.

        Args:
            team1: First team abbreviation
            team2: Second team abbreviation
            n_colors: Number of colors in gradient
            color_type: Type of color to use

        Returns:
            List of hex color codes forming gradient
        """
        color1 = self.get_team_colors(team1, color_type)
        color2 = self.get_team_colors(team2, color_type)

        # Convert to RGB
        rgb1 = _hex_to_rgb_unit(color1)
        rgb2 = _hex_to_rgb_unit(color2)

        # Create gradient
        gradient_colors = []
        for i in range(n_colors):
            ratio = i / (n_colors - 1) if n_colors > 1 else 0.0
            rgb = (
                rgb1[0] * (1 - ratio) + rgb2[0] * ratio,
                rgb1[1] * (1 - ratio) + rgb2[1] * ratio,
                rgb1[2] * (1 - ratio) + rgb2[2] * ratio,
            )
            gradient_colors.append(_rgb_unit_to_hex(rgb))

        return gradient_colors

    def create_conference_palette(
        self, conference: str = "NFL", color_type: str = "primary"
    ) -> dict[str, str]:
        """Create color palette for all teams in a conference.

        Args:
            conference: 'AFC', 'NFC', or 'NFL' (both conferences)
            color_type: Type of color to use

        Returns:
            Dictionary mapping team abbreviations to hex color codes
        """
        from .logos import get_available_teams, get_conference_teams

        if conference.upper() == "NFL":
            teams = get_available_teams()
        else:
            teams = get_conference_teams(conference)

        colors = self.create_team_palette(teams, color_type)
        return dict(zip(teams, colors))

    def create_division_palette(
        self, division: str, color_type: str = "primary"
    ) -> dict[str, str]:
        """Create color palette for teams in a division.

        Args:
            division: Division name (e.g., 'AFC East', 'NFC West')
            color_type: Type of color to use

        Returns:
            Dictionary mapping team abbreviations to hex color codes

        Note:
            This is a simplified implementation. Real implementation would
            need to load division mappings from nflreadpy.
        """
        # Simplified division mappings - in production, load from data
        divisions = {
            "AFC EAST": ["BUF", "MIA", "NE", "NYJ"],
            "AFC NORTH": ["BAL", "CIN", "CLE", "PIT"],
            "AFC SOUTH": ["HOU", "IND", "JAX", "TEN"],
            "AFC WEST": ["DEN", "KC", "LV", "LAC"],
            "NFC EAST": ["DAL", "NYG", "PHI", "WAS"],
            "NFC NORTH": ["CHI", "DET", "GB", "MIN"],
            "NFC SOUTH": ["ATL", "CAR", "NO", "TB"],
            "NFC WEST": ["ARI", "LA", "SEA", "SF"],
        }

        division = division.upper()
        if division not in divisions:
            msg = f"Invalid division: {division}"
            raise ValueError(msg)

        teams = divisions[division]
        colors = self.create_team_palette(teams, color_type)
        return dict(zip(teams, colors))

    def get_contrasting_color(self, team: str, background: str = "white") -> str:
        """Get contrasting color for text over team color.

        Args:
            team: Team abbreviation
            background: Background context ('white', 'black', 'auto')

        Returns:
            Hex color code for contrasting text
        """
        primary_color = self.get_team_colors(team, "primary")

        # Convert to RGB for luminance calculation
        rgb = _hex_to_rgb_unit(primary_color)

        # Calculate relative luminance (simplified)
        luminance = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]

        if background == "auto":
            # Return white for dark colors, black for light colors
            return "#ffffff" if luminance < 0.5 else "#000000"
        if background == "white":
            # Return team's secondary or black for white background
            return self.get_team_colors(team, "secondary")
        # black background
        # Return white or team's tertiary for black background
        return "#ffffff"

    def to_matplotlib_colormap(
        self, teams: list[str], color_type: str = "primary", name: str = "nfl_teams"
    ) -> mcolors.ListedColormap:
        """Create matplotlib colormap from team colors.

        Args:
            teams: List of team abbreviations
            color_type: Type of color to use
            name: Name for the colormap

        Returns:
            matplotlib ListedColormap
        """
        import matplotlib.colors as mcolors

        colors = self.create_team_palette(teams, color_type)
        return mcolors.ListedColormap(colors, name=name)

    def to_plotly_colorscale(
        self, teams: list[str], color_type: str = "primary"
    ) -> list[list]:
        """Create plotly colorscale from team colors.

        Args:
            teams: List of team abbreviations
            color_type: Type of color to use

        Returns:
            Plotly colorscale format [[position, color], ...]
        """
        colors = self.create_team_palette(teams, color_type)
        n_colors = len(colors)

        colorscale = []
        for i, color in enumerate(colors):
            position = i / (n_colors - 1) if n_colors > 1 else 0
            colorscale.append([position, color])

        return colorscale


# Singleton palette manager for easy access
_palette_manager: NFLColorPalette | None = None


def get_palette_manager() -> NFLColorPalette:
    """Get the singleton palette manager instance."""
    global _palette_manager
    if _palette_manager is None:
        _palette_manager = NFLColorPalette()
    return _palette_manager


def get_team_colors(
    teams: str | list[str], color_type: str = "primary"
) -> str | list[str]:
    """Get colors for specified teams.

    Convenience function using singleton palette manager.

    Args:
        teams: Team abbreviation(s)
        color_type: Type of color ('primary', 'secondary', 'tertiary', 'quaternary')

    Returns:
        Color hex code(s)
    """
    manager = get_palette_manager()
    return manager.get_team_colors(teams, color_type)


def create_nfl_colormap(
    teams: list[str], color_type: str = "primary"
) -> mcolors.ListedColormap:
    """Create matplotlib colormap from NFL team colors.

    Args:
        teams: List of team abbreviations
        color_type: Type of color to use

    Returns:
        matplotlib ListedColormap
    """
    manager = get_palette_manager()
    return manager.to_matplotlib_colormap(teams, color_type)
