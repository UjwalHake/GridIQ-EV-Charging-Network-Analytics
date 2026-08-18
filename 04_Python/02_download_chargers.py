import os
import json
import requests
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "Raw" / "DC_Charging"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "openchargemap_raw.json"

API_KEY = os.getenv("OPENCHARGEMAP_API_KEY")

if not API_KEY:
    raise RuntimeError(
        "OPENCHARGEMAP_API_KEY is not set. "
        "Set it in the terminal before running this script."
    )

# GridIQ study-area bounds
south = 18.428829
west = 73.710425
north = 18.721132
east = 73.962956

url = "https://api.openchargemap.io/v3/poi/"

params = {
    "output": "json",
    "boundingbox": f"({south},{west}),({north},{east})",
    "maxresults": 1000,
    "compact": "false",
    "verbose": "true",
    "key": API_KEY,
}

headers = {
    "User-Agent": "GridIQ-EV-Charging-Analysis/1.0"
}

print("Downloading Open Charge Map data...")

response = requests.get(
    url,
    params=params,
    headers=headers,
    timeout=60
)

response.raise_for_status()

data = response.json()

with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
    json.dump(data, file, indent=2, ensure_ascii=False)

print("\nDownload successful.")
print(f"Saved to: {OUTPUT_FILE}")

if isinstance(data, list):
    print(f"Records downloaded: {len(data)}")
else:
    print("Unexpected API response format.")