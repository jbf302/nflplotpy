"""Unified team and player registries backed by nflreadpy with offline fallbacks.

Provides a single source of truth for team metadata (abbreviations, names,
conferences, divisions, colors, logos, wordmarks) and player ID / headshot
resolution. When ``nflreadpy`` is installed and network/cache is available,
the registry can load up-to-date nflverse team data automatically; otherwise
it falls back seamlessly to the bundled offline snapshots.
"""

from __future__ import annotations

import html
import re
import threading
import warnings
from dataclasses import dataclass
from typing import Any

# Canonical offline metadata for the 32 NFL franchises (keyed by nflplotpy
# default abbreviations for backward compatibility: JAC, LAR).
_OFFLINE_TEAM_META: dict[str, tuple[str, str, str, str]] = {
    "ARI": ("Arizona Cardinals", "Cardinals", "NFC", "NFC West"),
    "ATL": ("Atlanta Falcons", "Falcons", "NFC", "NFC South"),
    "BAL": ("Baltimore Ravens", "Ravens", "AFC", "AFC North"),
    "BUF": ("Buffalo Bills", "Bills", "AFC", "AFC East"),
    "CAR": ("Carolina Panthers", "Panthers", "NFC", "NFC South"),
    "CHI": ("Chicago Bears", "Bears", "NFC", "NFC North"),
    "CIN": ("Cincinnati Bengals", "Bengals", "AFC", "AFC North"),
    "CLE": ("Cleveland Browns", "Browns", "AFC", "AFC North"),
    "DAL": ("Dallas Cowboys", "Cowboys", "NFC", "NFC East"),
    "DEN": ("Denver Broncos", "Broncos", "AFC", "AFC West"),
    "DET": ("Detroit Lions", "Lions", "NFC", "NFC North"),
    "GB": ("Green Bay Packers", "Packers", "NFC", "NFC North"),
    "HOU": ("Houston Texans", "Texans", "AFC", "AFC South"),
    "IND": ("Indianapolis Colts", "Colts", "AFC", "AFC South"),
    "JAC": ("Jacksonville Jaguars", "Jaguars", "AFC", "AFC South"),
    "KC": ("Kansas City Chiefs", "Chiefs", "AFC", "AFC West"),
    "LAC": ("Los Angeles Chargers", "Chargers", "AFC", "AFC West"),
    "LAR": ("Los Angeles Rams", "Rams", "NFC", "NFC West"),
    "LV": ("Las Vegas Raiders", "Raiders", "AFC", "AFC West"),
    "MIA": ("Miami Dolphins", "Dolphins", "AFC", "AFC East"),
    "MIN": ("Minnesota Vikings", "Vikings", "NFC", "NFC North"),
    "NE": ("New England Patriots", "Patriots", "AFC", "AFC East"),
    "NO": ("New Orleans Saints", "Saints", "NFC", "NFC South"),
    "NYG": ("New York Giants", "Giants", "NFC", "NFC East"),
    "NYJ": ("New York Jets", "Jets", "AFC", "AFC East"),
    "PHI": ("Philadelphia Eagles", "Eagles", "NFC", "NFC East"),
    "PIT": ("Pittsburgh Steelers", "Steelers", "AFC", "AFC North"),
    "SEA": ("Seattle Seahawks", "Seahawks", "NFC", "NFC West"),
    "SF": ("San Francisco 49ers", "49ers", "NFC", "NFC West"),
    "TB": ("Tampa Bay Buccaneers", "Buccaneers", "NFC", "NFC South"),
    "TEN": ("Tennessee Titans", "Titans", "AFC", "AFC South"),
    "WAS": ("Washington Commanders", "Commanders", "NFC", "NFC East"),
}

_LEAGUE_ABBRS = frozenset({"AFC", "NFC", "NFL"})

