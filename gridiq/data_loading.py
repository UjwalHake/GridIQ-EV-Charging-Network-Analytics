"""Load and normalize raw Open Charge Map and OpenStreetMap source snapshots."""

import json
import re
from pathlib import Path
import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString

from .config import (
    CAFES_FASTFOOD_RAW_FILE,
    OCM_RAW_FILE,
    OSM_CHARGING_RAW_FILE,
    PARKING_RAW_FILE,
    POIS_RAW_DIR,
    POI_RAW_FILES,
    PROJECTED_CRS,
    ROAD_CLASS_WEIGHTS,
    ROADS_RAW_FILE,
    WGS84_CRS,
)

# Known two-wheeler-only or light-AC networks excluded from 4-wheeler DC supply
TWO_WHEELER_OR_LIGHT_BRANDS = ("ather", "bolt", "trimurti", "kazam")


def _extract_osm_center(element: dict) -> tuple[float | None, float | None]:
    """Return (lat, lon) for an Overpass node, way, or relation element."""
    if element.get("type") == "node":
        return element.get("lat"), element.get("lon")
    center = element.get("center") or {}
    return center.get("lat"), center.get("lon")


def load_clean_chargers(raw_path: Path = OCM_RAW_FILE) -> pd.DataFrame:
    """
    Parse Open Charge Map raw JSON into clean DC connector records matching
    the canonical chargers_clean.csv schema.
    """
    with open(raw_path, "r", encoding="utf-8") as f:
        stations = json.load(f)

    rows = []
    for station in stations:
        address = station.get("AddressInfo") or {}
        operator = station.get("OperatorInfo") or {}
        usage = station.get("UsageType") or {}
        status = station.get("StatusType") or {}

        lat = address.get("Latitude")
        lon = address.get("Longitude")
        if lat is None or lon is None:
            continue

        for conn in station.get("Connections") or []:
            current_type = (conn.get("CurrentType") or {}).get("Title")
            if current_type != "DC":
                continue

            level = conn.get("Level") or {}
            rows.append(
                {
                    "station_id": str(station.get("ID")),
                    "station_name": address.get("Title") or "",
                    "latitude": float(lat),
                    "longitude": float(lon),
                    "operator": operator.get("Title") or "",
                    "usage_type": usage.get("Title") or "",
                    "station_status": status.get("Title") or "",
                    "connection_status": (conn.get("StatusType") or {}).get("Title") or "",
                    "connector_type": (conn.get("ConnectionType") or {}).get("Title") or "",
                    "power_kw": float(conn.get("PowerKW") or 0.0),
                    "level": level.get("Title") or "",
                    "fast_charge_capable": bool(level.get("IsFastChargeCapable")),
                    "current_type": current_type,
                    "quantity": conn.get("Quantity"),
                }
            )

    df = pd.DataFrame(rows)
    return df.sort_values(["station_id", "power_kw"], ascending=[True, False]).reset_index(drop=True)


