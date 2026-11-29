"""Tests for Pune spatial unit loading, stable IDs, geometry validity, and centroids."""

import json
from pathlib import Path
from gridiq.config import EXPECTED_PUNE_WARD_COUNT, PUNE_BOUNDARY_FILE
from gridiq.spatial_units import (
    build_spatial_units_table,
    load_pcmc_border_context,
    load_pune_wards,
    validate_ward_count,
)


def test_pune_wards_count_and_valid_geometries() -> None:
    wards = load_pune_wards()
    validate_ward_count(wards, EXPECTED_PUNE_WARD_COUNT)
    assert len(wards) == 58
    assert wards.geometry.is_valid.all()
    assert not wards.geometry.is_empty.any()
    assert wards["spatial_unit_id"].is_unique
    assert (wards["area"] == "Pune").all()
    assert (wards["area_sqkm"] > 0).all()


def test_spatial_ids_are_stable_when_geojson_order_is_reversed(tmp_path: Path) -> None:
    raw = json.loads(PUNE_BOUNDARY_FILE.read_text(encoding="utf-8"))
    reversed_geojson = {**raw, "features": list(reversed(raw["features"]))}
    shuffled_path = tmp_path / "shuffled_wards.geojson"
    shuffled_path.write_text(json.dumps(reversed_geojson), encoding="utf-8")

    baseline_table = build_spatial_units_table(load_pune_wards())
    shuffled_table = build_spatial_units_table(load_pune_wards(shuffled_path))

    assert baseline_table.equals(shuffled_table)
    assert baseline_table["spatial_unit_id"].tolist() == [f"W{i:02d}" for i in range(1, 59)]


def test_centroids_lie_within_pune_bounds() -> None:
    wards = load_pune_wards()
    assert wards["centroid_lat"].between(18.35, 18.68).all()
    assert wards["centroid_lon"].between(73.70, 74.05).all()


def test_pcmc_border_geometry_loads_without_entering_pune_wards() -> None:
    pcmc = load_pcmc_border_context()
    assert len(pcmc) > 0
    assert pcmc.geometry.is_valid.all()