_BASE_ALIASES: dict[str, str] = {
    "ARZ": "ARI",
    "BLT": "BAL",
    "CLV": "CLE",
    "GNB": "GB",
    "HST": "HOU",
    "JAX": "JAC",
    "KAN": "KC",
    "LA": "LAR",
    "LVR": "LV",
    "NOR": "NO",
    "NOS": "NO",
    "OAK": "LV",
    "RAI": "LV",
    "RAM": "LAR",
    "SD": "LAC",
    "SDG": "LAC",
    "SFO": "SF",
    "SL": "LAR",
    "STL": "LAR",
    "TAM": "TB",
    "WSH": "WAS",
}

_HISTORICAL_NAME_ALIASES: dict[str, str] = {
    "OAKLAND RAIDERS": "LV",
    "SAN DIEGO CHARGERS": "LAC",
    "ST. LOUIS RAMS": "LAR",
    "ST LOUIS RAMS": "LAR",
    "WASHINGTON FOOTBALL TEAM": "WAS",
    "WASHINGTON REDSKINS": "WAS",
    "HOUSTON OILERS": "TEN",
    "TENNESSEE OILERS": "TEN",
}

_GSIS_PATTERN = re.compile(r"^\d{2}-\d{7}$")
_NFLVERSE_TO_INTERNAL = {"JAX": "JAC", "LA": "LAR"}
_INTERNAL_TO_NFLVERSE = {"JAC": "JAX", "LAR": "LA"}


@dataclass(frozen=True)
class TeamInfo:
    """Immutable metadata record for an NFL team or league mark."""

    abbr: str
    nflverse_abbr: str
    name: str
    nickname: str
    conference: str
    division: str
    primary: str
    secondary: str
    tertiary: str = "#ffffff"
    quaternary: str = "#000000"
    logo_url: str = ""
    wordmark_url: str = ""
    logo_espn_url: str = ""
    logo_squared_url: str = ""

    def color(self, which: str = "primary") -> str:
        """Return a team color by role name."""
        key = which.lower()
        mapping = {
            "primary": self.primary,
            "secondary": self.secondary,
            "tertiary": self.tertiary,
            "quaternary": self.quaternary,
        }
        if key not in mapping:
            msg = f"Invalid color type '{which}'. Choose from {list(mapping)}"
            raise ValueError(msg)
        return mapping[key]

    def _repr_html_(self) -> str:
        """Render a compact HTML card with logo and color swatches for notebooks."""
        swatches = "".join(
            f'<span title="{role}: {col}" style="display:inline-block;width:16px;'
            f"height:16px;border-radius:3px;background:{html.escape(col)};"
            'border:1px solid rgba(0,0,0,0.2);margin-right:4px;"></span>'
            for role, col in (
                ("primary", self.primary),
                ("secondary", self.secondary),
                ("tertiary", self.tertiary),
                ("quaternary", self.quaternary),
            )
            if col
        )
        logo = (
            f'<img src="{html.escape(self.logo_url, quote=True)}" alt="{self.abbr}" '
            'style="height:40px;width:40px;object-fit:contain;margin-right:10px;" />'
            if self.logo_url
            else ""
        )
        return (
            '<div style="display:inline-flex;align-items:center;padding:8px 12px;'
            "border:1px solid #cbd5e1;border-radius:8px;font-family:system-ui,sans-serif;"
            'background:#ffffff;color:#0f172a;">'
            f"{logo}<div>"
            f'<div style="font-weight:700;font-size:14px;">{html.escape(self.name)} '
            f'<span style="color:#64748b;font-weight:500;">({html.escape(self.nflverse_abbr)})</span></div>'
            f'<div style="font-size:11px;color:#475569;margin:2px 0 4px;">'
            f"{html.escape(self.conference)} · {html.escape(self.division)}</div>"
            f"<div>{swatches}</div></div></div>"
        )


def _normalize_key(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().upper())


def _safe_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "null"}:
        return default
    return text


