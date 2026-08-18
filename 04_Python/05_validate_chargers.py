import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "Processed"
    / "chargers_clean.csv"
)

df = pd.read_csv(FILE)

print("\nGRIDIQ — DC CHARGER QUALITY CHECK")
print("=" * 45)

print(f"\nRows: {len(df)}")
print(f"Columns: {len(df.columns)}")

print("\nMissing values:")
print(df.isna().sum())

print("\nDuplicate rows:")
print(df.duplicated().sum())

print("\nUnique stations:")
print(df["station_id"].nunique())

print("\nLatitude range:")
print(df["latitude"].min(), "to", df["latitude"].max())

print("\nLongitude range:")
print(df["longitude"].min(), "to", df["longitude"].max())

print("\nPower statistics:")
print(df["power_kw"].describe())

print("\nStation status:")
print(df["station_status"].value_counts(dropna=False))

print("\nUsage type:")
print(df["usage_type"].value_counts(dropna=False))

print("\nConnector type:")
print(df["connector_type"].value_counts(dropna=False))

print("\nFast-charge capable:")
print(df["fast_charge_capable"].value_counts(dropna=False))