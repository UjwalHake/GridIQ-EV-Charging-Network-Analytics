"""Tests for Phase 2 density scoring, size-bias elimination, catchment, and robustness."""

import pandas as pd
import pytest
from gridiq.config import (
    FACTOR_WEIGHTS,
    FAST_CHARGER_MIN_KW,
    MONTE_CARLO_RUNS,
    POI_CATEGORY_WEIGHTS,
    PROCESSED_DIR,
)
from gridiq.robustness import generate_weight_scenarios


def test_model_weights_sum_to_one() -> None:
    assert sum(FACTOR_WEIGHTS.values()) == pytest.approx(1.0, abs=1e-9)
    assert sum(POI_CATEGORY_WEIGHTS.values()) == pytest.approx(1.0, abs=1e-9)

    scenarios = generate_weight_scenarios()
    assert len(scenarios) == 36
    for s in scenarios:
        total = s["commercial_weight"] + s["accessibility_weight"] + s["supply_gap_weight"]
        assert total == pytest.approx(1.0, abs=1e-9)


def test_committed_scores_are_pune_only_and_bounded() -> None:
    scores = pd.read_csv(PROCESSED_DIR / "gridiq_opportunity_score.csv")
    assert len(scores) == 58
    assert scores["spatial_unit_id"].is_unique
    assert (scores["area"] == "Pune").all()
    assert not scores["spatial_unit_id"].str.startswith("PCMC_").any()
    assert "ev_demand_score" not in scores.columns
    assert "ev_demand_raw" not in scores.columns

    for col in (
        "commercial_score",
        "accessibility_score",
        "accessibility_decorr_score",
        "supply_gap_score",
        "opportunity_score",
        "pct_norm_score",
        "decorr_score",
        "enriched_supply_score",
    ):
        assert scores[col].between(0.0, 100.0).all()

    assert scores["rank"].tolist() == list(range(1, 59))
    assert (scores["road_length_km"] > 0).sum() >= 55


def test_no_unit_is_rewarded_for_being_large() -> None:
    scores = pd.read_csv(PROCESSED_DIR / "gridiq_opportunity_score.csv")
    ward_corr = float(scores["opportunity_score"].corr(scores["area_sqkm"]))
    assert ward_corr <= 0.0, f"Large wards are positively rewarded (r={ward_corr:.3f})"

    hex_scores = pd.read_csv(PROCESSED_DIR / "gridiq_hex_scores.csv")
    hex_corr = float(hex_scores["opportunity_score"].corr(hex_scores["area_sqkm"]))
    assert abs(hex_corr) < 0.10, f"Equal-area hex scores correlate with cell area (r={hex_corr:.3f})"


def test_catchment_and_border_context_plus_osm_crosscheck() -> None:
    assigned = pd.read_csv(PROCESSED_DIR / "chargers_assigned.csv")
    scores = pd.read_csv(PROCESSED_DIR / "gridiq_opportunity_score.csv")

    assert set(assigned["source"].unique()) == {"OCM", "OSM"}
    assert (assigned.loc[assigned["power_kw"] < FAST_CHARGER_MIN_KW, "is_fast_charger"] == False).all()  # noqa: E712
    assert (assigned.loc[assigned["power_kw"] >= FAST_CHARGER_MIN_KW, "is_fast_charger"] == True).all()  # noqa: E712

    # Garve Hyundai (60 kW) sits 1.51 km outside Pune in PCMC and enters the 3 km border catchment
    border_fast = assigned[
        (assigned["scope_status"] == "PCMC_BORDER_CATCHMENT") & (assigned["is_fast_charger"])
    ]
    assert len(border_fast) >= 1

    # Verify W12 (Aundh-Balewadi) receives catchment spillover even with 0 inner >=50 kW stations
    w12 = scores.loc[scores["spatial_unit_id"] == "W12"].iloc[0]
    assert w12["catchment_fast_kw"] > 0.0
    assert w12["osm_car_station_count"] >= 3

    # Verify W02 (Tingrenagar) catches the OSM 60 kW station missing from OCM
    w02 = scores.loc[scores["spatial_unit_id"] == "W02"].iloc[0]
    assert w02["fast_dc_station_count"] >= 1


def test_monte_carlo_hex_and_phase_comparison_outputs() -> None:
    sens = pd.read_csv(PROCESSED_DIR / "gridiq_sensitivity_summary.csv")
    recs = pd.read_csv(PROCESSED_DIR / "gridiq_final_recommendations.csv")
    comp = pd.read_csv(PROCESSED_DIR / "gridiq_phase_comparison.csv")

    assert len(sens) == 58
    assert (sens["mc_runs"] == MONTE_CARLO_RUNS).all()
    assert (sens["rank_spread"] > 0).sum() >= 50
    assert len(recs) == 58
    assert int(recs["is_top5"].sum()) == 5
    assert not recs["recommendation_type"].isin(["Secondary Expansion Candidate"]).any()
    assert not recs["robustness_status"].isin(["Standard Stability"]).any()

    # Every Top-5 ward contains at least 1 Top-10 equal-area hexagon hotspot
    assert (recs.head(5)["hex_top10_hits"] >= 1).all()

    assert len(comp) == 58
    assert comp["rank_change_reason"].notna().all()
    assert set(comp["phase2_rank"].head(5)).issubset(set(range(1, 6)))
