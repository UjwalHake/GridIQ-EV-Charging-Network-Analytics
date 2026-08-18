import json
from pathlib import Path

# Project root = folder containing this Python script's parent folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Boundary files
pune_file = PROJECT_ROOT / "02_Data" / "Raw" / "Boundaries" / "pune-admin-wards_2017.geojson"
pcmc_file = PROJECT_ROOT / "02_Data" / "Processed" / "PCMC_Wards_Corrected.geojson"


def load_geojson(filepath):
    with open(filepath, "r", encoding="utf-8") as file:
        return json.load(file)


def get_coordinates(coords):
    """
    Recursively extract [longitude, latitude] coordinate pairs
    from GeoJSON Polygon/MultiPolygon structures.
    """
    if isinstance(coords[0], (int, float)):
        yield coords
    else:
        for item in coords:
            yield from get_coordinates(item)


def get_bounds(geojson):
    all_coords = []

    for feature in geojson["features"]:
        geometry = feature.get("geometry")

        if geometry and geometry.get("coordinates"):
            all_coords.extend(
                get_coordinates(geometry["coordinates"])
            )

    longitudes = [point[0] for point in all_coords]
    latitudes = [point[1] for point in all_coords]

    return {
        "min_longitude": min(longitudes),
        "max_longitude": max(longitudes),
        "min_latitude": min(latitudes),
        "max_latitude": max(latitudes),
    }


# Load datasets
pune = load_geojson(pune_file)
pcmc = load_geojson(pcmc_file)

# Calculate bounds
pune_bounds = get_bounds(pune)
pcmc_bounds = get_bounds(pcmc)

# Combined study-area bounds
combined_bounds = {
    "min_longitude": min(
        pune_bounds["min_longitude"],
        pcmc_bounds["min_longitude"]
    ),
    "max_longitude": max(
        pune_bounds["max_longitude"],
        pcmc_bounds["max_longitude"]
    ),
    "min_latitude": min(
        pune_bounds["min_latitude"],
        pcmc_bounds["min_latitude"]
    ),
    "max_latitude": max(
        pune_bounds["max_latitude"],
        pcmc_bounds["max_latitude"]
    ),
}


print("\nGRIDIQ — BOUNDARY CHECK")
print("=" * 35)

print(f"\nPune features: {len(pune['features'])}")
print(f"PCMC features: {len(pcmc['features'])}")

print("\nPune bounds:")
for key, value in pune_bounds.items():
    print(f"  {key}: {value:.6f}")

print("\nPCMC bounds:")
for key, value in pcmc_bounds.items():
    print(f"  {key}: {value:.6f}")

print("\nCombined GridIQ study-area bounds:")
for key, value in combined_bounds.items():
    print(f"  {key}: {value:.6f}")