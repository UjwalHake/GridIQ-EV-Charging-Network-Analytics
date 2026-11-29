"""Wide scenario sensitivity, Monte Carlo robustness, and cross-unit stability analysis."""

from itertools import product
import numpy as np
import pandas as pd

from .config import (
    MONTE_CARLO_ALPHA,
    MONTE_CARLO_RUNS,
    MONTE_CARLO_SEED,
    WIDE_SENSITIVITY_GRID,
)


def generate_weight_scenarios() -> list[dict[str, float]]:
    """
    Generate wide deterministic weight combinations spanning 10% to 80%
    per driver across the full simplex (summing to 1.0).
    """
    scenarios = []
    for w_comm, w_acc, w_gap in product(
        WIDE_SENSITIVITY_GRID,
        WIDE_SENSITIVITY_GRID,
        WIDE_SENSITIVITY_GRID,
    ):
        if abs((w_comm + w_acc + w_gap) - 1.0) < 1e-6:
            scenarios.append(
                {
                    "commercial_weight": round(w_comm, 4),
                    "accessibility_weight": round(w_acc, 4),
                    "supply_gap_weight": round(w_gap, 4),
                }
            )
    return scenarios


def run_monte_carlo_weights(
    scores_df: pd.DataFrame,
    n_runs: int = MONTE_CARLO_RUNS,
    seed: int = MONTE_CARLO_SEED,
    alpha: tuple[float, float, float] = MONTE_CARLO_ALPHA,
) -> pd.DataFrame:
    """
    Evaluate all Pune wards across `n_runs` Dirichlet-sampled weight combinations
    to measure genuine rank uncertainty under wide subjective preferences.
    """
    rng = np.random.default_rng(seed)
    weights = rng.dirichlet(alpha, size=n_runs)  # shape: (n_runs, 3)

    driver_matrix = scores_df[
        ["commercial_score", "accessibility_score", "supply_gap_score"]
    ].to_numpy(dtype=float)
    sim_scores = driver_matrix @ weights.T  # shape: (n_wards, n_runs)

    # Break exact ties deterministically by spatial_unit_id ascending order
    ids = scores_df["spatial_unit_id"].tolist()
    n_wards = len(ids)
    ranks = np.empty((n_wards, n_runs), dtype=int)

    for run_idx in range(n_runs):
        run_col = sim_scores[:, run_idx]
        order = sorted(range(n_wards), key=lambda i: (-round(run_col[i], 8), ids[i]))
        for rank_pos, ward_idx in enumerate(order, start=1):
            ranks[ward_idx, run_idx] = rank_pos

    return pd.DataFrame(
        {
            "spatial_unit_id": ids,
            "mc_runs": n_runs,
            "mc_avg_rank": ranks.mean(axis=1).round(2),
            "mc_best_rank": ranks.min(axis=1).astype(int),
            "mc_worst_rank": ranks.max(axis=1).astype(int),
            "rank_spread": (ranks.max(axis=1) - ranks.min(axis=1)).astype(int),
            "mc_top5_pct": ((ranks <= 5).mean(axis=1) * 100.0).round(2),
            "mc_top10_pct": ((ranks <= 10).mean(axis=1) * 100.0).round(2),
            "mc_avg_score": sim_scores.mean(axis=1).round(4),
        }
    )


def summarize_hex_overlap(
    scores_df: pd.DataFrame,
    hex_scores_df: pd.DataFrame | None,
) -> pd.DataFrame:
    """Summarize how many top equal-area hex cells fall inside each Pune ward."""
    base = scores_df[["spatial_unit_id"]].copy()
    if hex_scores_df is None or hex_scores_df.empty or "parent_ward_id" not in hex_scores_df.columns:
        base["hex_top10_hits"] = 0
        base["hex_top20_hits"] = 0
        base["hex_best_rank"] = pd.NA
        return base

    top10_hits = (
        hex_scores_df[hex_scores_df["rank"] <= 10]
        .groupby("parent_ward_id")["spatial_unit_id"]
        .count()
        .rename("hex_top10_hits")
    )
    top20_hits = (
        hex_scores_df[hex_scores_df["rank"] <= 20]
        .groupby("parent_ward_id")["spatial_unit_id"]
        .count()
        .rename("hex_top20_hits")
    )
    best_hex = (
        hex_scores_df.groupby("parent_ward_id")["rank"]
        .min()
        .rename("hex_best_rank")
    )

    out = (
        base.merge(top10_hits, left_on="spatial_unit_id", right_index=True, how="left")
        .merge(top20_hits, left_on="spatial_unit_id", right_index=True, how="left")
        .merge(best_hex, left_on="spatial_unit_id", right_index=True, how="left")
    )
    out["hex_top10_hits"] = out["hex_top10_hits"].fillna(0).astype(int)
    out["hex_top20_hits"] = out["hex_top20_hits"].fillna(0).astype(int)
    return out