def _build_offline_teams() -> dict[str, TeamInfo]:
    from .colors import NFL_TEAM_COLORS
    from .logos import NFL_TEAM_LOGOS
    from .urls import NFL_TEAM_WORDMARKS

    teams: dict[str, TeamInfo] = {}
    for abbr, (name, nickname, conf, div) in _OFFLINE_TEAM_META.items():
        nv = _INTERNAL_TO_NFLVERSE.get(abbr, abbr)
        colors = NFL_TEAM_COLORS.get(nv) or NFL_TEAM_COLORS.get(abbr) or {}
        teams[abbr] = TeamInfo(
            abbr=abbr,
            nflverse_abbr=nv,
            name=name,
            nickname=nickname,
            conference=conf,
            division=div,
            primary=colors.get("primary", "#013369"),
            secondary=colors.get("secondary", "#d50a0a"),
            tertiary=colors.get("tertiary", "#ffffff"),
            quaternary=colors.get("quaternary", "#000000"),
            logo_url=NFL_TEAM_LOGOS.get(nv) or NFL_TEAM_LOGOS.get(abbr) or "",
            wordmark_url=NFL_TEAM_WORDMARKS.get(nv)
            or NFL_TEAM_WORDMARKS.get(abbr)
            or "",
        )
    return teams


