"""Generate 2026 showcase charts, animations, and tables using nflplotpy v1.0.

Uses live ``nflreadpy`` data (2025 full season for historical comparisons,
2026 current season through the latest available week) and falls back to
realistic sample data when run with ``--offline`` or without network access.

Usage:
    python examples/v1_gallery_2026.py [--season 2026] [--prev-season 2025] [--out examples/gallery_2026] [--offline]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import polars as pl
from PIL import Image

import nflplotpy as nflplot
from nflplotpy.core.logos import get_asset_manager
from nflplotpy.core.transforms import ImageTransform, apply_transform


def _compute_team_epa(pbp: pl.DataFrame) -> pl.DataFrame:
    """Aggregate offensive, defensive, and net EPA per play from a PBP frame."""
    reg = pbp.filter(pl.col("season_type") == "REG") if "season_type" in pbp.columns else pbp
    off = (
        reg.filter(pl.col("posteam").is_not_null() & pl.col("epa").is_not_null())
        .group_by("posteam")
        .agg(pl.col("epa").mean().alias("off_epa"))
        .rename({"posteam": "team"})
    )
    defn = (
        reg.filter(pl.col("defteam").is_not_null() & pl.col("epa").is_not_null())
        .group_by("defteam")
        .agg(pl.col("epa").mean().alias("def_epa"))
        .rename({"defteam": "team"})
    )
    return off.join(defn, on="team", how="inner").with_columns(
        (pl.col("off_epa") - pl.col("def_epa")).alias("net_epa")
    )


def _sample_team_epa(seed: int) -> pl.DataFrame:
    teams = nflplot.get_team_registry().all_teams()
    rng = np.random.default_rng(seed)
    off = np.round(rng.normal(0.0, 0.085, len(teams)), 3)
    defn = np.round(rng.normal(0.0, 0.075, len(teams)), 3)
    return pl.DataFrame(
        {
            "team": teams,
            "off_epa": off.tolist(),
            "def_epa": defn.tolist(),
            "net_epa": np.round(off - defn, 3).tolist(),
        }
    )


def _load_pbp(season: int, offline: bool) -> pl.DataFrame | None:
    if offline:
        return None
    try:
        import nflreadpy as nfl

        return nfl.load_pbp(season)
    except Exception as exc:
        print(f"Could not fetch live {season} PBP ({exc}); using sample data.")
        return None


def _compute_weekly_cumulative(pbp: pl.DataFrame, max_week: int) -> pl.DataFrame:
    """Compute cumulative offensive, defensive, net EPA, and league rank by week."""
    reg = pbp.filter(
        (pl.col("season_type") == "REG") if "season_type" in pbp.columns else pl.lit(True)
    )
    frames = []
    for wk in range(1, max_week + 1):
        sub = _compute_team_epa(reg.filter(pl.col("week") <= wk)).with_columns(
            pl.lit(wk).alias("week"),
            pl.col("net_epa").rank(method="ordinal", descending=True).cast(pl.Int64).alias("rank"),
        )
        frames.append(sub)
    return pl.concat(frames)


def _sample_weekly_cumulative(seed: int, n_weeks: int = 12) -> pl.DataFrame:
    teams = nflplot.get_team_registry().all_teams()
    rng = np.random.default_rng(seed)
    off_state = rng.normal(0.0, 0.06, len(teams))
    def_state = rng.normal(0.0, 0.06, len(teams))
    rows = []
    for wk in range(1, n_weeks + 1):
        off_state = off_state * 0.88 + rng.normal(0.0, 0.03, len(teams))
        def_state = def_state * 0.88 + rng.normal(0.0, 0.03, len(teams))
        net = off_state - def_state
        ranks = (-net).argsort().argsort() + 1
        for i, team in enumerate(teams):
            rows.append(
                {
                    "week": wk,
                    "team": team,
                    "off_epa": float(off_state[i]),
                    "def_epa": float(def_state[i]),
                    "net_epa": float(net[i]),
                    "rank": int(ranks[i]),
                }
            )
    return pl.DataFrame(rows)


def _pick_exciting_game(pbp: pl.DataFrame | None) -> tuple[pl.DataFrame, str, str, str]:
    """Select a high-drama completed game (most WP swings) for the WP chart."""
    if pbp is not None and {"game_id", "home_team", "away_team", "home_wp"}.issubset(pbp.columns):
        reg = pbp.filter(
            ((pl.col("season_type") == "REG") if "season_type" in pbp.columns else pl.lit(True))
            & pl.col("home_wp").is_not_null()
        )
        swings = (
            reg.sort(["game_id", "play_id"])
            .with_columns(
                (pl.col("home_wp") - pl.col("home_wp").shift(1).over("game_id"))
                .abs()
                .alias("delta")
            )
            .group_by(["game_id", "home_team", "away_team", "week"])
            .agg(pl.col("delta").sum().alias("total_swing"), pl.len().alias("n_plays"))
            .filter(pl.col("n_plays") >= 100)
            .sort("total_swing", descending=True)
        )
        if len(swings) > 0:
            top = swings.row(0, named=True)
            gid = top["game_id"]
            home, away, wk = top["home_team"], top["away_team"], int(top["week"])
            game = (
                reg.filter(pl.col("game_id") == gid)
                .sort("play_id")
                .with_row_index("play_number", offset=1)
                .with_columns(
                    pl.when(
                        (pl.col("touchdown") == 1)
                        | (pl.col("field_goal_result") == "made")
                        | (pl.col("safety") == 1)
                    )
                    .then(pl.col("posteam"))
                    .otherwise(None)
                    .alias("scoring_team")
                )
                .select(["play_number", "home_wp", "scoring_team"])
            )
            label = f"Week {wk}: {away} @ {home}"
            return game, home, away, label

    # Offline fallback
    rng = np.random.default_rng(2026)
    n = 140
    steps = rng.normal(0.0, 0.045, n)
    wp = np.clip(0.5 + np.cumsum(steps), 0.03, 0.97)
    wp[-1] = 0.98
    scoring = [None] * n
    for idx, t in [(18, "BUF"), (42, "KC"), (74, "BUF"), (102, "KC"), (129, "KC")]:
        scoring[idx] = t
    return (
        pl.DataFrame({"play_number": list(range(1, n + 1)), "home_wp": wp.tolist(), "scoring_team": scoring}),
        "KC",
        "BUF",
        "Sample Game: BUF @ KC",
    )


def _build_qb_leaders(pbp: pl.DataFrame | None) -> pd.DataFrame:
    """Build top-10 QB efficiency table for the Great Tables example."""
    if pbp is not None and {
        "passer_player_id",
        "passer_player_name",
        "posteam",
        "epa",
        "complete_pass",
        "pass_attempt",
        "sack",
    }.issubset(pbp.columns):
        reg = pbp.filter(
            ((pl.col("season_type") == "REG") if "season_type" in pbp.columns else pl.lit(True))
            & pl.col("passer_player_id").is_not_null()
            & pl.col("epa").is_not_null()
            & ((pl.col("pass_attempt") == 1) | (pl.col("sack") == 1))
        )
        qbs = (
            reg.group_by(["passer_player_id", "posteam"])
            .agg(
                pl.col("passer_player_name").last().alias("player"),
                pl.len().alias("dropbacks"),
                pl.col("epa").mean().alias("epa_per_db"),
                (pl.col("complete_pass").sum() / pl.col("pass_attempt").sum()).alias("comp_pct"),
                pl.col("success").mean().alias("success_rate"),
            )
            .filter(pl.col("dropbacks") >= 150)
            .sort("epa_per_db", descending=True)
            .head(10)
            .rename({"passer_player_id": "gsis_id", "posteam": "team"})
        )
        if len(qbs) >= 5:
            df = pd.DataFrame(qbs.to_dicts())
            df["pos"] = "QB"
            df["epa_per_db"] = df["epa_per_db"].round(3)
            return df[["player", "gsis_id", "team", "pos", "dropbacks", "epa_per_db", "comp_pct", "success_rate"]]

    return pd.DataFrame(
        {
            "player": ["J. Allen", "L. Jackson", "P. Mahomes", "J. Burrow", "J. Herbert"],
            "gsis_id": ["00-0034857", "00-0034796", "00-0033873", "00-0036442", "00-0036355"],
            "team": ["BUF", "BAL", "KC", "CIN", "LAC"],
            "pos": ["QB"] * 5,
            "dropbacks": [490, 465, 510, 520, 470],
            "epa_per_db": [0.24, 0.22, 0.19, 0.18, 0.15],
            "comp_pct": [0.668, 0.674, 0.681, 0.692, 0.659],
            "success_rate": [0.512, 0.504, 0.498, 0.491, 0.478],
        }
    )


def _save_image_transforms_showcase(out_path: Path) -> None:
    """Render a side-by-side showcase of ImageTransform capabilities."""
    manager = get_asset_manager()
    try:
        base_headshot = manager.get_headshot("3139477").convert("RGBA")
    except Exception:
        base_headshot = Image.new("RGBA", (220, 220), (180, 185, 195, 255))

    try:
        kc_logo = manager.get_logo("KC").convert("RGBA")
    except Exception:
        kc_logo = Image.new("RGBA", (120, 120), (227, 24, 55, 255))

    variants = [
        ("Original", ImageTransform()),
        ("Grayscale + Dim", ImageTransform(grayscale=True, alpha=0.55)),
        ("Team Tint", ImageTransform(tint="#e31837", tint_strength=0.45)),
        ("Circle + Border", ImageTransform(circle_crop=True, border_color="#e31837", border_width=14)),
        (
            "Circle + Team Badge",
            ImageTransform(
                circle_crop=True,
                border_color="#ffb612",
                border_width=12,
                badge=kc_logo,
                badge_scale=0.38,
                badge_position="bottom_right",
            ),
        ),
    ]

    fig, axes = plt.subplots(1, len(variants), figsize=(12.5, 3.3), facecolor="#0f1419")
    for ax, (label, tf) in zip(axes, variants):
        img = apply_transform(base_headshot, tf)
        ax.imshow(img)
        ax.set_title(label, color="#f0f4f8", fontsize=11, fontweight="bold", pad=10)
        ax.set_facecolor("#0f1419")
        ax.axis("off")

    fig.suptitle(
        "nflplotpy ImageTransform Showcase",
        color="#ffffff",
        fontsize=15,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    fig.savefig(out_path, dpi=140, facecolor="#0f1419", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate nflplotpy v1.0 gallery.")
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--prev-season", type=int, default=2025)
    parser.add_argument("--out", type=Path, default=Path("examples/gallery_2026"))
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    pbp_curr = _load_pbp(args.season, offline=args.offline)
    pbp_prev = _load_pbp(args.prev_season, offline=args.offline)

    epa_curr = _compute_team_epa(pbp_curr) if pbp_curr is not None else _sample_team_epa(args.season)
    epa_prev = _compute_team_epa(pbp_prev) if pbp_prev is not None else _sample_team_epa(args.prev_season)
    max_week = int(pbp_curr["week"].max()) if pbp_curr is not None else 12
    wk_label = f"Through Week {max_week}" if pbp_curr is not None else "Sample Data"

    # 1. Dark-mode EPA scatter with diagonal iso-lines & logo repulsion
    fig, _ = epa_curr.nflplot.epa_scatter(
        repel=True,
        dark_mode=True,
        xlabel="Offensive EPA per Play",
        ylabel="Defensive EPA per Play (lower is better)",
        title=f"{args.season} NFL Team Efficiency",
        subtitle=f"Offensive vs. Defensive EPA per play ({wk_label}; dashed = constant net EPA)",
        author="nflplotpy",
    )
    fig.savefig(args.out / "epa_scatter_dark.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # 2. Spotlight highlight scatter (top 4 net-EPA teams vs dimmed field)
    ranked = epa_curr.sort("net_epa", descending=True)
    top4 = ranked["team"].head(4).to_list()
    fig, _ = epa_curr.nflplot.epa_scatter(
        repel=True,
        highlight=top4,
        dark_mode=True,
        xlabel="Offensive EPA per Play",
        ylabel="Defensive EPA per Play (lower is better)",
        title=f"{args.season} Top-4 Contenders Spotlight",
        subtitle=f"Highlighting {', '.join(top4)} by net EPA per play ({wk_label})",
        author="nflplotpy",
    )
    fig.savefig(args.out / "epa_scatter_spotlight.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # 3. Visual team tiers (ranked by net EPA)
    tier_labels = [
        "Tier 1\nContenders",
        "Tier 2\nPlayoff Mix",
        "Tier 3\nBubble",
        "Tier 4\nRebuilding",
    ]
    teams_sorted = ranked["team"].to_list()
    tiers = {label: teams_sorted[i * 8 : (i + 1) * 8] for i, label in enumerate(tier_labels)}
    fig, _ = nflplot.plot_team_tiers(
        tiers,
        dark_mode=True,
        title=f"{args.season} NFL Net-EPA Tiers",
        subtitle=f"Ordered left-to-right within each tier ({wk_label})",
        author="nflplotpy",
    )
    fig.savefig(args.out / "team_tiers_dark.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # 4. Logo-tipped lollipop of net EPA
    fig, _ = ranked.nflplot.team_lollipop(
        "net_epa",
        show_values=True,
        xlabel="Net EPA per Play",
        dark_mode=True,
        title=f"{args.season} Net EPA per Play",
        subtitle=f"Offensive EPA minus Defensive EPA allowed ({wk_label})",
        author="nflplotpy",
    )
    fig.savefig(args.out / "net_epa_lollipop.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # 5. Year-over-year dumbbell (2025 full season -> 2026 current season)
    yoy = epa_prev.select(["team", pl.col("net_epa").alias("prev_epa")]).join(
        epa_curr.select(["team", pl.col("net_epa").alias("curr_epa")]),
        on="team",
        how="inner",
    )
    fig, _ = nflplot.plot_team_dumbbell(
        yoy,
        "prev_epa",
        "curr_epa",
        start_label=str(args.prev_season),
        end_label=str(args.season),
        xlabel="Net EPA per Play",
        dark_mode=True,
        title=f"Year-over-Year Net EPA Shift ({args.prev_season} → {args.season})",
        subtitle=f"{args.prev_season} regular season vs. {args.season} ({wk_label})",
        author="nflplotpy",
    )
    fig.savefig(args.out / "epa_dumbbell_2025_2026.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # 6. Weekly rank bump chart (NFC North, 2026)
    weekly = (
        _compute_weekly_cumulative(pbp_curr, max_week)
        if pbp_curr is not None
        else _sample_weekly_cumulative(args.season)
    )
    nfc_north = ["CHI", "DET", "GB", "MIN"]
    fig, _ = nflplot.plot_team_bump_chart(
        weekly.filter(pl.col("team").is_in(nfc_north)),
        dark_mode=True,
        title=f"{args.season} NFC North Net-EPA Rank Trajectory",
        subtitle=f"Cumulative league rank (1 = best), Weeks 1–{max_week}",
        xlabel="Week",
        ylabel="League Net-EPA Rank",
        author="nflplotpy",
    )
    fig.savefig(args.out / "bump_chart_2026.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # 7. Win probability chart (most dramatic 2026 game)
    game_df, home, away, game_label = _pick_exciting_game(pbp_curr)
    fig, _ = nflplot.plot_win_probability(
        game_df,
        home_team=home,
        away_team=away,
        scoring_team_col="scoring_team",
        dark_mode=True,
        title=f"{args.season} Win Probability — {game_label}",
        subtitle="Clash-resolved team colors with scoring-play markers",
        author="nflplotpy",
    )
    fig.savefig(args.out / "win_probability_2026.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # 8. Matchup field canvas (with clash-resolved end zones: KC vs SF)
    fig, _ = nflplot.create_nfl_field(home_team="KC", away_team="SF")
    fig.savefig(args.out / "field_kc_vs_sf.png", dpi=130, bbox_inches="tight")
    plt.close(fig)

    # 9. ImageTransform showcase
    _save_image_transforms_showcase(args.out / "image_transforms_showcase.png")

    # 10. Interactive Plotly EPA scatter (CDN Plotly JS to keep file compact)
    pfig = epa_curr.nflplot.epa_scatter(
        backend="plotly",
        dark_mode=True,
        title=f"{args.season} NFL Team Efficiency (Interactive)",
        author="nflplotpy",
    )
    pfig.write_html(args.out / "epa_scatter_interactive.html", include_plotlyjs="cdn")

    # 11. Animated Plotly weekly progression (NFC North + top 4)
    anim_teams = sorted(set(nfc_north + top4))
    afig = nflplot.plot_season_progression(
        weekly.filter(pl.col("team").is_in(anim_teams)),
        trail_length=3,
        invert_y=True,
        dark_mode=True,
        title=f"{args.season} Weekly EPA Progression (Interactive)",
        backend="plotly",
    )
    afig.write_html(args.out / "season_progression_2026.html", include_plotlyjs="cdn")

    # 12. Great Tables QB leaders (HTML; also PNG if nokap/gtsave works)
    try:
        from great_tables import GT

        from nflplotpy.tables import (
            fmt_nfl_player,
            fmt_pct_bar,
            save_nfl_table,
            style_nfl_table,
        )

        qb_df = _build_qb_leaders(pbp_curr)
        gt = GT(qb_df)
        gt = fmt_nfl_player(
            gt,
            "player",
            player_id_column="gsis_id",
            team_column="team",
            position_column="pos",
            dark_mode=True,
        )
        gt = fmt_pct_bar(gt, "comp_pct", team_column="team", dark_mode=True, domain=(0.55, 0.78))
        gt = fmt_pct_bar(gt, "success_rate", team_column="team", dark_mode=True, domain=(0.35, 0.60))
        gt = gt.cols_hide(columns=["gsis_id", "team", "pos"]).cols_label(
            player="Quarterback",
            dropbacks="Dropbacks",
            epa_per_db="EPA / DB",
            comp_pct="Comp %",
            success_rate="Success %",
        )
        gt = style_nfl_table(
            gt,
            title=f"{args.season} NFL QB Efficiency Leaders",
            subtitle=f"Min. 150 dropbacks ({wk_label})",
            dark_mode=True,
        )
        save_nfl_table(gt, args.out / "qb_leaders_table_2026.html")
        try:
            if hasattr(gt, "gtsave"):
                gt.gtsave(str(args.out / "qb_leaders_table_2026.png"))
            else:
                save_nfl_table(gt, args.out / "qb_leaders_table_2026.png")
        except Exception as png_exc:
            print(f"Saved HTML table; skipping PNG export ({png_exc}).")
    except ImportError:
        print("great-tables not installed; skipping QB leaders table.")

    print(f"Gallery written to {args.out}")


if __name__ == "__main__":
    main()
