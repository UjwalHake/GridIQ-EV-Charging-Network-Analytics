import json
import time
import requests
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "Raw" / "POIs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# Split GridIQ study area into 4 tiles
tiles = [
    (18.428829, 73.710425, 18.575000, 73.837000),
    (18.428829, 73.837000, 18.575000, 73.962956),
    (18.575000, 73.710425, 18.721132, 73.837000),
    (18.575000, 73.837000, 18.721132, 73.962956),
]

categories = {
    "malls": 'nwr["shop"="mall"]',
    "offices": 'nwr["office"]',
    "parking": 'nwr["amenity"="parking"]',
}


def query_overpass(category, bbox):

    south, west, north, east = bbox

    query = f"""
    [out:json][timeout:120];

    (
        {category}({south},{west},{north},{east});
    );

    out center tags;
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


for category, tag_query in categories.items():

    all_elements = {}

    print("\n" + "=" * 55)
    print(f"Downloading: {category}")
    print("=" * 55)

    for i, bbox in enumerate(tiles, start=1):

        print(f"\nTile {i}/4")

        try:

            data = query_overpass(
                tag_query,
                bbox
            )

            elements = data.get("elements", [])

            print(f"Records: {len(elements)}")

            for element in elements:
                element_id = (
                    element.get("type"),
                    element.get("id")
                )

                all_elements[element_id] = element

            print(
                f"Unique accumulated: "
                f"{len(all_elements)}"
            )

        except Exception as error:

            print(f"Tile failed: {error}")

        # Important: wait between requests
        time.sleep(15)

    output_file = OUTPUT_DIR / f"{category}_raw.json"

    output_data = {
        "version": 0.6,
        "generator": "GridIQ",
        "elements": list(all_elements.values()),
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
        f"\nSaved {len(all_elements)} records to:"
    )

    print(output_file)

    # Longer pause before next category
    time.sleep(30)


print("\n" + "=" * 55)
print("DOWNLOAD COMPLETE")
print("=" * 55)
