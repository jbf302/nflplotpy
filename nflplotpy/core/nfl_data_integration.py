"""Integration with nflreadpy for player ID and metadata lookup.

Uses the official nflverse ``nflreadpy`` package (the successor to the
deprecated ``nfl_data_py`` package) to resolve GSIS IDs, ESPN IDs, NFL IDs,
player names, and headshot URLs.
"""

from __future__ import annotations

import importlib.util
import warnings
from typing import Any

import pandas as pd


def _to_pandas(df: Any) -> pd.DataFrame:
    """Convert a Polars (or pandas-like) DataFrame to pandas without requiring pyarrow."""
    if isinstance(df, pd.DataFrame):
        return df
    if hasattr(df, "to_pandas"):
        try:
            return df.to_pandas()
        except Exception:
            if hasattr(df, "to_dicts"):
                return pd.DataFrame(df.to_dicts())
    if hasattr(df, "to_dicts"):
        return pd.DataFrame(df.to_dicts())
    return pd.DataFrame(df)


def _clean_id(value: Any) -> str | None:
    """Normalize an ID value (str/int/float/NA) to a clean string or None."""
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "<na>"}:
        return None
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def _clean_str(value: Any) -> str | None:
    """Normalize an optional string field."""
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text if text and text.lower() not in {"nan", "none", "<na>"} else None


