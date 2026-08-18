import json
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
POI_DIR = PROJECT_ROOT / "02_Data" / "Raw" / "POIs"

FILES = [
    "restaurants_raw.json",
    "hotels_raw.json",
]


for filename in FILES:

    filepath = POI_DIR / filename

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    elements = data.get("elements", [])

    print("\n" + "=" * 55)
    print(filename)
    print("=" * 55)

    print("Records:", len(elements))

    named = 0
    unnamed = 0

    for element in elements:

        tags = element.get("tags", {})

        if tags.get("name"):
            named += 1
        else:
            unnamed += 1

    print("Named:", named)
    print("Unnamed:", unnamed)

    print("\nTop tags:")

    tag_counter = Counter()

    for element in elements:

        tags = element.get("tags", {})

        for key in tags:
            tag_counter[key] += 1

    for tag, count in tag_counter.most_common(15):
        print(f"  {tag}: {count}")