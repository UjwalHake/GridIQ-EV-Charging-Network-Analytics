import json
import csv
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

POI_DIR = PROJECT_ROOT / "02_Data" / "Raw" / "POIs"

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "Processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "pois_clean_partial.csv"


FILES = {
    "malls_raw.json": "mall",
    "restaurants_raw.json": "restaurant",
    "hotels_raw.json": "hotel",
}


def get_location(element):

    # Node
    if element.get("type") == "node":
        return (
            element.get("lat"),
            element.get("lon")
        )

    # Way / Relation
    center = element.get("center") or {}

    return (
        center.get("lat"),
        center.get("lon")
    )


rows = []


for filename, category in FILES.items():

    filepath = POI_DIR / filename

    with open(filepath, "r", encoding="utf-8") as file:
        data = json.load(file)

    for element in data.get("elements", []):

        tags = element.get("tags") or {}

        latitude, longitude = get_location(element)

        if latitude is None or longitude is None:
            continue

        rows.append({
            "osm_type": element.get("type"),
            "osm_id": element.get("id"),
            "category": category,
            "name": tags.get("name"),
            "latitude": latitude,
            "longitude": longitude,
            "website": tags.get("website"),
            "phone": tags.get("phone"),
            "opening_hours": tags.get("opening_hours"),
            "operator": tags.get("operator"),
            "cuisine": tags.get("cuisine"),
        })


fields = [
    "osm_type",
    "osm_id",
    "category",
    "name",
    "latitude",
    "longitude",
    "website",
    "phone",
    "opening_hours",
    "operator",
    "cuisine",
]


with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fields
    )

    writer.writeheader()
    writer.writerows(rows)


print("\nGRIDIQ — PARTIAL POI PROCESSING")
print("=" * 50)

print(f"Records processed: {len(rows)}")

for category in sorted(
    set(row["category"] for row in rows)
):
    count = sum(
        1
        for row in rows
        if row["category"] == category
    )

    print(f"{category:15}: {count}")

print("\nSaved to:")
print(OUTPUT_FILE)