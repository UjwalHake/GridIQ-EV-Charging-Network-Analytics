import json
import csv
from pathlib import Path

# ============================================================
# GRIDIQ — DEMAND ALLOCATION MODEL
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PUNE_EV = 4512
PCMC_EV = 2317
TOTAL_EV = PUNE_EV + PCMC_EV

PCMC_FILE = PROJECT_ROOT / "02_Data/Processed/PCMC_Wards_Corrected.geojson"
PUNE_FILE = PROJECT_ROOT / "02_Data/Raw/Boundaries/pune-admin-wards_2017.geojson"
OUTPUT_FILE = PROJECT_ROOT / "02_Data/Processed/demand_allocation.csv"


def load_geojson(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_population(properties):
    """
    Try to find an existing population field.
    We do NOT create or invent population values.
    """

    possible_fields = [
        "population",
        "Population",
        "total_population",
        "Total Population",
        "TOTAL_POPULATION",
        "POPULATION",
        "pop",
        "Pop",
    ]

    for field in possible_fields:
        if field in properties:
            value = properties[field]

            try:
                return float(value)
            except (ValueError, TypeError):
                pass

    return None


def process_area(file_path, area_name, ev_total):
    data = load_geojson(file_path)

    features = data.get("features", [])

    print(f"\n{area_name}")
    print("-" * 50)
    print(f"Features: {len(features)}")

    records = []

    population_available = 0

    for i, feature in enumerate(features, start=1):

        properties = feature.get("properties", {})

        population = get_population(properties)

        if population is not None:
            population_available += 1

        ward_name = (
            properties.get("ward_name")
            or properties.get("Ward_Name")
            or properties.get("WARD_NAME")
            or properties.get("name")
            or properties.get("Name")
            or f"Ward_{i}"
        )

        records.append({
            "area": area_name,
            "ward": ward_name,
            "population": population
        })

    print(f"Population available: {population_available}/{len(features)}")

    return records


# ------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------

pune_records = process_area(
    PUNE_FILE,
    "Pune",
    PUNE_EV
)

pcmc_records = process_area(
    PCMC_FILE,
    "PCMC",
    PCMC_EV
)

all_records = pune_records + pcmc_records


# ------------------------------------------------------------
# CHECK POPULATION DATA
# ------------------------------------------------------------

valid_population = [
    r for r in all_records
    if r["population"] is not None and r["population"] > 0
]

print("\n" + "=" * 60)
print("GRIDIQ — DEMAND ALLOCATION CHECK")
print("=" * 60)

print(f"Total wards/features: {len(all_records)}")
print(f"Wards with population: {len(valid_population)}")


if len(valid_population) == 0:

    print("\nWARNING:")
    print("No population field was found in the boundary files.")
    print("DO NOT allocate EV registrations yet.")
    print("We need to join the Pune/PCMC population dataset first.")

    raise SystemExit(1)


# ------------------------------------------------------------
# AREA-WISE POPULATION
# ------------------------------------------------------------

pune_pop = sum(
    r["population"]
    for r in pune_records
    if r["population"] is not None
)

pcmc_pop = sum(
    r["population"]
    for r in pcmc_records
    if r["population"] is not None
)

print(f"\nPune population available: {pune_pop:,.0f}")
print(f"PCMC population available: {pcmc_pop:,.0f}")


# ------------------------------------------------------------
# ALLOCATE EV DEMAND BY POPULATION
# ------------------------------------------------------------

for record in pune_records:

    if pune_pop > 0 and record["population"] is not None:
        record["ev_demand_estimate"] = (
            record["population"] / pune_pop
        ) * PUNE_EV

    else:
        record["ev_demand_estimate"] = None


for record in pcmc_records:

    if pcmc_pop > 0 and record["population"] is not None:
        record["ev_demand_estimate"] = (
            record["population"] / pcmc_pop
        ) * PCMC_EV

    else:
        record["ev_demand_estimate"] = None


# ------------------------------------------------------------
# SAVE
# ------------------------------------------------------------

fields = [
    "area",
    "ward",
    "population",
    "ev_demand_estimate"
]

with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as f:

    writer = csv.DictWriter(f, fieldnames=fields)

    writer.writeheader()

    for record in all_records:
        writer.writerow(record)


# ------------------------------------------------------------
# VALIDATION
# ------------------------------------------------------------

pune_allocated = sum(
    r["ev_demand_estimate"]
    for r in pune_records
    if r["ev_demand_estimate"] is not None
)

pcmc_allocated = sum(
    r["ev_demand_estimate"]
    for r in pcmc_records
    if r["ev_demand_estimate"] is not None
)

print("\n" + "=" * 60)
print("EV DEMAND ALLOCATION")
print("=" * 60)

print(f"Pune source EV demand:       {PUNE_EV:,}")
print(f"Pune allocated demand:       {pune_allocated:,.2f}")

print(f"\nPCMC source EV demand:       {PCMC_EV:,}")
print(f"PCMC allocated demand:       {pcmc_allocated:,.2f}")

print(f"\nTotal source EV demand:      {TOTAL_EV:,}")
print(
    f"Total allocated demand:      "
    f"{pune_allocated + pcmc_allocated:,.2f}"
)

print(f"\nSaved to:")
print(OUTPUT_FILE)