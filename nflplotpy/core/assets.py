"""Asset management for NFL logos, headshots, wordmarks, and generic images.

Provides a two-tier cache (thread-safe in-memory LRU + persistent disk cache via
``platformdirs``), optional TTL expiration, HTTP session reuse, and concurrent
prefetching with ``ThreadPoolExecutor``.
"""

from __future__ import annotations

import hashlib
import io
import re
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import TYPE_CHECKING, Any

import requests
from PIL import Image
from platformdirs import user_cache_dir

if TYPE_CHECKING:
    from collections.abc import Iterable

_DEFAULT_USER_AGENT = (
    "nflplotpy/0.9.0 (https://github.com/jbf302/nflplotpy) Python/requests"
)


def _safe_filename(key: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", key.strip())
    if len(cleaned) > 100 or not cleaned:
        return hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]
    return cleaned


class NFLAssetManager:
    """Manages downloading, caching, and prefetching of NFL image assets.

    Includes logos, headshots, wordmarks, and arbitrary URLs.
    """

    def __init__(
        self,
        cache_dir: str | Path | None = None,
        *,
        max_memory_items: int = 128,
        cache_ttl_seconds: float | None = None,
        timeout: int = 30,
    ) -> None:
        """Initialize the asset manager.

        Args:
            cache_dir: Directory to cache assets. If None, uses user cache dir.
            max_memory_items: Maximum decoded PIL images kept in the LRU cache.
            cache_ttl_seconds: Optional disk-cache TTL in seconds (None = never expire).
            timeout: Default HTTP request timeout in seconds.
        """
        if cache_dir is None:
            cache_dir = user_cache_dir("nflplotpy")

        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.max_memory_items = max(0, max_memory_items)
        self.cache_ttl_seconds = cache_ttl_seconds
        self.timeout = timeout

        # Asset subdirectories
        self.logos_dir = self.cache_dir / "logos"
        self.headshots_dir = self.cache_dir / "headshots"
        self.wordmarks_dir = self.cache_dir / "wordmarks"
        self.urls_dir = self.cache_dir / "urls"

        for dir_path in [
            self.logos_dir,
            self.headshots_dir,
            self.wordmarks_dir,
            self.urls_dir,
        ]:
            dir_path.mkdir(parents=True, exist_ok=True)

        self._lock = threading.Lock()
        self._memory_cache: OrderedDict[str, Image.Image] = OrderedDict()
        self._session = requests.Session()
        self._session.headers.update(
            {
                "User-Agent": _DEFAULT_USER_AGENT,
                "Accept": "image/*,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            }
        )

    def _mem_get(self, key: str) -> Image.Image | None:
        if self.max_memory_items == 0:
            return None
        with self._lock:
            img = self._memory_cache.get(key)
            if img is not None:
                self._memory_cache.move_to_end(key)
                return img.copy()
        return None

    def _mem_put(self, key: str, image: Image.Image) -> None:
        if self.max_memory_items == 0:
            return
        with self._lock:
            self._memory_cache[key] = image.copy()
            self._memory_cache.move_to_end(key)
            while len(self._memory_cache) > self.max_memory_items:
                self._memory_cache.popitem(last=False)

    def _is_disk_fresh(self, cache_path: Path) -> bool:
        if not cache_path.exists():
            return False
        if self.cache_ttl_seconds is None:
            return True
        age = time.time() - cache_path.stat().st_mtime
        return age <= self.cache_ttl_seconds

    def _download_image(
        self, url: str, cache_path: Path, timeout: int | None = None
    ) -> Image.Image:
        """Download an image from *url* and cache it locally."""
        try:
            response = self._session.get(url, timeout=timeout or self.timeout)
            response.raise_for_status()

            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_bytes(response.content)

            with Image.open(io.BytesIO(response.content)) as opened:
                return opened.convert("RGBA")

        except requests.RequestException as e:
            msg = f"Failed to download image from {url}: {e}"
            raise requests.RequestException(msg) from e
        except Exception as e:
            msg = f"Failed to process image from {url}: {e}"
            raise RuntimeError(msg) from e

    def _load_cached_image(self, cache_path: Path) -> Image.Image:
        """Load image from disk cache as an RGBA copy."""
        with Image.open(cache_path) as opened:
            return opened.convert("RGBA")

    def get_image_from_url(
        self,
        url: str,
        *,
        cache_path: Path | None = None,
        force_refresh: bool = False,
    ) -> Image.Image:
        """Fetch an image from an arbitrary URL with memory + disk caching."""
        mem_key = f"url:{url}"
        if not force_refresh:
            cached = self._mem_get(mem_key)
            if cached is not None:
                return cached

        target = cache_path or (
            self.urls_dir
            / f"{hashlib.sha256(url.encode('utf-8')).hexdigest()[:32]}.png"
        )
        if not force_refresh and self._is_disk_fresh(target):
            img = self._load_cached_image(target)
            self._mem_put(mem_key, img)
            return img

        img = self._download_image(url, target)
        self._mem_put(mem_key, img)
        return img

    def get_logo(
        self, team: str, image_format: str = "png", force_refresh: bool = False
    ) -> Image.Image:
        """Get NFL team (or conference/league) logo as a PIL Image."""
        from .logos import NFL_TEAM_LOGOS
        from .registry import get_team_registry

        team_upper = team.strip().upper()
        if team_upper not in NFL_TEAM_LOGOS:
            # Allow aliases/full names via TeamRegistry
            registry = get_team_registry()
            team_upper = registry.normalize(team)
            logo_url = registry.logo_url(team_upper)
        else:
            logo_url = NFL_TEAM_LOGOS[team_upper]

        mem_key = f"logo:{team_upper}:{image_format}"
        if not force_refresh:
            cached = self._mem_get(mem_key)
            if cached is not None:
                return cached

        cache_path = self.logos_dir / f"{team_upper}_logo.{image_format}"
        if not force_refresh and self._is_disk_fresh(cache_path):
            img = self._load_cached_image(cache_path)
            self._mem_put(mem_key, img)
            return img

        img = self._download_image(logo_url, cache_path)
        self._mem_put(mem_key, img)
        return img

    def get_headshot(
        self,
        player_id: str | int,
        force_refresh: bool = False,
        *,
        allow_placeholder: bool = True,
        id_type: str = "auto",
        team: str | None = None,
        size: str = "full",
    ) -> Image.Image:
        """Get NFL player headshot as a PIL Image.

        Resolves GSIS IDs, ESPN IDs, names, or direct URLs via
        :class:`PlayerResolver`. Falls back to a clean silhouette placeholder
        when *allow_placeholder* is True and the headshot cannot be fetched.
        """
        _ = size  # preserved for compatibility with full/small callers
        player_key = str(player_id)
        safe_id = _safe_filename(player_key)
        mem_key = f"headshot:{safe_id}"
        if not force_refresh:
            cached = self._mem_get(mem_key)
            if cached is not None:
                return cached

        cache_path = self.headshots_dir / f"{safe_id}_headshot.png"
        if not force_refresh and self._is_disk_fresh(cache_path):
            img = self._load_cached_image(cache_path)
            self._mem_put(mem_key, img)
            return img

        from .registry import get_player_resolver

        url = get_player_resolver().headshot_url(player_key, id_type=id_type, team=team)
        if url:
            try:
                img = self._download_image(url, cache_path)
                self._mem_put(mem_key, img)
                return img
            except Exception:
                if not allow_placeholder:
                    raise

        if not allow_placeholder:
            msg = f"Could not resolve headshot for player: {player_id!r}"
            raise ValueError(msg)

        from .transforms import create_headshot_silhouette

        placeholder = create_headshot_silhouette(size=200)
        placeholder.save(cache_path)
        self._mem_put(mem_key, placeholder)
        return placeholder

    def get_wordmark(
        self,
        team: str,
        force_refresh: bool = False,
        *,
        allow_placeholder: bool = True,
    ) -> Image.Image:
        """Get NFL team wordmark as a PIL Image."""
        from .registry import get_team_registry

        registry = get_team_registry()
        canonical = registry.normalize(team, allow_conferences=False)

        mem_key = f"wordmark:{canonical}"
        if not force_refresh:
            cached = self._mem_get(mem_key)
            if cached is not None:
                return cached

        cache_path = self.wordmarks_dir / f"{canonical}_wordmark.png"
        if not force_refresh and self._is_disk_fresh(cache_path):
            img = self._load_cached_image(cache_path)
            self._mem_put(mem_key, img)
            return img

        url = registry.wordmark_url(canonical)
        if url:
            try:
                img = self._download_image(url, cache_path)
                self._mem_put(mem_key, img)
                return img
            except Exception:
                if not allow_placeholder:
                    raise

        if not allow_placeholder:
            msg = f"Could not fetch wordmark for team: {team!r}"
            raise ValueError(msg)

        placeholder = Image.new("RGBA", (200, 50), (128, 128, 128, 128))
        placeholder.save(cache_path)
        self._mem_put(mem_key, placeholder)
        return placeholder

    def prefetch_logos(
        self,
        teams: Iterable[str],
        *,
        max_workers: int = 8,
        force_refresh: bool = False,
    ) -> dict[str, Image.Image | None]:
        """Concurrently fetch and cache logos for multiple teams."""
        unique = list(dict.fromkeys(teams))
        if not unique:
            return {}
        results: dict[str, Image.Image | None] = {}
        workers = max(1, min(max_workers, len(unique)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(self.get_logo, t, "png", force_refresh): t for t in unique
            }
            for fut in as_completed(futures):
                team = futures[fut]
                try:
                    results[team] = fut.result()
                except Exception:
                    results[team] = None
        return results

    def prefetch_wordmarks(
        self,
        teams: Iterable[str],
        *,
        max_workers: int = 8,
        force_refresh: bool = False,
    ) -> dict[str, Image.Image | None]:
        """Concurrently fetch and cache wordmarks for multiple teams."""
        unique = list(dict.fromkeys(teams))
        if not unique:
            return {}
        results: dict[str, Image.Image | None] = {}
        workers = max(1, min(max_workers, len(unique)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(self.get_wordmark, t, force_refresh): t for t in unique
            }
            for fut in as_completed(futures):
                team = futures[fut]
                try:
                    results[team] = fut.result()
                except Exception:
                    results[team] = None
        return results

    def prefetch_headshots(
        self,
        player_ids: Iterable[str],
        *,
        max_workers: int = 8,
        force_refresh: bool = False,
    ) -> dict[str, Image.Image | None]:
        """Concurrently fetch and cache headshots for multiple players."""
        unique = list(dict.fromkeys(player_ids))
        if not unique:
            return {}
        results: dict[str, Image.Image | None] = {}
        workers = max(1, min(max_workers, len(unique)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(self.get_headshot, pid, force_refresh): pid
                for pid in unique
            }
            for fut in as_completed(futures):
                pid = futures[fut]
                try:
                    results[pid] = fut.result()
                except Exception:
                    results[pid] = None
        return results

    def clear_memory_cache(self, prefix: str | None = None) -> None:
        """Clear in-memory LRU cache entries (optionally matching *prefix*)."""
        with self._lock:
            if prefix is None:
                self._memory_cache.clear()
            else:
                to_drop = [k for k in self._memory_cache if k.startswith(prefix)]
                for key in to_drop:
                    del self._memory_cache[key]

    def clear_cache(self, asset_type: str | None = None) -> None:
        """Clear cached assets on disk and in memory."""
        dir_map = {
            "logos": (self.logos_dir, "logo:"),
            "headshots": (self.headshots_dir, "headshot:"),
            "wordmarks": (self.wordmarks_dir, "wordmark:"),
            "urls": (self.urls_dir, "url:"),
        }
        if asset_type is None:
            for dir_path, _ in dir_map.values():
                for file_path in dir_path.glob("*"):
                    if file_path.is_file():
                        file_path.unlink()
            self.clear_memory_cache()
            return

        if asset_type not in dir_map:
            msg = f"Invalid asset_type: {asset_type}"
            raise ValueError(msg)

        dir_path, prefix = dir_map[asset_type]
        for file_path in dir_path.glob("*"):
            if file_path.is_file():
                file_path.unlink()
        self.clear_memory_cache(prefix=prefix)

    def get_cache_info(self) -> dict[str, Any]:
        """Get statistics about disk and in-memory cached assets."""

        def count_files(directory: Path) -> int:
            return len([f for f in directory.glob("*") if f.is_file()])

        def get_directory_size(directory: Path) -> int:
            return sum(f.stat().st_size for f in directory.glob("*") if f.is_file())

        with self._lock:
            memory_items = len(self._memory_cache)

        return {
            "cache_dir": str(self.cache_dir),
            "logos_count": count_files(self.logos_dir),
            "headshots_count": count_files(self.headshots_dir),
            "wordmarks_count": count_files(self.wordmarks_dir),
            "urls_count": count_files(self.urls_dir),
            "memory_items": memory_items,
            "max_memory_items": self.max_memory_items,
            "total_size_bytes": (
                get_directory_size(self.logos_dir)
                + get_directory_size(self.headshots_dir)
                + get_directory_size(self.wordmarks_dir)
                + get_directory_size(self.urls_dir)
            ),
        }


# Modern alias matching the v1.0 architecture
AssetStore = NFLAssetManager