class NFLDataPlayerManager:
    """Player ID and metadata manager backed by ``nflreadpy``."""

    def __init__(self) -> None:
        """Initialize the player manager."""
        self._id_data: pd.DataFrame | None = None
        self._cache: dict[str, Any] = {}

    def _load_data(self) -> bool:
        """Load player metadata from ``nflreadpy.load_players()``."""
        if self._id_data is not None:
            return True

        try:
            import nflreadpy as nfl

            raw = _to_pandas(nfl.load_players())

            # Normalize nflreadpy schema to canonical column names
            rename_map = {}
            if "display_name" in raw.columns and "name" not in raw.columns:
                rename_map["display_name"] = "name"
            if "latest_team" in raw.columns and "team" not in raw.columns:
                rename_map["latest_team"] = "team"
            if rename_map:
                raw = raw.rename(columns=rename_map)

            required_cols = ["gsis_id", "espn_id", "name"]
            missing_cols = [col for col in required_cols if col not in raw.columns]
            if missing_cols:
                warnings.warn(
                    f"Missing expected columns in nflreadpy player data: {missing_cols}",
                    stacklevel=2,
                )
                return False

            # Normalize ID columns to strings for consistent matching
            for id_col in ("gsis_id", "espn_id", "nfl_id"):
                if id_col in raw.columns:
                    raw[id_col] = raw[id_col].map(_clean_id)

            self._id_data = raw
            return True

        except ImportError:
            warnings.warn(
                "nflreadpy is not installed. Install with: pip install nflreadpy",
                stacklevel=2,
            )
            return False
        except Exception as e:
            warnings.warn(
                f"Failed to load player data from nflreadpy: {e}", stacklevel=2
            )
            return False

    def _rank_matches(self, matches: pd.DataFrame) -> pd.DataFrame:
        """Prefer matches with an ESPN ID, active/reserve status, and recent season."""
        ranked = matches.copy()
        ranked["_has_espn"] = ranked["espn_id"].notna().astype(int)
        if "status" in ranked.columns:
            ranked["_is_active"] = (
                ranked["status"].isin(["ACT", "RES"]).fillna(False).astype(int)
            )
        else:
            ranked["_is_active"] = 0
        if "last_season" in ranked.columns:
            ranked["_last_season"] = pd.to_numeric(
                ranked["last_season"], errors="coerce"
            ).fillna(0)
        else:
            ranked["_last_season"] = 0

        return ranked.sort_values(
            by=["_has_espn", "_is_active", "_last_season"],
            ascending=[False, False, False],
        )

    def _row_to_dict(self, row: pd.Series) -> dict[str, str | None]:
        """Extract standard player info dictionary from a DataFrame row."""
        info: dict[str, str | None] = {
            "gsis_id": _clean_id(row.get("gsis_id")),
            "espn_id": _clean_id(row.get("espn_id")),
            "name": _clean_str(row.get("name")),
        }
        if "team" in row.index:
            info["team"] = _clean_str(row.get("team"))
        if "position" in row.index:
            info["position"] = _clean_str(row.get("position"))
        if "headshot" in row.index:
            info["headshot_url"] = _clean_str(row.get("headshot"))
        return info

    def gsis_to_espn(self, gsis_id: str) -> str | None:
        """Convert GSIS ID to ESPN ID."""
        if not self._load_data() or self._id_data is None:
            return None

        cache_key = f"gsis:{gsis_id}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        try:
            match = self._id_data[self._id_data["gsis_id"] == str(gsis_id).strip()]
            if not match.empty:
                espn_id = _clean_id(match.iloc[0]["espn_id"])
                self._cache[cache_key] = espn_id
                return espn_id
        except Exception as e:
            warnings.warn(
                f"Error converting GSIS to ESPN for {gsis_id}: {e}", stacklevel=2
            )

        self._cache[cache_key] = None
        return None

    def name_to_ids(
        self, player_name: str, team: str | None = None
    ) -> dict[str, str | None]:
        """Find player IDs by name using exact then substring matching."""
        if not self._load_data() or self._id_data is None:
            return {"gsis_id": None, "espn_id": None, "name": None}

        normalized_name = player_name.lower().strip()
        cache_key = f"name:{normalized_name}:{team.upper() if team else 'any'}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        try:
            names_lower = self._id_data["name"].fillna("").str.lower().str.strip()
            matches = self._id_data[names_lower == normalized_name]

            if team and "team" in self._id_data.columns and not matches.empty:
                team_matches = matches[matches["team"] == team.upper()]
                if not team_matches.empty:
                    matches = team_matches

            if matches.empty:
                fuzzy_matches = self._id_data[
                    names_lower.str.contains(normalized_name, regex=False)
                ]
                if team and "team" in self._id_data.columns and not fuzzy_matches.empty:
                    team_fuzzy = fuzzy_matches[fuzzy_matches["team"] == team.upper()]
                    if not team_fuzzy.empty:
                        fuzzy_matches = team_fuzzy
                matches = fuzzy_matches

            if not matches.empty:
                best_row = self._rank_matches(matches).iloc[0]
                result = self._row_to_dict(best_row)
                self._cache[cache_key] = result
                return result

        except Exception as e:
            warnings.warn(
                f"Error searching for player {player_name}: {e}", stacklevel=2
            )

        result = {"gsis_id": None, "espn_id": None, "name": None}
        self._cache[cache_key] = result
        return result

    def get_player_info_by_id(
        self, player_id: str, id_type: str = "gsis"
    ) -> dict[str, str | None]:
        """Get player info by ID (``'gsis'``, ``'espn'``, or ``'nfl'``)."""
        if not self._load_data() or self._id_data is None:
            return {"gsis_id": None, "espn_id": None, "name": None}

        cache_key = f"id:{id_type}:{player_id}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        try:
            column_map = {"gsis": "gsis_id", "espn": "espn_id", "nfl": "nfl_id"}
            if id_type not in column_map:
                self._raise_unsupported_id_type(id_type)

            column_name = column_map[id_type]
            if column_name not in self._id_data.columns:
                return {"gsis_id": None, "espn_id": None, "name": None}

            search_id = _clean_id(player_id)
            if search_id is None:
                return {"gsis_id": None, "espn_id": None, "name": None}

            matches = self._id_data[self._id_data[column_name] == search_id]
            if not matches.empty:
                best_row = self._rank_matches(matches).iloc[0]
                result = self._row_to_dict(best_row)
                self._cache[cache_key] = result
                return result

        except ValueError:
            raise
        except Exception as e:
            warnings.warn(
                f"Error looking up player by {id_type} ID {player_id}: {e}",
                stacklevel=2,
            )

        result = {"gsis_id": None, "espn_id": None, "name": None}
        self._cache[cache_key] = result
        return result

    def _raise_unsupported_id_type(self, id_type: str) -> None:
        """Raise ValueError for unsupported ID type."""
        msg = f"Unsupported ID type: {id_type}"
        raise ValueError(msg)

    def get_all_players(self, active_only: bool = True) -> pd.DataFrame | None:
        """Get all players as a pandas DataFrame, or None if unavailable."""
        if not self._load_data() or self._id_data is None:
            return None

        try:
            data = self._id_data.copy()
            if active_only and "status" in data.columns:
                data = data[data["status"] == "ACT"]
            return data
        except Exception as e:
            warnings.warn(f"Error getting player data: {e}", stacklevel=2)
            return None


_nfl_data_manager: NFLDataPlayerManager | None = None


def get_nfl_data_manager() -> NFLDataPlayerManager:
    """Get singleton NFL player data manager."""
    global _nfl_data_manager
    if _nfl_data_manager is None:
        _nfl_data_manager = NFLDataPlayerManager()
    return _nfl_data_manager


def is_nflreadpy_available() -> bool:
    """Check whether ``nflreadpy`` is installed (without making network calls)."""
    return importlib.util.find_spec("nflreadpy") is not None


def is_nfl_data_py_available() -> bool:
    """Deprecated alias for :func:`is_nflreadpy_available`."""
    warnings.warn(
        "is_nfl_data_py_available() is deprecated; use is_nflreadpy_available() instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    return is_nflreadpy_available() or (
        importlib.util.find_spec("nfl_data_py") is not None
    )
