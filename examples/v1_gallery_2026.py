"""Generate 2026 showcase charts and tables using nflplotpy v1.0 recipes.

Uses live ``nflreadpy`` data when available and falls back to realistic sample
data when run with ``--offline`` or without network access.

Usage:
    python examples/v1_gallery_2026.py [--season 2026] [--out examples/gallery_2026] [--offline]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import polars as pl

import nflplotpy as nflplot


def _load_or_sample_team_epa(season: int, offline: bool) -> pl.DataFrame:
    if not offline:
        try:
            import nflreadpy as nfl

            pbp = nfl.load_pbp(season)
            off = (
                pbp.filter(pl.col("posteam").is_not_null() & pl.col("epa").is_not_null())
                .group_by("posteam")
                .agg(pl.col("epa").mean().alias("off_epa"))
                .rename({"posteam": "team"})
            )
            defn = (
                pbp.filter(pl.col("defteam").is_not_null() & pl.col("epa").is_not_null())
                .group_by("defteam")
                .agg(pl.col("epa").mean().alias("def_epa"))
                .rename({"defteam": "team"})
            )
            return off.join(defn, on="team", how="inner")
        except Exception as exc:
            print(f"Could not fetch live {season} data ({exc}); using sample data.")

    teams = nflplot.get_team_registry().all_teams()
    rng = np.random.default_rng(season)
    return pl.DataFrame(
        {
            "team": teams,
            "off_epa": np.round(rng.normal(0.0, 0.09, len(teams)), 3).tolist(),
            "def_epa": np.round(rng.normal(0.0, 0.08, len(teams)), 3).tolist(),
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate nflplotpy v1.0 gallery.")
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--out", type=Path, default=Path("examples/gallery_2026"))
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    epa = _load_or_sample_team_epa(args.season, offline=args.offline)

    # 1. Dark-mode EPA scatter with diagonal iso-lines & logo repulsion
    fig, _ = epa.nflplot.epa_scatter(
        repel=True,
        dark_mode=True,
        title=f"{args.season} NFL Team Efficiency",
        subtitle="Offensive vs. Defensive EPA per play (dashed lines = constant net EPA)",
        author="nflplotpy",
    )
    fig.savefig(args.out / "epa_scatter_dark.png", dpi=180)
    plt.close(fig)

    # 2. Visual team tiers (ranked by net EPA)
    ranked = epa.with_columns((pl.col("off_epa") - pl.col("def_epa")).alias("net_epa")).sort(
        "net_epa", descending=True
    )
    tier_labels = ["Tier 1: Contenders", "Tier 2: Playoff Mix", "Tier 3: Bubble", "Tier 4: Rebuilding"]
    teams_sorted = ranked["team"].to_list()
    tiers = {label: teams_sorted[i * 8 : (i + 1) * 8] for i, label in enumerate(tier_labels)}
    fig, _ = nflplot.plot_team_tiers(
        tiers,
        dark_mode=True,
        title=f"{args.season} NFL Net-EPA Tiers",
        subtitle="Ordered left-to-right within each tier",
        author="nflplotpy",
    )
    fig.savefig(args.out / "team_tiers_dark.png", dpi=180)
    plt.close(fig)

    # 3. Logo-tipped lollipop of net EPA
    fig, _ = ranked.nflplot.team_lollipop(
        "net_epa",
        show_values=True,
        dark_mode=True,
        title=f"{args.season} Net EPA per Play",
        author="nflplotpy",
    )
    fig.savefig(args.out / "net_epa_lollipop.png", dpi=180)
    plt.close(fig)

    # 4. Interactive Plotly EPA scatter
    pfig = epa.nflplot.epa_scatter(
        backend="plotly",
        dark_mode=True,
        title=f"{args.season} NFL Team Efficiency (Interactive)",
        author="nflplotpy",
    )
    pfig.write_html(args.out / "epa_scatter_interactive.html")

    # 5. Matchup field canvas (with clash-resolved end zones: KC vs SF)
    fig, _ = nflplot.create_nfl_field(home_team="KC", away_team="SF")
    fig.savefig(args.out / "field_kc_vs_sf.png", dpi=150)
    plt.close(fig)

    print(f"Gallery written to {args.out}")


if __name__ == "__main__":
    main()
