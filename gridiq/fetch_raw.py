"""
Optional raw data downloader for Open Charge Map and Overpass (OSM) snapshots.

Not called during offline reproducible runs (`python3 run_pipeline.py`). Kept so
API queries remain documented and repeatable whenever source data is refreshed.
"""

import json
import os
import time
from pathlib import Path
import requests

from .config import (
    CAFES_FASTFOOD_RAW_FILE,
    OCM_RAW_FILE,
    OSM_CHARGING_RAW_FILE,
    POIS_RAW_DIR,
    ROADS_RAW_FILE,
)

# Bounding box covering Pune + adjacent PCMC border corridor
STUDY_BBOX = (18.428829, 73.710425, 18.721132, 73.962956)
USER_AGENT = "GridIQ-Pune-EV-Screening/2.0"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"


def download_openchargemap(output_file: Path = OCM_RAW_FILE) -> int:
    """Download Open Charge Map stations inside the Pune study bounding box."""
    api_key = os.getenv("OPENCHARGEMAP_API_KEY")
    if not api_key:
        raise RuntimeError("Set OPENCHARGEMAP_API_KEY before downloading OCM data.")

    south, west, north, east = STUDY_BBOX
    response = requests.get(
        "https://api.openchargemap.io/v3/poi/",
        params={
            "output": "json",
            "boundingbox": f"({south},{west}),({north},{east})",
            "maxresults": 1000,
            "compact": "false",
            "verbose": "true",
            "key": api_key,
        },
        headers={"User-Agent": USER_AGENT},
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(data) if isinstance(data, list) else 0


def download_osm_charging_stations(output_file: Path = OSM_CHARGING_RAW_FILE) -> int:
    """Download OSM amenity=charging_station records across the study bbox."""
    south, west, north, east = STUDY_BBOX
    overpass_ql = (
        f'[out:json][timeout:60];(nwr["amenity"="charging_station"]({south},{west},{north},{east}););'
        "out center tags;"
    )
    response = requests.post(
        OVERPASS_URL,
        data=overpass_ql,
        headers={"User-Agent": USER_AGENT},
        timeout=90,
    )
    response.raise_for_status()
    payload = response.json()
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(payload.get("elements", []))


def download_osm_pois(output_dir: Path = POIS_RAW_DIR) -> dict[str, int]:
    """Download OSM commercial POI categories (including cafes & fast_food)."""
    south, west, north, east = STUDY_BBOX
    queries = {
        "malls_raw.json": 'nwr["shop"="mall"]',
        "restaurants_raw.json": 'nwr["amenity"="restaurant"]',
        "offices_raw.json": 'nwr["office"]',
        "hotels_raw.json": 'nwr["tourism"="hotel"]',
        CAFES_FASTFOOD_RAW_FILE.name: (
            f'nwr["amenity"="cafe"]({south},{west},{north},{east});'
            f'nwr["amenity"="fast_food"]'
        ),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}

    for filename, tag_filter in queries.items():
        overpass_ql = (
            f"[out:json][timeout:180];({tag_filter}({south},{west},{north},{east}););"
            "out center tags;"
        )
        response = requests.post(
            OVERPASS_URL,
            data=overpass_ql,
            headers={"User-Agent": USER_AGENT},
            timeout=240,
        )
        response.raise_for_status()
        payload = response.json()
        (output_dir / filename).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        counts[filename] = len(payload.get("elements", []))
        time.sleep(5)

    return counts


def download_osm_roads(output_file: Path = ROADS_RAW_FILE) -> int:
    """Download major OSM road ways via Overpass API across study bounding box."""
    south, west, north, east = STUDY_BBOX
    road_types = ["motorway", "trunk", "primary", "secondary", "tertiary"]
    filters = "\n".join(
        f'way["highway"="{road}"]({south},{west},{north},{east});'
        for road in road_types
    )
    overpass_ql = f"[out:json][timeout:180];({filters});out geom tags;"
    response = requests.post(
        OVERPASS_URL,
        data=overpass_ql,
        headers={"User-Agent": USER_AGENT},
        timeout=240,
    )
    response.raise_for_status()
    payload = response.json()
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(payload.get("elements", []))