def load_osm_charging_stations(raw_path: Path = OSM_CHARGING_RAW_FILE) -> pd.DataFrame:
    """
    Parse OpenStreetMap `amenity=charging_station` snapshots, filtering out
    obvious two-wheeler-only/private points and extracting explicit kW values
    only when units ('kW') are stated in tags/description.
    """
    with open(raw_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    rows = []
    for el in data.get("elements", []):
        tags = el.get("tags") or {}
        lat, lon = _extract_osm_center(el)
        if lat is None or lon is None:
            continue

        brand_op = f"{tags.get('brand', '')} {tags.get('operator', '')}".strip().lower()
        is_scooter_only = tags.get("scooter") == "yes" or any(
            b in brand_op for b in TWO_WHEELER_OR_LIGHT_BRANDS
        )
        is_private = tags.get("access") == "private"

        # Parse explicit kW only (do not assume `capacity=60` means kW without unit)
        kw_text = " ".join(
            str(tags.get(k, "")) for k in ("description", "capacity", "socket:type2_combo:output", "output")
        )
        match = re.search(r"(\d+(?:\.\d+)?)\s*kw\b", kw_text, flags=re.IGNORECASE)
        explicit_kw = float(match.group(1)) if match else 0.0

        name = (
            tags.get("name")
            or tags.get("operator")
            or tags.get("brand")
            or f"OSM Station {el.get('id')}"
        )
        rows.append(
            {
                "station_id": f"OSM_{el.get('id')}",
                "station_name": name,
                "latitude": float(lat),
                "longitude": float(lon),
                "operator": tags.get("operator") or tags.get("brand") or "OSM Untagged",
                "power_kw": explicit_kw,
                "access": tags.get("access") or "unspecified",
                "is_two_wheeler_or_private": bool(is_scooter_only or is_private),
                "source": "OSM",
            }
        )

    df = pd.DataFrame(rows)
    return df.drop_duplicates(subset=["station_id"]).sort_values("station_id").reset_index(drop=True)


def load_clean_pois(
    pois_dir: Path = POIS_RAW_DIR,
    cafes_fastfood_path: Path = CAFES_FASTFOOD_RAW_FILE,
) -> pd.DataFrame:
    """
    Parse raw OSM POI snapshots covering malls, offices, hotels, restaurants,
    cafes, and fast-food venues into a single deduplicated commercial POI table.
    """
    rows = []
    for filename, category in POI_RAW_FILES.items():
        filepath = pois_dir / filename
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        for element in data.get("elements", []):
            tags = element.get("tags") or {}
            lat, lon = _extract_osm_center(element)
            if lat is None or lon is None:
                continue
            rows.append(
                {
                    "osm_type": element.get("type"),
                    "osm_id": int(element.get("id")),
                    "category": category,
                    "name": tags.get("name") or "",
                    "latitude": float(lat),
                    "longitude": float(lon),
                    "website": tags.get("website") or "",
                    "phone": tags.get("phone") or "",
                    "opening_hours": tags.get("opening_hours") or "",
                    "operator": tags.get("operator") or "",
                    "cuisine": tags.get("cuisine") or "",
                }
            )

    if cafes_fastfood_path.exists():
        with open(cafes_fastfood_path, "r", encoding="utf-8") as f:
            cf_data = json.load(f)
        for element in cf_data.get("elements", []):
            tags = element.get("tags") or {}
            amenity = tags.get("amenity")
            if amenity not in ("cafe", "fast_food"):
                continue
            lat, lon = _extract_osm_center(element)
            if lat is None or lon is None:
                continue
            rows.append(
                {
                    "osm_type": element.get("type"),
                    "osm_id": int(element.get("id")),
                    "category": amenity,
                    "name": tags.get("name") or "",
                    "latitude": float(lat),
                    "longitude": float(lon),
                    "website": tags.get("website") or "",
                    "phone": tags.get("phone") or "",
                    "opening_hours": tags.get("opening_hours") or "",
                    "operator": tags.get("operator") or "",
                    "cuisine": tags.get("cuisine") or "",
                }
            )

    df = pd.DataFrame(rows)
    df = df.drop_duplicates(subset=["osm_type", "osm_id", "category"])
    return df.sort_values(["category", "osm_type", "osm_id"]).reset_index(drop=True)


def load_major_roads(raw_path: Path = ROADS_RAW_FILE) -> gpd.GeoDataFrame:
    """
    Parse major OSM road ways into full LineString geometries with highway class
    weights so downstream scoring intersects exact road length inside each unit.
    """
    with open(raw_path, "r", encoding="utf-8") as f:
        road_data = json.load(f)

    rows = []
    for element in road_data.get("elements", []):
        tags = element.get("tags") or {}
        road_type = tags.get("highway")
        if road_type not in ROAD_CLASS_WEIGHTS:
            continue

        coords_raw = element.get("geometry")
        if not coords_raw or len(coords_raw) < 2:
            continue

        line = LineString([(pt["lon"], pt["lat"]) for pt in coords_raw])
        if line.is_empty or not line.is_valid:
            continue

        rows.append(
            {
                "osm_id": int(element.get("id")),
                "road_type": road_type,
                "weight": ROAD_CLASS_WEIGHTS[road_type],
                "geometry": line,
            }
        )

    gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=WGS84_CRS)
    gdf = gdf.drop_duplicates(subset=["osm_id"]).sort_values("osm_id").reset_index(drop=True)
    gdf["segment_length_m"] = gdf.to_crs(PROJECTED_CRS).geometry.length.round(2)
    return gdf


def load_parking_points(raw_path: Path = PARKING_RAW_FILE) -> gpd.GeoDataFrame:
    """
    Load OSM parking locations strictly for transparency/diagnostics; parking is
    disclosed but excluded as a scoring driver due to sparse OSM coverage.
    """
    with open(raw_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    rows = []
    for el in data.get("elements", []):
        lat, lon = _extract_osm_center(el)
        if lat is None or lon is None:
            continue
        rows.append({"osm_id": int(el.get("id")), "latitude": float(lat), "longitude": float(lon)})

    df = pd.DataFrame(rows).drop_duplicates(subset=["osm_id"])
    return gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df["longitude"], df["latitude"]),
        crs=WGS84_CRS,
    )
