import json
import time
import requests
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "Raw" / "POIs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Different public Overpass instance
OVERPASS_URL = "https://overpass.private.coffee/api/interpreter"

# Only the four failed tiles
failed_tiles = {
    "office_tile_3": (18.575000, 73.710425, 18.721132, 73.837000),
    "office_tile_4": (18.575000, 73.837000, 18.721132, 73.962956),

    "parking_tile_1": (18.428829, 73.710425, 18.575000, 73.837000),
    "parking_tile_4": (18.575000, 73.837000, 18.721132, 73.962956),
}

queries = {
    "office": 'nwr["office"]',
    "parking": 'nwr["amenity"="parking"]',
}


def query_overpass(tag_query, bbox):

    south, west, north, east = bbox

    query = f"""
    [out:json][timeout:180];

    (
        {tag_query}({south},{west},{north},{east});
    );

    out center tags;
    """

    response = requests.post(
        OVERPASS_URL,
        data=query,
        headers={
            "User-Agent": "GridIQ-EV-Charging-Analysis/1.0"
        },
        timeout=240,
    )

    response.raise_for_status()

    return response.json()


# ------------------------------------------------------------
# Load existing partial files
# ------------------------------------------------------------

existing = {}

for category in ["offices", "parking"]:

    filepath = OUTPUT_DIR / f"{category}_raw.json"

    with open(filepath, "r", encoding="utf-8") as file:
        data = json.load(file)

    elements = data.get("elements", [])

    existing[category] = {
        (element.get("type"), element.get("id")): element
        for element in elements
    }

    print(
        f"{category}: existing records = "
        f"{len(existing[category])}"
    )


# ------------------------------------------------------------
# Recover failed tiles
# ------------------------------------------------------------

for tile_name, bbox in failed_tiles.items():

    category = (
        "offices"
        if tile_name.startswith("office")
        else "parking"
    )

    print("\n" + "=" * 55)
    print(f"Recovering {tile_name}")
    print("=" * 55)

    try:

        data = query_overpass(
            queries[
                "office" if category == "offices"
                else "parking"
            ],
            bbox
        )

        elements = data.get("elements", [])

        print(f"Records downloaded: {len(elements)}")

        for element in elements:

            key = (
                element.get("type"),
                element.get("id")
            )

            existing[category][key] = element

        print(
            f"{category} total after recovery: "
            f"{len(existing[category])}"
        )

    except Exception as error:

        print(f"FAILED: {error}")

    # Wait between requests
    time.sleep(20)


# ------------------------------------------------------------
# Save combined files
# ------------------------------------------------------------

for category in ["offices", "parking"]:

    output_file = OUTPUT_DIR / f"{category}_raw.json"

    output_data = {
        "version": 0.6,
        "generator": "GridIQ",
        "elements": list(existing[category].values()),
    }

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output_data,
            file,
            indent=2,
            ensure_ascii=False
        )

    print(
        f"\nSaved {len(existing[category])} "
        f"{category} records."
    )


print("\n" + "=" * 55)
print("RECOVERY COMPLETE")
print("=" * 55)