def run_sensitivity_analysis(
    scores_df: pd.DataFrame,
    scenarios: list[dict[str, float]] | None = None,
    hex_scores_df: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Run wide deterministic scenario sweeps + 1,000-run Monte Carlo weights +
    alternative normalisation & hex-unit comparison across all 58 Pune wards.
    """
    if scenarios is None:
        scenarios = generate_weight_scenarios()

    if not scenarios:
        raise ValueError("Sensitivity analysis requires at least one weight scenario")

    detailed_frames = []
    for scenario_id, scenario in enumerate(scenarios, start=1):
        scenario_score = (
            scores_df["commercial_score"] * scenario["commercial_weight"]
            + scores_df["accessibility_score"] * scenario["accessibility_weight"]
            + scores_df["supply_gap_score"] * scenario["supply_gap_weight"]
        ).round(4)

        frame = scores_df[["spatial_unit_id", "ward_name", "area"]].copy()
        frame["scenario_id"] = scenario_id
        frame["commercial_weight"] = scenario["commercial_weight"]
        frame["accessibility_weight"] = scenario["accessibility_weight"]
        frame["supply_gap_weight"] = scenario["supply_gap_weight"]
        frame["scenario_score"] = scenario_score
        frame = frame.sort_values(
            ["scenario_score", "spatial_unit_id"],
            ascending=[False, True],
        ).reset_index(drop=True)
        frame["scenario_rank"] = frame.index + 1
        detailed_frames.append(frame)

    detailed_df = pd.concat(detailed_frames, ignore_index=True)

    wide_summary = (
        detailed_df.assign(
            in_top5=lambda d: d["scenario_rank"] <= 5,
            in_top10=lambda d: d["scenario_rank"] <= 10,
        )
        .groupby(["spatial_unit_id", "ward_name"], as_index=False)
        .agg(
            scenarios_tested=("scenario_id", "count"),
            wide_avg_rank=("scenario_rank", "mean"),
            wide_best_rank=("scenario_rank", "min"),
            wide_worst_rank=("scenario_rank", "max"),
            wide_top10_count=("in_top10", "sum"),
        )
    )
    wide_summary["wide_avg_rank"] = wide_summary["wide_avg_rank"].round(2)
    wide_summary["wide_top10_pct"] = (
        wide_summary["wide_top10_count"] / wide_summary["scenarios_tested"] * 100.0
    ).round(2)

    mc_df = run_monte_carlo_weights(scores_df)
    hex_df = summarize_hex_overlap(scores_df, hex_scores_df)

    alt_cols = scores_df[
        [
            "spatial_unit_id",
            "rank",
            "pct_norm_rank",
            "decorr_rank",
            "enriched_supply_rank",
        ]
    ].rename(columns={"rank": "baseline_rank"})

    summary_df = (
        wide_summary.merge(mc_df, on="spatial_unit_id", how="left")
        .merge(alt_cols, on="spatial_unit_id", how="left")
        .merge(hex_df, on="spatial_unit_id", how="left")
        .sort_values(["baseline_rank", "spatial_unit_id"])
        .reset_index(drop=True)
    )

    # Expose backward-compatible summary column aliases driven by Monte Carlo
    summary_df["average_rank"] = summary_df["mc_avg_rank"]
    summary_df["best_rank"] = summary_df["mc_best_rank"]
    summary_df["worst_rank"] = summary_df["mc_worst_rank"]
    summary_df["average_score"] = summary_df["mc_avg_score"]
    summary_df["times_in_top10"] = (
        (summary_df["mc_top10_pct"] / 100.0 * summary_df["mc_runs"]).round().astype(int)
    )
    summary_df["top10_stability_pct"] = summary_df["mc_top10_pct"]
    return detailed_df, summary_df
