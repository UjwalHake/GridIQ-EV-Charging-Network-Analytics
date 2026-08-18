import json
import time
import requests
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "Raw" / "POIs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# GridIQ study-area bounding box
south = 18.428829
west = 73.710425
north = 18.721132
east = 73.962956


OVERPASS_URL = "https://overpass-api.de/api/interpreter"


CATEGORIES = {
    "malls": """
        nwr["shop"="mall"]({south},{west},{north},{east});
    """,

    "restaurants": """
        nwr["amenity"="restaurant"]({south},{west},{north},{east});
    """,

    "offices": """
        nwr["office"]({south},{west},{north},{east});
    """,

    "hotels": """
        nwr["tourism"="hotel"]({south},{west},{north},{east});
    """,

    "parking": """
        nwr["amenity"="parking"]({south},{west},{north},{east});
    """
}


def run_query(category, query_body):

    query = f"""
    [out:json][timeout:180];

    (
        {query_body.format(
            south=south,
            west=west,
            north=north,
            east=east
        )}
    );

    out center tags;
    """

    print(f"\nDownloading: {category}")

    response = requests.post(
        OVERPASS_URL,
        data=query,
        headers={
            "User-Agent": "GridIQ-EV-Charging-Analysis/1.0"
        },
        timeout=240
    )

    response.raise_for_status()

    data = response.json()

    output_file = OUTPUT_DIR / f"{category}_raw.json"

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False
        )

    count = len(data.get("elements", []))

    print(f"Records downloaded: {count}")
    print(f"Saved to: {output_file}")

    return count


# ------------------------------------------------------------
# Run categories
# ------------------------------------------------------------

results = {}

for category, query in CATEGORIES.items():

    try:

        results[category] = run_query(
            category,
            query
        )

        # Small delay between queries
        time.sleep(5)

    except Exception as error:

        print(f"ERROR downloading {category}: {error}")
        results[category] = None


# ------------------------------------------------------------
# Summary
# ------------------------------------------------------------

print("\n" + "=" * 55)
print("GRIDIQ — POI DOWNLOAD SUMMARY")
print("=" * 55)

for category, count in results.items():

    print(
        f"{category:15} : "
        f"{count if count is not None else 'FAILED'}"
    )