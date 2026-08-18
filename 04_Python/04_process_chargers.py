import json
import csv
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Raw"
    / "DC_Charging"
    / "openchargemap_raw.json"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "chargers_clean.csv"


# -----------------------------
# Load raw data
# -----------------------------

with open(RAW_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)


rows = []


# -----------------------------
# Process station + connections
# -----------------------------

for station in data:

    address = station.get("AddressInfo") or {}
    operator = station.get("OperatorInfo") or {}
    usage = station.get("UsageType") or {}
    status = station.get("StatusType") or {}

    station_id = station.get("ID")

    station_name = address.get("Title")

    latitude = address.get("Latitude")
    longitude = address.get("Longitude")

    operator_name = operator.get("Title")

    usage_type = usage.get("Title")

    station_status = status.get("Title")

    connections = station.get("Connections") or []

    for connection in connections:

        current_type = connection.get("CurrentType") or {}
        connection_type = connection.get("ConnectionType") or {}
        level = connection.get("Level") or {}
        connection_status = connection.get("StatusType") or {}

        current_type_title = current_type.get("Title")

        # ---------------------------------
        # GridIQ DC definition
        # ---------------------------------
        is_dc = current_type_title == "DC"

        if not is_dc:
            continue

        rows.append({
            "station_id": station_id,
            "station_name": station_name,
            "latitude": latitude,
            "longitude": longitude,
            "operator": operator_name,
            "usage_type": usage_type,
            "station_status": station_status,
            "connection_status": connection_status.get("Title"),
            "connector_type": connection_type.get("Title"),
            "power_kw": connection.get("PowerKW"),
            "level": level.get("Title"),
            "fast_charge_capable": level.get("IsFastChargeCapable"),
            "current_type": current_type_title,
            "quantity": connection.get("Quantity"),
        })


# -----------------------------
# Write processed CSV
# -----------------------------

fieldnames = [
    "station_id",
    "station_name",
    "latitude",
    "longitude",
    "operator",
    "usage_type",
    "station_status",
    "connection_status",
    "connector_type",
    "power_kw",
    "level",
    "fast_charge_capable",
    "current_type",
    "quantity",
]


with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(rows)


# -----------------------------
# Summary
# -----------------------------

print("\nGRIDIQ — PROCESSED DC CHARGERS")
print("=" * 45)

print(f"Raw charging locations: {len(data)}")
print(f"DC connection records: {len(rows)}")

print(f"\nSaved to:")
print(OUTPUT_FILE)

print("\nDC operators:")

operators = {}

for row in rows:
    name = row["operator"] or "Unknown"

    operators[name] = operators.get(name, 0) + 1

for name, count in sorted(
    operators.items(),
    key=lambda x: x[1],
    reverse=True
):
    print(f"  {name}: {count}")