import json
import time
import requests
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

ROAD_DIR = PROJECT_ROOT / "02_Data" / "Raw" / "Roads"
EXISTING_FILE = ROAD_DIR / "major_roads_raw.json"

OVERPASS_URL = "https://overpass.private.coffee/api/interpreter"

# Original failed Tile 1:
# 18.428829, 73.710425 -> 18.575000, 73.837000

# Split Tile 1 into 4 smaller tiles
tiles = [
    (18.428829, 73.710425, 18.502000, 73.773500),
    (18.428829, 73.773500, 18.502000, 73.837000),
    (18.502000, 73.710425, 18.575000, 73.773500),
    (18.502000, 73.773500, 18.575000, 73.837000),
]

road_types = [
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
]


def download_tile(bbox):

    south, west, north, east = bbox

    queries = "\n".join(
        f'way["highway"="{road}"]'
        f'({south},{west},{north},{east});'
        for road in road_types
    )

    query = f"""
    [out:json][timeout:180];

    (
        {queries}
    );

    out geom tags;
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
# Load existing Tiles 2–4
# ------------------------------------------------------------

print("Loading existing road dataset...")

with open(
    EXISTING_FILE,
    "r",
    encoding="utf-8"
) as file:

    existing_data = json.load(file)


all_roads = {}

for element in existing_data.get("elements", []):

    key = (
        element.get("type"),
        element.get("id")
    )

    all_roads[key] = element


print(
    "Existing unique roads:",
    len(all_roads)
)


# ------------------------------------------------------------
# Recover Tile 1
# ------------------------------------------------------------

print("\n" + "=" * 60)
print("GRIDIQ — ROAD TILE 1 RECOVERY")
print("=" * 60)

successful = 0
failed = 0

for i, bbox in enumerate(tiles, start=1):

    print(f"\nSubtile {i}/4")

    try:

        data = download_tile(bbox)

        elements = data.get("elements", [])

        print(
            "Records downloaded:",
            len(elements)
        )

        for element in elements:

            key = (
                element.get("type"),
                element.get("id")
            )

            all_roads[key] = element

        print(
            "Total unique roads:",
            len(all_roads)
        )

        successful += 1

    except Exception as error:

        print(
            "Subtile failed:",
            error
        )

        failed += 1

    # Give the server time between requests
    time.sleep(20)


# ------------------------------------------------------------
# Save merged dataset
# ------------------------------------------------------------

output = {
    "version": 0.6,
    "generator": "GridIQ",
    "elements": list(all_roads.values()),
}


with open(
    EXISTING_FILE,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        output,
        file,
        indent=2,
        ensure_ascii=False
    )


print("\n" + "=" * 60)
print("ROAD TILE 1 RECOVERY COMPLETE")
print("=" * 60)

print("Successful subtiles:", successful)
print("Failed subtiles:", failed)
print("Final unique road records:", len(all_roads))

print("\nUpdated:")
print(EXISTING_FILE)