class TeamRegistry:
    """Single source of truth for NFL team metadata, colors, and asset URLs.

    Args:
        source: ``"offline"`` uses bundled constants only, ``"nflreadpy"`` loads
            from :func:`nflreadpy.load_teams` (raising on failure), and
            ``"auto"`` prefers ``nflreadpy`` with silent fallback to offline data.
        canonical_style: ``"nflverse"`` returns ``JAX`` / ``LA`` (default,
            matching nflreadpy/nflplotR); ``"nflplotpy"`` returns ``JAC`` / ``LAR``.
    """

    def __init__(
        self,
        source: str = "offline",
        canonical_style: str = "nflverse",
    ) -> None:
        if source not in {"offline", "nflreadpy", "auto"}:
            msg = f"Invalid source '{source}'. Expected 'offline', 'nflreadpy', or 'auto'."
            raise ValueError(msg)
        if canonical_style not in {"nflplotpy", "nflverse"}:
            msg = (
                f"Invalid canonical_style '{canonical_style}'. "
                "Expected 'nflplotpy' or 'nflverse'."
            )
            raise ValueError(msg)

        self.source = source
        self.canonical_style = canonical_style
        self._lock = threading.Lock()
        self._teams: dict[str, TeamInfo] = {}
        self._aliases: dict[str, str] = {}
        self._loaded = False
        self._loaded_from = "unloaded"

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        with self._lock:
            if self._loaded:
                return
            self._load_locked()

    def _load_locked(self) -> None:
        teams = _build_offline_teams()
        loaded_from = "offline"

        if self.source in {"auto", "nflreadpy"}:
            try:
                live = self._load_from_nflreadpy(teams)
                if live:
                    teams.update(live)
                    loaded_from = "nflreadpy"
            except Exception as exc:
                if self.source == "nflreadpy":
                    msg = f"Failed to load teams from nflreadpy: {exc}"
                    raise RuntimeError(msg) from exc
                warnings.warn(
                    f"Falling back to offline team metadata (nflreadpy error: {exc})",
                    stacklevel=3,
                )

        self._teams = teams
        self._aliases = self._build_alias_index(teams)
        self._loaded_from = loaded_from
        self._loaded = True

    @staticmethod
    def _load_from_nflreadpy(base_teams: dict[str, TeamInfo]) -> dict[str, TeamInfo]:
        import nflreadpy as nfl

        frame = nfl.load_teams()
        rows = (
            frame.to_dicts() if hasattr(frame, "to_dicts") else frame.to_dict("records")
        )
        result: dict[str, TeamInfo] = {}

        for row in rows:
            raw_abbr = _safe_str(row.get("team_abbr")).upper()
            if not raw_abbr:
                continue
            internal = _NFLVERSE_TO_INTERNAL.get(raw_abbr, raw_abbr)
            if internal not in base_teams:
                continue
            fallback = base_teams[internal]
            # Prefer canonical nflverse row over duplicate alias rows (e.g. LA over LAR)
            if internal in result and raw_abbr in {"LAR", "JAC", "OAK", "SD", "STL"}:
                continue

            logo_wiki = _safe_str(row.get("team_logo_wikipedia"))
            logo_espn = _safe_str(row.get("team_logo_espn"))
            logo_sq = _safe_str(row.get("team_logo_squared"))
            wordmark = _safe_str(row.get("team_wordmark"))

            result[internal] = TeamInfo(
                abbr=internal,
                nflverse_abbr=_INTERNAL_TO_NFLVERSE.get(internal, internal),
                name=_safe_str(row.get("team_name"), fallback.name),
                nickname=_safe_str(row.get("team_nick"), fallback.nickname),
                conference=_safe_str(row.get("team_conf"), fallback.conference),
                division=_safe_str(row.get("team_division"), fallback.division),
                primary=_safe_str(row.get("team_color"), fallback.primary),
                secondary=_safe_str(row.get("team_color2"), fallback.secondary),
                tertiary=_safe_str(row.get("team_color3"), fallback.tertiary),
                quaternary=_safe_str(row.get("team_color4"), fallback.quaternary),
                logo_url=logo_espn or logo_wiki or fallback.logo_url,
                wordmark_url=wordmark or fallback.wordmark_url,
                logo_espn_url=logo_espn,
                logo_squared_url=logo_sq,
            )

        return result

    @staticmethod
    def _build_alias_index(teams: dict[str, TeamInfo]) -> dict[str, str]:
        index: dict[str, str] = {}
        for abbr, info in teams.items():
            index[abbr] = abbr
            index[info.nflverse_abbr] = abbr
            index[_normalize_key(info.name)] = abbr
            index[_normalize_key(info.nickname)] = abbr
        index.update(_BASE_ALIASES)
        for alias, target in _HISTORICAL_NAME_ALIASES.items():
            index[_normalize_key(alias)] = target
        return index

    @property
    def loaded_from(self) -> str:
        """Return the data source currently loaded (``'offline'`` or ``'nflreadpy'``)."""
        self._ensure_loaded()
        return self._loaded_from

    def refresh(self, source: str | None = None) -> None:
        """Reload team metadata, optionally switching source."""
        with self._lock:
            if source is not None:
                if source not in {"offline", "nflreadpy", "auto"}:
                    msg = f"Invalid source '{source}'."
                    raise ValueError(msg)
                self.source = source
            self._loaded = False
            self._load_locked()

    def _resolve_internal(self, team: str) -> str:
        self._ensure_loaded()
        key = _normalize_key(team)
        if key in self._aliases:
            return self._aliases[key]
        msg = f"Invalid team identifier: {team!r}"
        raise ValueError(msg)

    def normalize(
        self,
        team: str,
        *,
        style: str | None = None,
        allow_conferences: bool = True,
    ) -> str:
        """Normalize an abbreviation, alias, city/full name, or nickname."""
        key = _normalize_key(team)
        if allow_conferences and key in _LEAGUE_ABBRS:
            return key
        internal = self._resolve_internal(team)
        target_style = style or self.canonical_style
        if target_style == "nflverse":
            return _INTERNAL_TO_NFLVERSE.get(internal, internal)
        return internal

    def get(self, team: str) -> TeamInfo:
        """Return the :class:`TeamInfo` record for *team*."""
        internal = self._resolve_internal(team)
        return self._teams[internal]

    def all_teams(self, *, style: str | None = None) -> list[str]:
        """Return sorted abbreviations for all 32 NFL franchises."""
        self._ensure_loaded()
        target_style = style or self.canonical_style
        if target_style == "nflverse":
            return sorted(_INTERNAL_TO_NFLVERSE.get(t, t) for t in self._teams)
        return sorted(self._teams)

    def by_conference(self, conference: str, *, style: str | None = None) -> list[str]:
        """Return sorted team abbreviations for ``'AFC'`` or ``'NFC'``."""
        conf = conference.strip().upper()
        if conf not in {"AFC", "NFC"}:
            msg = "Conference must be 'AFC' or 'NFC'"
            raise ValueError(msg)
        self._ensure_loaded()
        target_style = style or self.canonical_style
        matches = [t.abbr for t in self._teams.values() if t.conference.upper() == conf]
        if target_style == "nflverse":
            matches = [_INTERNAL_TO_NFLVERSE.get(m, m) for m in matches]
        return sorted(matches)

    def by_division(self, division: str, *, style: str | None = None) -> list[str]:
        """Return sorted team abbreviations for a division (e.g. ``'AFC West'``)."""
        self._ensure_loaded()
        div_key = division.strip().lower()
        target_style = style or self.canonical_style
        matches = [
            t.abbr for t in self._teams.values() if t.division.lower() == div_key
        ]
        if not matches:
            msg = f"Invalid division: {division!r}"
            raise ValueError(msg)
        if target_style == "nflverse":
            matches = [_INTERNAL_TO_NFLVERSE.get(m, m) for m in matches]
        return sorted(matches)

    def logo_url(self, team: str) -> str:
        """Return the preferred logo URL for *team* (or conference/league)."""
        key = _normalize_key(team)
        if key in _LEAGUE_ABBRS:
            from .logos import NFL_TEAM_LOGOS

            return NFL_TEAM_LOGOS[key]
        return self.get(team).logo_url

    def wordmark_url(self, team: str) -> str:
        """Return the wordmark URL for *team*."""
        return self.get(team).wordmark_url

    def color(self, team: str, which: str = "primary") -> str:
        """Return the requested hex color for *team*."""
        return self.get(team).color(which)

    def _repr_html_(self) -> str:
        """Render a compact summary grid of all registered teams."""
        self._ensure_loaded()
        pills = "".join(
            f'<span style="display:inline-flex;align-items:center;gap:4px;'
            f"padding:2px 6px;margin:2px;border-radius:4px;font-size:11px;"
            f'border:1px solid #cbd5e1;background:#f8fafc;color:#0f172a;">'
            f'<span style="width:10px;height:10px;border-radius:2px;background:{html.escape(info.primary)};"></span>'
            f"<b>{html.escape(info.nflverse_abbr)}</b></span>"
            for info in sorted(self._teams.values(), key=lambda t: t.nflverse_abbr)
        )
        return (
            '<div style="font-family:system-ui,sans-serif;max-width:680px;">'
            f'<div style="font-size:12px;color:#475569;margin-bottom:4px;">'
            f"<b>TeamRegistry</b> ({len(self._teams)} teams, source: "
            f"<code>{html.escape(self._loaded_from)}</code>, style: "
            f"<code>{html.escape(self.canonical_style)}</code>)</div>"
            f"<div>{pills}</div></div>"
        )


