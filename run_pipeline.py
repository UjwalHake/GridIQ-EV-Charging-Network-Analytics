"""
GridIQ — Single-Command Reproducible Pipeline (Phase 2 Upgraded Model)
======================================================================
Regenerates every processed dataset, sensitivity table, hex robustness check,
and before/after comparison CSV deterministically from `02_Data/Raw/`.

Usage:
    python3 run_pipeline.py
"""

import argparse
from pathlib import Path
import geopandas as gpd
import pandas as pd

from gridiq.config import PROCESSED_DIR, PROJECTED_CRS
from gridiq.data_loading import (
    load_clean_chargers,
    load_clean_pois,
    load_major_roads,
    load_osm_charging_stations,
    load_parking_points,
)
from gridiq.report_cards import build_recommendations
from gridiq.robustness import run_sensitivity_analysis
from gridiq.scoring import (
    assign_chargers_enriched,
    build_phase_comparison,
    compute_opportunity_scores,
    compute_phase1_raw_baseline,
)
from gridiq.spatial_units import (
    build_hex_grid,
    build_spatial_units_table,
    load_pcmc_border_context,
    load_pune_2017_wards,
    load_pune_wards,
    validate_ward_count,
)


def run_pipeline(output_dir: Path = PROCESSED_DIR) -> dict[str, pd.DataFrame]:
    """Run the full Pune-only Phase 2 pipeline and write canonical CSV outputs."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load 2022 Pune electoral wards, 2017 legacy wards, and PCMC border geometry
    wards_gdf = load_pune_wards()
    validate_ward_count(wards_gdf)
    legacy_2017_gdf = load_pune_2017_wards()
    pcmc_gdf = load_pcmc_border_context()
    spatial_units_df = build_spatial_units_table(wards_gdf)

    # 2. Load raw DC chargers (OCM + OSM cross-check), expanded POIs, roads, parking
    ocm_clean_df = load_clean_chargers()
    osm_chargers_df = load_osm_charging_stations()
    pois_clean_df = load_clean_pois()
    roads_gdf = load_major_roads()
    parking_gdf = load_parking_points()

    # Diagnostic count for sparse parking data disclosure
    wards_proj = wards_gdf[["spatial_unit_id", "geometry"]].to_crs(PROJECTED_CRS)
    parking_in_pune = gpd.sjoin(
        parking_gdf.to_crs(PROJECTED_CRS),
        wards_proj,
        how="inner",
        predicate="within",
    )

    # 3. Assign enriched chargers (OCM >=50 kW + OSM cross-check + 3 km PCMC border)
    chargers_assigned_df = assign_chargers_enriched(
        ocm_df=ocm_clean_df,
        osm_df=osm_chargers_df,
        wards_gdf=wards_gdf,
        pcmc_gdf=pcmc_gdf,
    )

    # 4. Compute Phase 2 upgraded scores on 58 Pune electoral wards
    scores_df, diagnostics = compute_opportunity_scores(
        units_gdf=wards_gdf,
        pois_df=pois_clean_df,
        roads_gdf=roads_gdf,
        chargers_assigned_df=chargers_assigned_df,
    )

    # 5. Score equal-area (~1.20 sq km) hex grid for unit-of-analysis robustness check
    hex_gdf = build_hex_grid(wards_gdf)
    hex_scores_df, hex_diag = compute_opportunity_scores(
        units_gdf=hex_gdf,
        pois_df=pois_clean_df,
        roads_gdf=roads_gdf,
        chargers_assigned_df=chargers_assigned_df,
    )

    # 6. Score legacy 2017 wards & Phase 1 raw baseline for before/after comparison
    phase1_df = compute_phase1_raw_baseline(
        wards_gdf=wards_gdf,
        pois_df=pois_clean_df,
        roads_gdf=roads_gdf,
        ocm_assigned_df=chargers_assigned_df,
    )
    legacy_2017_df, _ = compute_opportunity_scores(
        units_gdf=legacy_2017_gdf,
        pois_df=pois_clean_df,
        roads_gdf=roads_gdf,
        chargers_assigned_df=chargers_assigned_df,
    )
    comparison_df = build_phase_comparison(phase1_df, scores_df, legacy_2017_df)

    # 7. Wide scenario sweep + 1,000-run Monte Carlo + hex hotspot overlap
    sens_detailed_df, sens_summary_df = run_sensitivity_analysis(
        scores_df=scores_df,
        hex_scores_df=hex_scores_df,
    )

    # 8. Client recommendations & area report cards
    recs_df = build_recommendations(scores_df, sens_summary_df)

    diagnostics["parking_total"] = int(len(parking_gdf))
    diagnostics["parking_inside_pune"] = int(len(parking_in_pune))
    diagnostics["parking_wards_covered"] = int(parking_in_pune["spatial_unit_id"].nunique())
    diagnostics["hex_cell_count"] = int(hex_diag["ward_count"])
    diagnostics["hex_score_area_corr"] = float(hex_diag["score_area_corr"])

    outputs = {
        "spatial_units.csv": spatial_units_df,
        "chargers_clean.csv": ocm_clean_df,
        "chargers_assigned.csv": chargers_assigned_df,
        "pois_clean.csv": pois_clean_df,
        "gridiq_opportunity_score.csv": scores_df,
        "gridiq_sensitivity_results.csv": sens_detailed_df,
        "gridiq_sensitivity_summary.csv": sens_summary_df,
        "gridiq_final_recommendations.csv": recs_df,
        "gridiq_phase_comparison.csv": comparison_df,
        "gridiq_hex_scores.csv": hex_scores_df,
    }

    for filename, df in outputs.items():
        df.to_csv(output_dir / filename, index=False)

    return {**outputs, "_diagnostics": diagnostics}  # type: ignore[dict-item]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the GridIQ Pune screening pipeline.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROCESSED_DIR,
        help="Directory where processed CSVs are written.",
    )
    args = parser.parse_args()

    results = run_pipeline(output_dir=args.output_dir)
    diag = results["_diagnostics"]
    chargers_assigned = results["chargers_assigned.csv"]
    recs_df = results["gridiq_final_recommendations.csv"]
    comp_df = results["gridiq_phase_comparison.csv"]

    fast_total = int(chargers_assigned["is_fast_charger"].sum())
    border_fast = int(
        (
            (chargers_assigned["scope_status"] == "PCMC_BORDER_CATCHMENT")
            & (chargers_assigned["is_fast_charger"])
        ).sum()
    )

    print("=" * 78)
    print("GridIQ — Pune-Only Reproducible Pipeline Complete (Phase 2 Upgraded Model)")
    print("=" * 78)
    print(f"Pune electoral wards scored     : {diag['ward_count']} (2022 boundaries)")
    print(f"Equal-area hex cells (~1.2 km2) : {diag['hex_cell_count']} (score/area r = {diag['hex_score_area_corr']})")
    print(
        f"POIs inside Pune vs outside     : {diag['pois_inside_units']} inside / "
        f"{diag['pois_outside_units']} outside ({diag['pois_total']} unique)"
    )
    print(
        f"Chargers in pool (OCM + OSM)    : {len(chargers_assigned)} "
        f"({fast_total} verified >=50 kW; {border_fast} in 3km PCMC border)"
    )
    print(
        f"Wards inside 3km >=50kW catchm. : {diag['wards_in_fast_catchment']} / 58 "
        f"(all car chargers: {diag['wards_in_enriched_catchment']} / 58)"
    )
    print(f"Commercial vs Road Density r    : {diag['comm_access_corr']}")
    print(f"Score vs Ward Area r            : {diag['score_area_corr']} (no large-ward bias)")
    print(
        f"Parking coverage (disclosed)    : {diag['parking_inside_pune']} / {diag['parking_total']} "
        f"points in {diag['parking_wards_covered']}/58 wards (excluded from model)"
    )

    print("\nTop 5 Screening Priorities (Phase 2 Density + Road Length + 3km Catchment):")
    print(
        recs_df.head(5)[
            [
                "priority_rank",
                "spatial_unit_id",
                "zone_name",
                "opportunity_score",
                "mc_best_rank",
                "mc_worst_rank",
                "mc_top10_pct",
                "hex_top10_hits",
            ]
        ].to_string(index=False)
    )

    print("\nBefore/After Highlights (Phase 1 Raw -> Phase 2 Upgraded):")
    highlights = comp_df[
        comp_df["spatial_unit_id"].isin(["W16", "W17", "W20", "W19", "W10", "W12", "W02", "W14"])
    ].sort_values("phase2_rank")
    print(
        highlights[
            [
                "spatial_unit_id",
                "ward_name",
                "phase1_rank",
                "phase2_rank",
                "rank_delta_p1_to_p2",
                "pct_norm_rank",
                "decorr_rank",
            ]
        ].to_string(index=False)
    )
    print(f"\nOutputs written to: {args.output_dir}")


if __name__ == "__main__":
    main()
