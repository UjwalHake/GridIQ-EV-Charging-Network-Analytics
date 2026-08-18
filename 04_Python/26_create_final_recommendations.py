import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "gridiq_opportunity_score.csv"
)

SENSITIVITY_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "gridiq_sensitivity_summary.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "gridiq_final_recommendations.csv"
)


# ============================================================
# VERIFIED ZONE NAMES
# ============================================================

zone_names = {
    "PUNE_01": "Admin Ward 01 Aundh",
    "PUNE_02": "Admin Ward 02 Ghole Road",
    "PUNE_03": "Admin Ward 03 Kothrud Karveroad",
    "PUNE_04": "Admin Ward 04 Warje Karvenagar",
    "PUNE_05": "Admin Ward 05 Dhole Patil Rd",
    "PUNE_06": "Admin Ward 06 Yerawda - Sangamwadi",
    "PUNE_07": "Admin Ward 07 Nagar Road",
    "PUNE_08": "Admin Ward 08 KasbaVishrambaugwada",
    "PUNE_09": "Admin Ward 09 Tilak Road",
    "PUNE_10": "Admin Ward 10 Sahakarnagar",
    "PUNE_11": "Admin Ward 11 Bibwewadi",
    "PUNE_12": "Admin Ward 12 Bhavani Peth",
    "PUNE_13": "Admin Ward 13 Hadapsar",
    "PUNE_14": "Admin Ward 14 Dhankawadi",
    "PUNE_15": "Admin Ward 15 Kondhwa Wanavdi",
    "PCMC_54": "PCMC_54",
}


# ============================================================
# LOAD DATA
# ============================================================

df = pd.read_csv(INPUT_FILE)
sensitivity = pd.read_csv(SENSITIVITY_FILE)


# ============================================================
# SELECT FINAL RECOMMENDATIONS
# ============================================================

selected_ids = [
    "PUNE_02",
    "PUNE_05",
    "PUNE_07",
    "PUNE_03",
    "PCMC_54",
    "PUNE_01",
]

final = df[
    df["spatial_unit_id"].isin(selected_ids)
].copy()


# ============================================================
# ADD VERIFIED NAMES
# ============================================================

final["zone_name"] = (
    final["spatial_unit_id"]
    .map(zone_names)
    .fillna(final["spatial_unit_id"])
)


# ============================================================
# ROBUSTNESS INFORMATION
# ============================================================

sensitivity_cols = [
    "spatial_unit_id",
    "average_rank",
    "best_rank",
    "worst_rank",
    "top10_stability_pct",
]

final = final.merge(
    sensitivity[sensitivity_cols],
    on="spatial_unit_id",
    how="left"
)


# ============================================================
# RECOMMENDATION TYPE
# ============================================================

recommendation_type = {
    "PUNE_02": "High-confidence expansion priority",
    "PUNE_05": "High-confidence expansion priority",
    "PUNE_07": "High-confidence expansion priority",
    "PUNE_03": "High-confidence expansion priority",
    "PCMC_54": "PCMC relative priority",
    "PUNE_01": "Existing high-activity zone — assess utilization",
}

final["recommendation_type"] = (
    final["spatial_unit_id"]
    .map(recommendation_type)
)


# ============================================================
# BUSINESS RATIONALE
# ============================================================

rationale = {
    "PUNE_02": (
        "Highest opportunity score with strong accessibility, "
        "meaningful commercial activity and no spatially assigned "
        "DC station."
    ),

    "PUNE_05": (
        "Second-highest opportunity score with strong commercial "
        "activity and accessibility and no spatially assigned "
        "DC station."
    ),

    "PUNE_07": (
        "Strong accessibility and commercial activity with no "
        "spatially assigned DC station; remains stable across "
        "tested weighting scenarios."
    ),

    "PUNE_03": (
        "Strong accessibility and commercial activity with no "
        "spatially assigned DC station; remains stable across "
        "tested weighting scenarios."
    ),

    "PCMC_54": (
        "Highest-ranked PCMC zone in the current opportunity "
        "model, but not a robust overall top-10 opportunity."
    ),

    "PUNE_01": (
        "Very high commercial activity and accessibility, but "
        "four spatially assigned DC stations already exist; "
        "utilization should be assessed before additional capacity."
    ),
}

final["business_rationale"] = (
    final["spatial_unit_id"].map(rationale)
)


# ============================================================
# ROBUSTNESS STATUS
# ============================================================

def robustness_status(row):

    if row["spatial_unit_id"] in [
        "PUNE_02",
        "PUNE_05",
        "PUNE_07",
        "PUNE_03",
    ]:
        return "Robust — top 10 in 7/7 scenarios"

    if row["spatial_unit_id"] == "PCMC_54":
        return "Not robust overall — rank 14–15"

    if row["spatial_unit_id"] == "PUNE_01":
        return "Stable — top 10 in 7/7 scenarios"

    return "Not evaluated"


final["robustness_status"] = (
    final.apply(
        robustness_status,
        axis=1
    )
)


# ============================================================
# BUSINESS PRIORITY
# ============================================================

priority = {
    "PUNE_02": 1,
    "PUNE_05": 2,
    "PUNE_07": 3,
    "PUNE_03": 4,
    "PCMC_54": 5,
    "PUNE_01": 6,
}

final["business_priority"] = (
    final["spatial_unit_id"].map(priority)
)


# ============================================================
# FINAL OUTPUT
# ============================================================

columns = [
    "business_priority",
    "spatial_unit_id",
    "area",
    "zone_name",
    "opportunity_score",
    "dc_station_count",
    "commercial_raw",
    "accessibility_raw",
    "average_rank",
    "best_rank",
    "worst_rank",
    "top10_stability_pct",
    "recommendation_type",
    "robustness_status",
    "business_rationale",
]


final = (
    final[columns]
    .sort_values("business_priority")
)


final.to_csv(
    OUTPUT_FILE,
    index=False
)


# ============================================================
# REPORT
# ============================================================

print("\n" + "=" * 75)
print("GRIDIQ — FINAL RECOMMENDATIONS")
print("=" * 75)

print(
    final.to_string(index=False)
)

print("\nSaved:")
print(OUTPUT_FILE)