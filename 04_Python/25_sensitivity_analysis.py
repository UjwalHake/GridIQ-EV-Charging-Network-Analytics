import pandas as pd
from pathlib import Path
from itertools import product


# ============================================================
# GRIDIQ — OPPORTUNITY SCORE SENSITIVITY ANALYSIS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "gridiq_opportunity_score.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "gridiq_sensitivity_results.csv"
)

SUMMARY_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "gridiq_sensitivity_summary.csv"
)


# ------------------------------------------------------------
# Load data
# ------------------------------------------------------------

df = pd.read_csv(INPUT_FILE)


# ------------------------------------------------------------
# Weight scenarios
#
# Base:
# Commercial = 40%
# Accessibility = 35%
# Supply Gap = 25%
#
# Test reasonable variations around the base.
# ------------------------------------------------------------

scenarios = []

for commercial, accessibility, supply_gap in product(
    [0.35, 0.40, 0.45],
    [0.30, 0.35, 0.40],
    [0.20, 0.25, 0.30]
):

    if abs(
        commercial
        + accessibility
        + supply_gap
        - 1.0
    ) < 0.0001:

        scenarios.append({
            "commercial_weight": commercial,
            "accessibility_weight": accessibility,
            "supply_gap_weight": supply_gap
        })


print("\n" + "=" * 70)
print("GRIDIQ — SENSITIVITY ANALYSIS")
print("=" * 70)

print(
    "Scenarios tested:",
    len(scenarios)
)


# ------------------------------------------------------------
# Calculate scenario rankings
# ------------------------------------------------------------

results = []

for scenario_id, scenario in enumerate(
    scenarios,
    start=1
):

    score = (
        df["commercial_score"]
        * scenario["commercial_weight"]
        + df["accessibility_score"]
        * scenario["accessibility_weight"]
        + df["supply_gap_score"]
        * scenario["supply_gap_weight"]
    )

    temp = df[
        [
            "spatial_unit_id",
            "area"
        ]
    ].copy()

    temp["scenario_id"] = scenario_id

    temp["commercial_weight"] = (
        scenario["commercial_weight"]
    )

    temp["accessibility_weight"] = (
        scenario["accessibility_weight"]
    )

    temp["supply_gap_weight"] = (
        scenario["supply_gap_weight"]
    )

    temp["scenario_score"] = score

    temp["scenario_rank"] = (
        temp["scenario_score"]
        .rank(
            ascending=False,
            method="min"
        )
        .astype(int)
    )

    results.append(temp)


results = pd.concat(
    results,
    ignore_index=True
)


# ------------------------------------------------------------
# Save detailed results
# ------------------------------------------------------------

results.to_csv(
    OUTPUT_FILE,
    index=False
)


# ------------------------------------------------------------
# Priority-zone stability
# ------------------------------------------------------------

priority_zones = [
    "PUNE_02",
    "PUNE_05",
    "PUNE_07",
    "PUNE_03",
    "PCMC_54",
]


priority_results = results[
    results["spatial_unit_id"].isin(
        priority_zones
    )
].copy()


summary = (
    priority_results
    .groupby("spatial_unit_id")
    .agg(
        scenarios_tested=(
            "scenario_id",
            "count"
        ),
        average_rank=(
            "scenario_rank",
            "mean"
        ),
        best_rank=(
            "scenario_rank",
            "min"
        ),
        worst_rank=(
            "scenario_rank",
            "max"
        ),
        average_score=(
            "scenario_score",
            "mean"
        ),
    )
    .reset_index()
)


# ------------------------------------------------------------
# Top-10 stability
# ------------------------------------------------------------

top10_count = (
    results
    .assign(
        top10=lambda x:
        x["scenario_rank"] <= 10
    )
    .groupby("spatial_unit_id")["top10"]
    .sum()
    .reset_index(
        name="times_in_top10"
    )
)

top10_count["top10_stability_pct"] = (
    top10_count["times_in_top10"]
    / len(scenarios)
    * 100
)

summary = summary.merge(
    top10_count,
    on="spatial_unit_id",
    how="left"
)

summary = summary.sort_values(
    "average_rank"
)


summary.to_csv(
    SUMMARY_FILE,
    index=False
)


# ------------------------------------------------------------
# Print results
# ------------------------------------------------------------

print("\nPriority-zone stability:")
print(
    summary.to_string(index=False)
)


print("\n" + "=" * 70)
print("TOP 10 MOST STABLE ZONES")
print("=" * 70)

print(
    top10_count
    .sort_values(
        "top10_stability_pct",
        ascending=False
    )
    .head(10)
    .to_string(index=False)
)


print("\nSaved detailed results:")
print(OUTPUT_FILE)

print("\nSaved summary:")
print(SUMMARY_FILE)