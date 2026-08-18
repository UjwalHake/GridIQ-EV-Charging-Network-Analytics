import json
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
POI_DIR = PROJECT_ROOT / "02_Data" / "Raw" / "POIs"

FILES = [
    "malls_raw.json",
    "restaurants_raw.json",
    "offices_raw.json",
    "hotels_raw.json",
    "parking_raw.json",
]

for filename in FILES:

    filepath = POI_DIR / filename

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    elements = data.get("elements", [])

    named = sum(
        1
        for element in elements
        if (element.get("tags") or {}).get("name")
    )

    print("\n" + "=" * 60)
    print(filename)
    print("=" * 60)

    print("Records:", len(elements))
    print("Named:", named)
    print("Unnamed:", len(elements) - named)

    print("\nGeometry types:")

    geometry = Counter(
        element.get("type")
        for element in elements
    )

    for key, count in geometry.items():
        print(f"  {key}: {count}")

    print("\nTop tags:")

    tags = Counter()

    for element in elements:

        for key in (element.get("tags") or {}):
            tags[key] += 1

    for key, count in tags.most_common(12):
        print(f"  {key}: {count}")