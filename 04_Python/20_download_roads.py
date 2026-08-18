import json
import time
import requests
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "Raw" / "Roads"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "major_roads_raw.json"

OVERPASS_URL = "https://overpass.private.coffee/api/interpreter"

# GridIQ study area split into 4 tiles
tiles = [
    (18.428829, 73.710425, 18.575000, 73.837000),
    (18.428829, 73.837000, 18.575000, 73.962956),
    (18.575000, 73.710425, 18.721132, 73.837000),
    (18.575000, 73.837000, 18.721132, 73.962956),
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

    road_queries = "\n".join(
        f'way["highway"="{road}"]({south},{west},{north},{east});'
        for road in road_types
    )

    query = f"""
    [out:json][timeout:120];

    (
        {road_queries}
    );

    out geom tags;
    """

    response = requests.post(
        OVERPASS_URL,
        data=query,
        headers={
            "User-Agent": "GridIQ-EV-Charging-Analysis/1.0"
        },
        timeout=180,
    )

    response.raise_for_status()

    return response.json()


all_roads = {}

print("\n" + "=" * 60)
print("GRIDIQ — MAJOR ROAD DOWNLOAD")
print("=" * 60)

for i, bbox in enumerate(tiles, start=1):

    print(f"\nTile {i}/4")

    try:

        data = download_tile(bbox)

        elements = data.get("elements", [])

        print("Records downloaded:", len(elements))

        for element in elements:

            key = (
                element.get("type"),
                element.get("id")
            )

            all_roads[key] = element

        print(
            "Unique accumulated:",
            len(all_roads)
        )

    except Exception as error:

        print("Tile failed:", error)

    # Prevent rate limiting
    time.sleep(20)


output = {
    "version": 0.6,
    "generator": "GridIQ",
    "elements": list(all_roads.values()),
}


with open(
    OUTPUT_FILE,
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
print("ROAD DOWNLOAD COMPLETE")
print("=" * 60)

print("Unique road records:", len(all_roads))

print("Saved to:")
print(OUTPUT_FILE)