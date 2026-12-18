"""NFL team logos and logo management."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .assets import NFLAssetManager

if TYPE_CHECKING:
    from PIL import Image

# NFL team logo URLs synced with official nflverse teams_colors_logos dataset
# Derived from nflreadpy load_teams() logo columns
_ESPN_BASE = "https://a.espncdn.com/i/teamlogos/nfl/500"

NFL_TEAM_LOGOS: dict[str, str] = {
    "ARI": f"{_ESPN_BASE}/ari.png",
    "ARZ": f"{_ESPN_BASE}/ari.png",
    "ATL": f"{_ESPN_BASE}/atl.png",
    "BAL": f"{_ESPN_BASE}/bal.png",
    "BLT": f"{_ESPN_BASE}/bal.png",
    "BUF": f"{_ESPN_BASE}/buf.png",
    "CAR": "https://a.espncdn.com/i/teamlogos/nfl/500-dark/car.png",
    "CHI": f"{_ESPN_BASE}/chi.png",
    "CIN": f"{_ESPN_BASE}/cin.png",
    "CLE": f"{_ESPN_BASE}/cle.png",
    "CLV": f"{_ESPN_BASE}/cle.png",
    "DAL": f"{_ESPN_BASE}/dal.png",
    "DEN": f"{_ESPN_BASE}/den.png",
    "DET": f"{_ESPN_BASE}/det.png",
    "GB": f"{_ESPN_BASE}/gb.png",
    "GNB": f"{_ESPN_BASE}/gb.png",
    "HOU": f"{_ESPN_BASE}/hou.png",
    "HST": f"{_ESPN_BASE}/hou.png",
    "IND": f"{_ESPN_BASE}/ind.png",
    "JAC": f"{_ESPN_BASE}/jax.png",
    "JAX": f"{_ESPN_BASE}/jax.png",
    "KC": f"{_ESPN_BASE}/kc.png",
    "KAN": f"{_ESPN_BASE}/kc.png",
    "LA": f"{_ESPN_BASE}/lar.png",
    "LAC": f"{_ESPN_BASE}/lac.png",
    "LAR": f"{_ESPN_BASE}/lar.png",
    "LV": f"{_ESPN_BASE}/lv.png",
    "LVR": f"{_ESPN_BASE}/lv.png",
    "MIA": f"{_ESPN_BASE}/mia.png",
    "MIN": f"{_ESPN_BASE}/min.png",
    "NE": f"{_ESPN_BASE}/ne.png",
    "NO": f"{_ESPN_BASE}/no.png",
    "NOR": f"{_ESPN_BASE}/no.png",
    "NOS": f"{_ESPN_BASE}/no.png",
    "NYG": f"{_ESPN_BASE}/nyg.png",
    "NYJ": f"{_ESPN_BASE}/nyj.png",
    "OAK": f"{_ESPN_BASE}/lv.png",
    "PHI": f"{_ESPN_BASE}/phi.png",
    "PIT": f"{_ESPN_BASE}/pit.png",
    "SD": f"{_ESPN_BASE}/lac.png",
    "SDG": f"{_ESPN_BASE}/lac.png",
    "SEA": f"{_ESPN_BASE}/sea.png",
    "SF": f"{_ESPN_BASE}/sf.png",
    "SFO": f"{_ESPN_BASE}/sf.png",
    "STL": f"{_ESPN_BASE}/lar.png",
    "TB": f"{_ESPN_BASE}/tb.png",
    "TEN": f"{_ESPN_BASE}/ten.png",
    "WAS": f"{_ESPN_BASE}/wsh.png",
    "WSH": f"{_ESPN_BASE}/wsh.png",
    # Conference and league logos
    "AFC": "https://github.com/nflverse/nflverse-pbp/raw/master/AFC.png",
    "NFC": "https://github.com/nflverse/nflverse-pbp/raw/master/NFC.png",
    "NFL": "https://raw.githubusercontent.com/nflverse/nflverse-pbp/master/NFL.png",
}


# Team abbreviation mappings normalized to standard nflverse abbreviations
TEAM_ABBREVIATION_MAP: dict[str, str] = {
    "ARZ": "ARI",
    "BLT": "BAL",
    "CLV": "CLE",
    "GNB": "GB",
    "HST": "HOU",
    "JAC": "JAX",
    "KAN": "KC",
    "LAR": "LA",
    "LVR": "LV",
    "NOR": "NO",
    "NOS": "NO",
    "OAK": "LV",
    "SD": "LAC",
    "SDG": "LAC",
    "SFO": "SF",
    "STL": "LA",
    "WSH": "WAS",
}


def normalize_team_abbreviation(team: str) -> str:
    """Normalize team abbreviation to canonical nflverse format.

    Args:
        team: Team abbreviation

    Returns:
        Normalized team abbreviation (canonical form)

    Raises:
        ValueError: If team abbreviation is not valid
    """
    team = str(team).strip().upper()

    if team in TEAM_ABBREVIATION_MAP:
        return TEAM_ABBREVIATION_MAP[team]

    if team in NFL_TEAM_LOGOS:
        return team

    msg = f"Invalid team abbreviation: {team}"
    raise ValueError(msg)


def get_team_logo_url(team: str) -> str:
    """Get logo URL for a team."""
    normalized_team = normalize_team_abbreviation(team)
    return NFL_TEAM_LOGOS[normalized_team]


def get_available_teams() -> list[str]:
    """Get list of all available canonical team abbreviations (32 NFL teams)."""
    all_teams = set(NFL_TEAM_LOGOS.keys()) - {"AFC", "NFC", "NFL"}
    canonical_teams = all_teams - set(TEAM_ABBREVIATION_MAP.keys())
    return sorted(canonical_teams)


def get_conference_teams(conference: str) -> list[str]:
    """Get teams in a specific conference ('AFC' or 'NFC')."""
    conf = conference.upper()
    if conf not in {"AFC", "NFC"}:
        msg = "Conference must be 'AFC' or 'NFC'"
        raise ValueError(msg)

    afc_teams = [
        "BAL",
        "BUF",
        "CIN",
        "CLE",
        "DEN",
        "HOU",
        "IND",
        "JAX",
        "KC",
        "LV",
        "LAC",
        "MIA",
        "NE",
        "NYJ",
        "PIT",
        "TEN",
    ]
    nfc_teams = [
        "ARI",
        "ATL",
        "CAR",
        "CHI",
        "DAL",
        "DET",
        "GB",
        "LA",
        "MIN",
        "NO",
        "NYG",
        "PHI",
        "SEA",
        "SF",
        "TB",
        "WAS",
    ]

    return afc_teams if conf == "AFC" else nfc_teams


_asset_manager: NFLAssetManager | None = None


def get_asset_manager() -> NFLAssetManager:
    """Get the singleton asset manager instance."""
    global _asset_manager
    if _asset_manager is None:
        _asset_manager = NFLAssetManager()
    return _asset_manager


def get_team_logo(
    team: str, image_format: str = "png", *, force_refresh: bool = False
) -> Image.Image:
    """Get NFL team logo as PIL Image."""
    manager = get_asset_manager()
    return manager.get_logo(team, image_format, force_refresh)