class PlayerResolver:
    """Resolves player identifiers (GSIS, ESPN, name) and headshot URLs.

    Backed lazily by :func:`nflreadpy.load_players` and
    :func:`nflreadpy.load_ff_playerids`, with graceful fallback when offline.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._players_loaded = False
        self._by_gsis: dict[str, dict[str, str]] = {}
        self._by_espn: dict[str, dict[str, str]] = {}
        self._by_name: dict[str, list[dict[str, str]]] = {}

    def _ensure_loaded(self) -> None:
        if self._players_loaded:
            return
        with self._lock:
            if self._players_loaded:
                return
            self._load_locked()

    def _load_locked(self) -> None:
        self._players_loaded = True
        try:
            import nflreadpy as nfl

            frame = nfl.load_players()
            rows = (
                frame.to_dicts()
                if hasattr(frame, "to_dicts")
                else frame.to_dict("records")
            )
        except Exception:
            rows = []

        for row in rows:
            gsis = _safe_str(row.get("gsis_id"))
            espn = _safe_str(row.get("espn_id")).removesuffix(".0")
            name = _safe_str(row.get("display_name") or row.get("name"))
            team = _safe_str(row.get("latest_team") or row.get("team_abbr")).upper()
            headshot = _safe_str(row.get("headshot"))
            record = {
                "gsis_id": gsis,
                "espn_id": espn,
                "name": name,
                "team": team,
                "headshot": headshot,
            }
            if gsis:
                self._by_gsis[gsis] = record
            if espn:
                self._by_espn[espn] = record
            if name:
                self._by_name.setdefault(name.lower(), []).append(record)

    @staticmethod
    def _espn_headshot_url(espn_id: str) -> str:
        return (
            "https://a.espncdn.com/combiner/i?img=/i/headshots/nfl/players/full/"
            f"{espn_id}.png"
        )

    def resolve(
        self,
        player_id: str,
        *,
        id_type: str = "auto",
        team: str | None = None,
    ) -> dict[str, str]:
        """Resolve a player identifier to a metadata dictionary."""
        raw = player_id.strip()
        detected = id_type
        if detected == "auto":
            if _GSIS_PATTERN.match(raw):
                detected = "gsis"
            elif raw.isdigit():
                detected = "espn"
            else:
                detected = "name"

        if detected == "espn":
            return {
                "gsis_id": "",
                "espn_id": raw,
                "name": "",
                "team": team.upper() if team else "",
                "headshot": self._espn_headshot_url(raw),
            }

        self._ensure_loaded()
        if detected == "gsis":
            rec = self._by_gsis.get(raw)
            if rec:
                return rec
            from .nfl_data_integration import get_nfl_data_manager

            espn = get_nfl_data_manager().gsis_to_espn(raw) or ""
            return {
                "gsis_id": raw,
                "espn_id": espn,
                "name": "",
                "team": team.upper() if team else "",
                "headshot": self._espn_headshot_url(espn) if espn else "",
            }

        matches = self._by_name.get(raw.lower(), [])
        if team and matches:
            t_up = team.upper()
            team_matches = [m for m in matches if m.get("team") == t_up]
            if team_matches:
                matches = team_matches
        if matches:
            return matches[0]

        return {"gsis_id": "", "espn_id": "", "name": raw, "team": "", "headshot": ""}

    def headshot_url(
        self,
        player_id: str,
        *,
        id_type: str = "auto",
        team: str | None = None,
    ) -> str | None:
        """Return the best-known headshot URL for *player_id*, or ``None``."""
        raw = player_id.strip()
        if raw.startswith(("http://", "https://")):
            return raw
        record = self.resolve(raw, id_type=id_type, team=team)
        if record.get("headshot"):
            return record["headshot"]
        if record.get("espn_id"):
            return self._espn_headshot_url(record["espn_id"])
        return None


_team_registry: TeamRegistry | None = None
_player_resolver: PlayerResolver | None = None
_singleton_lock = threading.Lock()


def get_team_registry(
    source: str | None = None,
    canonical_style: str | None = None,
) -> TeamRegistry:
    """Return the process-wide :class:`TeamRegistry` singleton."""
    global _team_registry
    with _singleton_lock:
        if _team_registry is None:
            _team_registry = TeamRegistry(
                source=source or "offline",
                canonical_style=canonical_style or "nflverse",
            )
        else:
            if canonical_style is not None:
                _team_registry.canonical_style = canonical_style
            if source is not None and source != _team_registry.source:
                _team_registry.refresh(source=source)
        return _team_registry


def get_player_resolver() -> PlayerResolver:
    """Return the process-wide :class:`PlayerResolver` singleton."""
    global _player_resolver
    with _singleton_lock:
        if _player_resolver is None:
            _player_resolver = PlayerResolver()
        return _player_resolver
