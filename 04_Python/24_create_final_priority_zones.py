import pandas as pd
from pathlib import Path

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
    / "final_priority_zones.csv"
)


# Verified ward names
pune_names = {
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
}


df = pd.read_csv(INPUT_FILE)

# Final selected priorities
priority_ids = [
    "PUNE_02",
    "PUNE_05",
    "PUNE_07",
    "PUNE_03",
    "PCMC_54",
]

priority = df[
    df["spatial_unit_id"].isin(priority_ids)
].copy()


# Add verified names where available
priority["zone_name"] = priority["spatial_unit_id"].map(
    pune_names
)

priority["zone_name"] = priority["zone_name"].fillna(
    priority["spatial_unit_id"]
)


# Assign business priority
priority_order = {
    "PUNE_02": 1,
    "PUNE_05": 2,
    "PUNE_07": 3,
    "PUNE_03": 4,
    "PCMC_54": 5,
}

priority["priority"] = priority[
    "spatial_unit_id"
].map(priority_order)


# Business interpretation
strategy = {
    "PUNE_02": "Primary site investigation",
    "PUNE_05": "Primary site investigation",
    "PUNE_07": "Secondary expansion candidate",
    "PUNE_03": "Secondary expansion candidate",
    "PCMC_54": "PCMC priority candidate",
}

priority["recommended_strategy"] = priority[
    "spatial_unit_id"
].map(strategy)


# Final columns
final = priority[
    [
        "priority",
        "spatial_unit_id",
        "area",
        "zone_name",
        "opportunity_score",
        "dc_station_count",
        "commercial_raw",
        "accessibility_raw",
        "recommended_strategy",
    ]
].sort_values("priority")


final.to_csv(
    OUTPUT_FILE,
    index=False
)


print("\n" + "=" * 60)
print("GRIDIQ — FINAL PRIORITY ZONES")
print("=" * 60)

print(final.to_string(index=False))

print("\nSaved:")
print(OUTPUT_FILE)