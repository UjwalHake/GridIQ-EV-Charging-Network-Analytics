"""
GridIQ — Pune EV Charging Network Screening Dashboard (3-View App)
==================================================================
Helps organisations planning EV charging installations in Pune decide which
electoral wards to investigate first, backed by computed spatial evidence
and explicit model limits.
"""

import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "02_Data" / "Processed"
BOUNDARY_FILE = (
    BASE_DIR.parent
    / "02_Data"
    / "Raw"
    / "Boundaries"
    / "pune-electoral-wards_2022.geojson"
)

st.set_page_config(
    page_title="GridIQ | Pune EV Charging Screening",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
        background-color: #0B0F17 !important;
        color: #F1F5F9 !important;
    }
    #MainMenu, header, footer { visibility: hidden !important; }
    .block-container {
        padding-top: 1.1rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 1440px !important;
    }
    .hero-banner {
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 14px;
        padding: 18px 24px;
        margin-bottom: 14px;
    }
    .hero-title { font-size: 24px; font-weight: 800; color: #FFFFFF; margin-bottom: 4px; }
    .hero-sub { font-size: 13.5px; color: #94A3B8; line-height: 1.5; }
    .panel-card {
        background: rgba(15, 23, 42, 0.78);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 16px 18px;
        margin-bottom: 14px;
    }
    .shortlist-card {
        background: rgba(15, 23, 42, 0.85);
        border: 1px solid rgba(56, 189, 248, 0.22);
        border-left: 4px solid #0EA5E9;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 10px;
        font-size: 13px;
        line-height: 1.55;
        color: #E2E8F0;
    }
    .report-card {
        background: rgba(17, 24, 39, 0.9);
        border: 1px solid rgba(16, 185, 129, 0.25);
        border-radius: 12px;
        padding: 16px 20px;
        font-size: 13.5px;
        line-height: 1.6;
        color: #E2E8F0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_dashboard_data() -> dict[str, object]:
    """Load all computed pipeline outputs and 2022 Pune ward boundaries."""
    units = pd.read_csv(DATA_DIR / "spatial_units.csv")
    opp = pd.read_csv(DATA_DIR / "gridiq_opportunity_score.csv")
    recs = pd.read_csv(DATA_DIR / "gridiq_final_recommendations.csv")
    sens = pd.read_csv(DATA_DIR / "gridiq_sensitivity_summary.csv")
    comp = pd.read_csv(DATA_DIR / "gridiq_phase_comparison.csv")
    hex_scores = pd.read_csv(DATA_DIR / "gridiq_hex_scores.csv")
    chargers = pd.read_csv(DATA_DIR / "chargers_assigned.csv")
    pois = pd.read_csv(DATA_DIR / "pois_clean.csv")

    with open(BOUNDARY_FILE, "r", encoding="utf-8") as f:
        wards_geojson = json.load(f)

    # Enrich ward DataFrame directly from computed recommendations (no invented defaults)
    rec_lookup = recs.set_index("spatial_unit_id")
    opp = opp.copy()
    opp["zone_name"] = opp["spatial_unit_id"].map(rec_lookup["zone_name"]).fillna(opp["ward_name"])
    opp["recommendation_type"] = opp["spatial_unit_id"].map(rec_lookup["recommendation_type"]).fillna("No data")
    opp["robustness_status"] = opp["spatial_unit_id"].map(rec_lookup["robustness_status"]).fillna("No data")
    opp["business_rationale"] = opp["spatial_unit_id"].map(rec_lookup["business_rationale"]).fillna("No data")
    opp["site_verification"] = opp["spatial_unit_id"].map(rec_lookup["site_verification"]).fillna("No data")

    score_map = dict(zip(opp["spatial_unit_id"], opp["opportunity_score"]))
    rank_map = dict(zip(opp["spatial_unit_id"], opp["rank"]))
    name_map = dict(zip(opp["spatial_unit_id"], opp["zone_name"]))
    fast_map = dict(zip(opp["spatial_unit_id"], opp["fast_dc_station_count"]))
    catch_map = dict(zip(opp["spatial_unit_id"], opp["catchment_fast_kw"]))

    for feat in wards_geojson.get("features", []):
        props = feat["properties"]
        wid = f"W{int(props['wardnum']):02d}"
        score = float(score_map.get(wid, 0.0))
        rank = int(rank_map.get(wid, 999))
        props["spatial_unit_id"] = wid
        props["zone_name"] = str(name_map.get(wid, wid))
        props["opportunity_score"] = round(score, 1)
        props["rank"] = rank
        props["fast_dc_station_count"] = int(fast_map.get(wid, 0))
        props["catchment_fast_kw"] = round(float(catch_map.get(wid, 0.0)), 1)
        # RGB fill gradient scaled by opportunity score; highlight top-5 outlines separately
        props["fill_r"] = int(15 + score * 2.1)
        props["fill_g"] = int(75 + (100 - score) * 0.9)
        props["fill_b"] = int(160 + (100 - score) * 0.8)
        props["line_width"] = 3 if rank <= 5 else 1

    return {
        "units": units,
        "opp": opp,
        "recs": recs,
        "sens": sens,
        "comp": comp,
        "hex_scores": hex_scores,
        "chargers": chargers,
        "pois": pois,
        "wards_geojson": wards_geojson,
    }


try:
    data = load_dashboard_data()
except Exception as exc:
    st.error("Failed to load GridIQ processed outputs. Run `python3 run_pipeline.py` first.")
    st.code(str(exc))
    st.stop()

units_df: pd.DataFrame = data["units"]
opp_df: pd.DataFrame = data["opp"]
recs_df: pd.DataFrame = data["recs"]
sens_df: pd.DataFrame = data["sens"]
comp_df: pd.DataFrame = data["comp"]
hex_df: pd.DataFrame = data["hex_scores"]
chargers_df: pd.DataFrame = data["chargers"]
pois_df: pd.DataFrame = data["pois"]
wards_geojson: dict = data["wards_geojson"]

ward_count = len(opp_df)
total_area_sqkm = float(units_df["area_sqkm"].sum())
top5_df = recs_df[recs_df["is_top5"]].sort_values("priority_rank")
top1_row = opp_df.sort_values(["opportunity_score", "spatial_unit_id"], ascending=[False, True]).iloc[0]

fast_pool = chargers_df[chargers_df["is_fast_charger"]]
fast_in_pune = int((fast_pool["scope_status"] == "INSIDE_PUNE").sum())
fast_border = int((fast_pool["scope_status"] == "PCMC_BORDER_CATCHMENT").sum())
top5_hex_hits = int(top5_df["hex_top10_hits"].sum()) if "hex_top10_hits" in top5_df.columns else 0
mc_runs = int(sens_df["mc_runs"].iloc[0])
n_wide = int(sens_df["scenarios_tested"].iloc[0])
score_area_r = float(opp_df["opportunity_score"].corr(opp_df["area_sqkm"]))
comm_acc_r = float(opp_df["commercial_score"].corr(opp_df["accessibility_score"]))

# ------------------------------------------------------------
# HEADER & CORE KPI STRIP
# ------------------------------------------------------------
st.markdown(
    f"""
    <div class="hero-banner">
        <div class="hero-title">⚡ GridIQ — Pune EV Charging Screening</div>
        <div class="hero-sub">
            Helps organisations planning EV charging stations in <strong>Pune ({ward_count} Electoral Wards, 2022)</strong> decide
            <strong>which areas to investigate first</strong>, showing computed drivers, robustness, and honest limits.
            PCMC is excluded from scoring and included only as 3 km border-catchment competition.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric("Spatial Units Scored", f"{ward_count} Wards", f"{total_area_sqkm:.1f} sq km (size corr r={score_area_r:.2f})")
with k2:
    st.metric("Verified Fast DC (>=50 kW)", f"{fast_in_pune} Pune + {fast_border} Border", f"{len(chargers_df)} OCM+OSM stations reviewed")
with k3:
    st.metric("#1 Screening Priority", f"{top1_row['zone_name']}", f"Score {top1_row['opportunity_score']:.1f}/100 ({top1_row['spatial_unit_id']})")
with k4:
    st.metric("Monte Carlo / Grid", f"{mc_runs:,} / {n_wide}", f"{top5_hex_hits}/10 top equal-area hexes in Top 5")

# ------------------------------------------------------------
# SIDEBAR FILTERS (PUNE ONLY)
# ------------------------------------------------------------
st.sidebar.markdown("### Filters (Pune Wards)")
search_query = st.sidebar.text_input("Search ward name or ID", value="", placeholder="e.g. Erandwane, W16, Baner...")
supply_filter = st.sidebar.selectbox(
    "3 km >=50 kW Catchment Status",
    ["All Pune Wards", "Unserved Catchment (0 kW)", "Catchment Covered (>0 kW)"],
)
min_score = st.sidebar.slider("Minimum Opportunity Score", 0.0, 100.0, 0.0, 5.0)

filtered_df = opp_df.copy()
if supply_filter == "Unserved Catchment (0 kW)":
    filtered_df = filtered_df[filtered_df["catchment_fast_kw"] == 0]
elif supply_filter == "Catchment Covered (>0 kW)":
    filtered_df = filtered_df[filtered_df["catchment_fast_kw"] > 0]
filtered_df = filtered_df[filtered_df["opportunity_score"] >= min_score]
if search_query.strip():
    filtered_df = filtered_df[
        filtered_df["zone_name"].str.contains(search_query, case=False, na=False)
        | filtered_df["spatial_unit_id"].str.contains(search_query, case=False, na=False)
    ]

st.sidebar.markdown("---")
st.sidebar.metric("Pune Wards in View", f"{len(filtered_df)} / {ward_count}")
if not filtered_df.empty:
    st.sidebar.metric("Mean Score in View", f"{filtered_df['opportunity_score'].mean():.1f}")
st.sidebar.download_button(
    label="Download Filtered Wards (CSV)",
    data=filtered_df.to_csv(index=False).encode("utf-8"),
    file_name="gridiq_pune_screening.csv",
    mime="text/csv",
    width="stretch",
)

# ------------------------------------------------------------
# THREE VIEWS ONLY: (1) THE ANSWER, (2) THE EVIDENCE, (3) METHOD & LIMITS
# ------------------------------------------------------------
tab_answer, tab_evidence, tab_method = st.tabs([
    "1. The Answer (Top 5 + Map)",
    "2. The Evidence (Drivers, Robustness & Area Report Card)",
    "3. Method & Limits",
])

# ============================================================
# VIEW 1: THE ANSWER (TOP 5 + MAP)
# ============================================================
with tab_answer:
    col_map, col_list = st.columns([6, 5])

    with col_map:
        st.markdown("#### Pune Electoral Wards & Fast-Charger Map")
        charger_mode = st.radio(
            "Charger Markers",
            ["Verified >=50 kW (incl. 3km PCMC border)", "All OCM + OSM Car Stations"],
            horizontal=True,
        )
        visible_chargers = (
            chargers_df[chargers_df["is_fast_charger"]]
            if charger_mode.startswith("Verified")
            else chargers_df
        )

        visible_ids = set(filtered_df["spatial_unit_id"])
        filtered_geojson = {
            **wards_geojson,
            "features": [
                f for f in wards_geojson["features"]
                if f["properties"]["spatial_unit_id"] in visible_ids
            ],
        }

        layers = [
            pdk.Layer(
                "GeoJsonLayer",
                data=filtered_geojson,
                pickable=True,
                stroked=True,
                filled=True,
                get_fill_color="[properties.fill_r, properties.fill_g, properties.fill_b, 155]",
                get_line_color="[255, 255, 255, 210]",
                get_line_width="properties.line_width",
                line_width_min_pixels=1,
            ),
            pdk.Layer(
                "TextLayer",
                data=filtered_df,
                get_position=["centroid_lon", "centroid_lat"],
                get_text="spatial_unit_id",
                get_size=11,
                get_color="[248, 250, 252, 220]",
            ),
        ]
        if not visible_chargers.empty:
            layers.append(
                pdk.Layer(
                    "ScatterplotLayer",
                    data=visible_chargers,
                    get_position=["longitude", "latitude"],
                    get_radius=240,
                    get_fill_color="[16, 185, 129, 240]",
                    get_line_color="[255, 255, 255, 255]",
                    line_width_min_pixels=1.5,
                    pickable=True,
                )
            )

        deck = pdk.Deck(
            layers=layers,
            initial_view_state=pdk.ViewState(
                latitude=float(units_df["centroid_lat"].mean()),
                longitude=float(units_df["centroid_lon"].mean()),
                zoom=11.0,
                pitch=0,
            ),
            map_style=pdk.map_styles.CARTO_DARK,
            tooltip={
                "html": "<b>{zone_name}</b> {station_name}<br/>"
                        "<b>ID:</b> {spatial_unit_id} &bull; <b>Rank:</b> #{rank}<br/>"
                        "<b>Score:</b> {opportunity_score}<br/>"
                        "<b>3km Fast Supply:</b> {catchment_fast_kw} kW",
                "style": {"backgroundColor": "#0F172A", "color": "#F8FAFC", "border": "1px solid #38BDF8"},
            },
        )
        st.pydeck_chart(deck, width="stretch")
        st.caption(
            "Polygons colored by screening score (brighter red/coral = higher opportunity). "
            "Green circles = mapped EV charging stations; Top-5 wards carry thicker boundaries."
        )

    with col_list:
        st.markdown("#### Ranked Top-5 Investigation Shortlist")
        for _, row in top5_df.iterrows():
            st.markdown(
                f"""
                <div class="shortlist-card">
                    <strong>#{int(row['priority_rank'])} — {row['zone_name']} ({row['spatial_unit_id']})</strong>
                    &nbsp;&bull;&nbsp; Score: <strong>{row['opportunity_score']:.1f}/100</strong>
                    &nbsp;&bull;&nbsp; Area: {row['area_sqkm']:.2f} sq km<br/>
                    <strong>Why:</strong> {row['business_rationale']}<br/>
                    <strong>What to verify on site:</strong> {row['site_verification'].replace('Verify on site: ', '')}
                </div>
                """,
                unsafe_allow_html=True,
            )

    with st.expander(f"View Full Filtered Table ({len(filtered_df)} Wards)", expanded=False):
        st.dataframe(
            filtered_df[
                [
                    "rank",
                    "spatial_unit_id",
                    "zone_name",
                    "area_sqkm",
                    "opportunity_score",
                    "commercial_score",
                    "accessibility_score",
                    "supply_gap_score",
                    "catchment_fast_kw",
                    "osm_car_station_count",
                ]
            ],
            width="stretch",
            hide_index=True,
        )

# ============================================================
# VIEW 2: THE EVIDENCE (REPORT CARD, DRIVERS, ROBUSTNESS)
# ============================================================
with tab_evidence:
    st.markdown("#### Area Report Card (Any Pune Ward)")
    selected_ward = st.selectbox(
        "Select a Pune ward to inspect",
        options=opp_df["zone_name"].tolist(),
        index=0,
    )
    w_opp = opp_df[opp_df["zone_name"] == selected_ward].iloc[0]
    w_id = w_opp["spatial_unit_id"]
    w_sens = sens_df[sens_df["spatial_unit_id"] == w_id].iloc[0]
    w_comp = comp_df[comp_df["spatial_unit_id"] == w_id].iloc[0]

    rc1, rc2, rc3, rc4 = st.columns(4)
    rc1.metric("Screening Rank & Score", f"#{int(w_opp['rank'])} / {ward_count}", f"Score {w_opp['opportunity_score']:.2f} / 100")
    rc2.metric("Commercial Activity", f"{w_opp['commercial_score']:.1f} / 100", f"{w_opp['commercial_density']:.2f} weighted POIs / sq km")
    rc3.metric("Road Accessibility", f"{w_opp['accessibility_score']:.1f} / 100", f"{w_opp['road_density_km_per_sqkm']:.2f} weighted km / sq km")
    rc4.metric("Supply Gap (3km >=50kW)", f"{w_opp['supply_gap_score']:.1f} / 100", f"{w_opp['catchment_fast_kw']:.1f} kW decay; {int(w_opp['osm_car_station_count'])} OSM car")

    ev_l, ev_r = st.columns([5, 6])
    with ev_l:
        poi_bars = pd.DataFrame(
            {
                "POI Type": ["Restaurants", "Cafes", "Fast Food", "Offices", "Hotels", "Malls"],
                "Count": [
                    int(w_opp["restaurant_count"]),
                    int(w_opp["cafe_count"]),
                    int(w_opp["fast_food_count"]),
                    int(w_opp["office_count"]),
                    int(w_opp["hotel_count"]),
                    int(w_opp["mall_count"]),
                ],
            }
        )
        fig_poi = px.bar(
            poi_bars,
            x="POI Type",
            y="Count",
            text="Count",
            color="POI Type",
            color_discrete_sequence=["#38BDF8", "#06B6D4", "#818CF8", "#10B981", "#F59E0B", "#EC4899"],
        )
        fig_poi.update_traces(textposition="outside")
        fig_poi.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            height=260,
            margin=dict(l=10, r=10, t=20, b=10),
        )
        st.plotly_chart(fig_poi, width="stretch", config={"displayModeBar": False})

    with ev_r:
        st.markdown(
            f"""
            <div class="report-card">
                <strong>Report Card — {selected_ward} ({w_id}, {w_opp['area_sqkm']:.2f} sq km)</strong><br/>
                &bull; <strong>Classification:</strong> {w_opp['recommendation_type']}<br/>
                &bull; <strong>Monte Carlo Robustness ({int(w_sens['mc_runs']):,} runs):</strong>
                  Rank #{int(w_sens['mc_best_rank'])}–#{int(w_sens['mc_worst_rank'])}
                  (avg #{w_sens['mc_avg_rank']:.1f}; {w_sens['mc_top5_pct']:.1f}% top-5, {w_sens['mc_top10_pct']:.1f}% top-10)<br/>
                &bull; <strong>Method Cross-Checks:</strong>
                  Percentile rank #{int(w_opp['pct_norm_rank'])} &bull;
                  Decorrelated road rank #{int(w_opp['decorr_rank'])} &bull;
                  All-car supply rank #{int(w_opp['enriched_supply_rank'])} &bull;
                  {int(w_sens['hex_top10_hits'])} Top-10 hex hotspot(s)<br/>
                &bull; <strong>Phase 1 &rarr; Phase 2 Shift:</strong>
                  #{int(w_comp['phase1_rank'])} &rarr; #{int(w_comp['phase2_rank'])} ({int(w_comp['rank_delta_p1_to_p2']):+d}) — {w_comp['rank_change_reason']}<br/>
                &bull; <strong>What to verify on site:</strong> {w_opp['site_verification'].replace('Verify on site: ', '')}
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown("#### Driver Diagnostics & Before/After Shortlist Shifts")
    d1, d2 = st.columns(2)
    with d1:
        scatter_df = opp_df.copy()
        scatter_df["Catchment Status"] = scatter_df["catchment_fast_kw"].apply(
            lambda v: "Catchment >0 kW" if v > 0 else "Unserved (0 kW)"
        )
        fig_drivers = px.scatter(
            scatter_df,
            x="commercial_density",
            y="road_density_km_per_sqkm",
            size="area_sqkm",
            color="Catchment Status",
            hover_name="zone_name",
            hover_data={"spatial_unit_id": True, "rank": True, "opportunity_score": ":.1f"},
            title=f"Commercial vs Road Density (r = {comm_acc_r:.2f})",
            color_discrete_map={"Unserved (0 kW)": "#0EA5E9", "Catchment >0 kW": "#10B981"},
        )
        fig_drivers.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=340,
            xaxis_title="Weighted Commercial POIs / sq km",
            yaxis_title="Weighted Road km / sq km",
        )
        st.plotly_chart(fig_drivers, width="stretch", config={"displayModeBar": False})

    with d2:
        fig_area = px.scatter(
            scatter_df,
            x="area_sqkm",
            y="opportunity_score",
            color="Catchment Status",
            hover_name="zone_name",
            hover_data={"spatial_unit_id": True, "rank": True},
            title=f"Opportunity Score vs Ward Area (r = {score_area_r:.2f}, no size bonus)",
            color_discrete_map={"Unserved (0 kW)": "#0EA5E9", "Catchment >0 kW": "#10B981"},
        )
        fig_area.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=340,
            xaxis_title="Ward Area (sq km)",
            yaxis_title="Opportunity Score (0–100)",
        )
        st.plotly_chart(fig_area, width="stretch", config={"displayModeBar": False})

    st.markdown("##### Before / After Shortlist Comparison (Phase 1 Raw Counts -> Phase 2 Upgraded)")
    key_comp_ids = {"W16", "W17", "W20", "W19", "W10", "W12", "W14", "W02"}
    comp_view = comp_df[
        (comp_df["phase2_rank"] <= 5) | (comp_df["spatial_unit_id"].isin(key_comp_ids))
    ][
        [
            "spatial_unit_id",
            "ward_name",
            "area_sqkm",
            "phase1_rank",
            "phase2_rank",
            "rank_delta_p1_to_p2",
            "pct_norm_rank",
            "decorr_rank",
            "enriched_supply_rank",
            "rank_change_reason",
        ]
    ].rename(
        columns={
            "spatial_unit_id": "Ward ID",
            "ward_name": "Ward Name",
            "area_sqkm": "Area (sq km)",
            "phase1_rank": "Phase 1 Raw Rank",
            "phase2_rank": "Phase 2 Rank",
            "rank_delta_p1_to_p2": "Delta",
            "pct_norm_rank": "Pct-Rank",
            "decorr_rank": "Decorr-Road Rank",
            "enriched_supply_rank": "All-Car Supply Rank",
            "rank_change_reason": "Why Rank Changed",
        }
    )
    st.dataframe(comp_view, width="stretch", hide_index=True)

    st.markdown("---")
    st.markdown("#### Robustness Study & Live Weight Explorer")

    top15_sens = sens_df.head(15).copy()
    fig_mc = go.Figure()
    for _, r in top15_sens.iterrows():
        fig_mc.add_trace(
            go.Scatter(
                x=[r["mc_best_rank"], r["mc_worst_rank"]],
                y=[r["ward_name"], r["ward_name"]],
                mode="lines",
                line=dict(color="#38BDF8", width=4),
                showlegend=False,
            )
        )
    fig_mc.add_trace(
        go.Scatter(
            x=top15_sens["mc_avg_rank"],
            y=top15_sens["ward_name"],
            mode="markers",
            marker=dict(color="#10B981", size=9),
            name="Mean MC Rank",
        )
    )
    fig_mc.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        title=f"Rank Spread Across {mc_runs:,} Monte Carlo Weight Draws (Top 15 Baseline Wards)",
        xaxis_title="Rank (1 = Best, lower is better)",
        yaxis=dict(autorange="reversed"),
        height=400,
        margin=dict(l=10, r=20, t=40, b=20),
    )
    st.plotly_chart(fig_mc, width="stretch", config={"displayModeBar": False})

    # Live Weight Explorer — stability message computed 100% live from sim_df
    p1, p2, p3, p4 = st.columns(4)
    if "w_c" not in st.session_state:
        st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.40, 0.35, 0.25
    if p1.button("Baseline (40/35/25)"):
        st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.40, 0.35, 0.25
    if p2.button("Commercial Focus (55/25/20)"):
        st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.55, 0.25, 0.20
    if p3.button("Road Access Focus (25/55/20)"):
        st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.25, 0.55, 0.20
    if p4.button("Supply Gap Focus (20/20/60)"):
        st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.20, 0.20, 0.60

    sc1, sc2, sc3 = st.columns(3)
    w_c = sc1.slider("Commercial Weight", 0.0, 1.0, float(st.session_state.w_c), 0.05)
    w_a = sc2.slider("Road Access Weight", 0.0, 1.0, float(st.session_state.w_a), 0.05)
    w_g = sc3.slider("Supply Gap Weight", 0.0, 1.0, float(st.session_state.w_g), 0.05)

    total_w = w_c + w_a + w_g
    if total_w == 0:
        w1_norm, w2_norm, w3_norm = 0.40, 0.35, 0.25
    else:
        w1_norm, w2_norm, w3_norm = w_c / total_w, w_a / total_w, w_g / total_w

    sim_df = opp_df.copy()
    sim_df["simulated_score"] = (
        w1_norm * sim_df["commercial_score"]
        + w2_norm * sim_df["accessibility_score"]
        + w3_norm * sim_df["supply_gap_score"]
    ).round(2)
    sim_df = sim_df.sort_values(["simulated_score", "spatial_unit_id"], ascending=[False, True]).reset_index(drop=True)
    sim_df["simulated_rank"] = sim_df.index + 1
    sim_df["rank_delta"] = sim_df["rank"] - sim_df["simulated_rank"]

    baseline_top5_ids = set(opp_df.loc[opp_df["rank"] <= 5, "spatial_unit_id"])
    sim_top5_ids = set(sim_df.head(5)["spatial_unit_id"])
    overlap_n = len(baseline_top5_ids & sim_top5_ids)
    max_shift_top10 = int(sim_df.head(10)["rank_delta"].abs().max())

    if overlap_n == 5:
        live_stability_note = f"All 5 baseline Top-5 wards stay in Top 5 under ({w1_norm:.0%}/{w2_norm:.0%}/{w3_norm:.0%})."
    elif overlap_n >= 3:
        live_stability_note = f"{overlap_n} of 5 baseline Top-5 wards hold under ({w1_norm:.0%}/{w2_norm:.0%}/{w3_norm:.0%}); rankings shift by up to {max_shift_top10} places in Top 10."
    else:
        live_stability_note = f"Only {overlap_n} of 5 baseline Top-5 wards hold under ({w1_norm:.0%}/{w2_norm:.0%}/{w3_norm:.0%}) — shortlist is sensitive to this extreme weighting."

    st.info(live_stability_note)
    st.dataframe(
        sim_df.head(10)[
            ["simulated_rank", "spatial_unit_id", "zone_name", "simulated_score", "opportunity_score", "rank_delta"]
        ].rename(
            columns={
                "simulated_rank": "Simulated Rank",
                "spatial_unit_id": "Ward ID",
                "zone_name": "Ward Name",
                "simulated_score": "Simulated Score",
                "opportunity_score": "Baseline Score",
                "rank_delta": "Rank Shift",
            }
        ),
        width="stretch",
        hide_index=True,
    )

# ============================================================
# VIEW 3: METHOD & LIMITS
# ============================================================
with tab_method:
    st.markdown("#### Screening Method, Data Sources & Honest Limits")

    m_col1, m_col2 = st.columns(2)
    with m_col1:
        st.markdown(
            f"""
            <div class="panel-card">
                <strong>What GridIQ Does (and Does Not Do)</strong><br/><br/>
                &bull; <strong>Screening Only:</strong> Identifies which of Pune's {ward_count} electoral wards warrant on-site field engineering first. It does <strong>not</strong> forecast EV demand, charger utilisation, power cost, or ROI.<br/>
                &bull; <strong>Unit of Analysis:</strong> 2022 PMC electoral wards ({ward_count} units, {total_area_sqkm:.1f} sq km total), cross-checked against {len(hex_df)} equal-area (~1.20 sq km) hexagons clipped to Pune.<br/>
                &bull; <strong>Three Density-Normalised Drivers:</strong><br/>
                  1. <em>Commercial Activity (40%):</em> Weighted density of offices (0.30), malls (0.30), hotels (0.20), and restaurants/cafes/fast food (0.20) per sq km.<br/>
                  2. <em>Road Accessibility (35%):</em> Weighted length of intersected OSM major roads (`motorway`..`tertiary`) per sq km in EPSG:32643.<br/>
                  3. <em>Competitive Supply Gap (25%):</em> Inverse 3 km linear distance-decay kW supply over verified &ge;50 kW stations (including PCMC border chargers).
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m_col2:
        st.markdown(
            f"""
            <div class="panel-card">
                <strong>Known Limitations &amp; Risks</strong><br/><br/>
                &bull; <strong>No Real Demand Telemetry:</strong> Ward-level EV registrations or traffic flow counts are unavailable (MH12 RTO totals are city-wide only), so commercial POIs act as a dwell/footfall proxy.<br/>
                &bull; <strong>Unverified OSM Power Ratings:</strong> Most OSM <code>amenity=charging_station</code> points lack kW tags. Strict primary scoring uses verified &ge;50 kW stations; sensitivity testing adds a 22 kW proxy for all non-scooter car stations.<br/>
                &bull; <strong>Euclidean Catchment vs Drive Time:</strong> 3 km decay uses straight-line distance from ward centroids in EPSG:32643 rather than routed road travel times.<br/>
                &bull; <strong>Boundary &amp; Correlation Caveats:</strong> 2022 gazette boundaries cover merged villages (unlike 2017); density reduces POI-vs-road correlation to r={comm_acc_r:.2f} (from 0.86), tested via OLS residualisation (`decorr_rank`).
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("##### Data Sources, Dates & Licenses")
    sources_df = pd.DataFrame(
        [
            {
                "Dataset": "PMC Electoral Wards (2022)",
                "Source": "DataMeet Municipal Spatial Data / PMC Gazette",
                "Coverage in Repo": f"{ward_count} wards ({total_area_sqkm:.1f} sq km)",
                "License / Attribution": "CC BY-SA 2.5 India",
            },
            {
                "Dataset": "Commercial POIs",
                "Source": "OpenStreetMap (Overpass API)",
                "Coverage in Repo": f"{len(pois_df):,} unique POIs ({int(opp_df['office_count'].sum() + opp_df['mall_count'].sum() + opp_df['hotel_count'].sum() + opp_df['food_bev_count'].sum()):,} inside Pune)",
                "License / Attribution": "OpenStreetMap contributors (ODbL)",
            },
            {
                "Dataset": "Major Road Network",
                "Source": "OpenStreetMap (Overpass API)",
                "Coverage in Repo": f"{opp_df['road_length_km'].sum():.1f} km clipped inside Pune",
                "License / Attribution": "OpenStreetMap contributors (ODbL)",
            },
            {
                "Dataset": "Charging Infrastructure",
                "Source": "Open Charge Map (18 DC) + OSM amenity=charging_station (37)",
                "Coverage in Repo": f"{len(chargers_df)} deduplicated car stations ({int(chargers_df['is_fast_charger'].sum())} verified >=50 kW incl. 1 PCMC border)",
                "License / Attribution": "OCM (CC BY-SA 4.0) & OSM (ODbL)",
            },
            {
                "Dataset": "Disclosed Excluded Data",
                "Source": "OSM parking_raw.json & Vahan MH12 RTO total",
                "Coverage in Repo": "61 parking pts in 17/58 wards (sparse); 4,512 Pune EVs (city-wide only)",
                "License / Attribution": "Documented, excluded from scoring model",
            },
        ]
    )
    st.dataframe(sources_df, width="stretch", hide_index=True)

st.markdown("---")
st.markdown(
    f"""
    <div style="text-align: center; color: #64748B; font-size: 12px;">
        ⚡ <strong>GridIQ</strong> &bull; Pune Municipal Area ({ward_count} Electoral Wards, 2022) &bull;
        Built by <strong>Ujwal Hake</strong> &bull; Reproduced via <code>python3 run_pipeline.py</code>
    </div>
    """,
    unsafe_allow_html=True,
)
