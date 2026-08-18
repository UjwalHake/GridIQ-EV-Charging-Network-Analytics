import json
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parent.parent

FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Raw"
    / "Roads"
    / "major_roads_raw.json"
)

with open(FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

elements = data.get("elements", [])

highways = Counter()

for element in elements:

    tags = element.get("tags") or {}

    if tags.get("highway"):
        highways[tags["highway"]] += 1

print("\n" + "=" * 50)
print("GRIDIQ — ROAD INSPECTION")
print("=" * 50)

print("Total road records:", len(elements))

print("\nRoad classes:")

for road_type, count in highways.most_common():
    print(f"{road_type:12}: {count}")