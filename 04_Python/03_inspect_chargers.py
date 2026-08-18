import json
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Raw"
    / "DC_Charging"
    / "openchargemap_raw.json"
)

with open(RAW_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

print("\nGRIDIQ — DC CHARGER RAW DATA INSPECTION")
print("=" * 50)

print(f"\nTotal records: {len(data)}")

if not data:
    raise ValueError("No records found in the raw dataset.")

# Show top-level fields
print("\nTop-level fields:")
for field in sorted(data[0].keys()):
    print(f"  - {field}")

# Basic station information
print("\nFirst record:")
print(json.dumps(data[0], indent=2, ensure_ascii=False)[:5000])

# Operators
operators = []

for record in data:
    address = record.get("AddressInfo") or {}
    operator = record.get("OperatorInfo") or {}

    name = operator.get("Title")

    if name:
        operators.append(name)

print("\nTop operators:")
for name, count in Counter(operators).most_common(15):
    print(f"  {name}: {count}")

# Status
statuses = []

for record in data:
    status = record.get("StatusType") or {}
    title = status.get("Title")

    if title:
        statuses.append(title)

print("\nStatus types:")
for name, count in Counter(statuses).most_common():
    print(f"  {name}: {count}")

# Usage/access
usages = []

for record in data:
    usage = record.get("UsageType") or {}
    title = usage.get("Title")

    if title:
        usages.append(title)

print("\nUsage types:")
for name, count in Counter(usages).most_common():
    print(f"  {name}: {count}")

# Charging levels
levels = []

for record in data:
    connections = record.get("Connections") or []

    for connection in connections:
        level = connection.get("Level") or {}
        title = level.get("Title")

        if title:
            levels.append(title)

print("\nCharging levels:")
for name, count in Counter(levels).most_common():
    print(f"  {name}: {count}")

# Connection types
connection_types = []

for record in data:
    connections = record.get("Connections") or []

    for connection in connections:
        connection_type = connection.get("ConnectionType") or {}
        title = connection_type.get("Title")

        if title:
            connection_types.append(title)

print("\nConnection types:")
for name, count in Counter(connection_types).most_common(20):
    print(f"  {name}: {count}")