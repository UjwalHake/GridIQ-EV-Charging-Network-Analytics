"""
GridIQ — Pune EV Charging Screening Website (Editorial Bento Grid)
=================================================================
A minimal, student-built spatial screening tool answering one question:
"In which parts of Pune should we look at installing EV fast chargers first, and why?"
"""

import html
import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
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
    page_title="GridIQ — Pune EV Charger Screening",
    page_icon="G",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=Inter:wght@400;500;600&display=swap');

    html, body, [class*="css"], .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        background-color: #F6F5F1 !important;
        color: #111827 !important;
    }

    h1, h2, h3, h4, .masthead-title, .card-heading, .kpi-value {
        font-family: 'Plus Jakarta Sans', -apple-system, sans-serif !important;
        letter-spacing: -0.02em;
    }

    #MainMenu, header, footer, [data-testid="collapsedControl"], [data-testid="stSidebar"] {
        display: none !important;
    }

    .block-container {
        max-width: 1180px !important;
        padding-top: 2rem !important;
        padding-bottom: 3.5rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
    }

    /* Editorial Masthead */
    .masthead {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: flex-end;
        gap: 16px;
        padding-bottom: 18px;
        border-bottom: 1px solid #E5E2DA;
        margin-bottom: 18px;
    }
    .eyebrow {
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        color: #1D4ED8;
        margin-bottom: 6px;
    }
    .masthead-title {
        font-size: 30px;
        font-weight: 800;
        line-height: 1.15;
        color: #111827;
        margin: 0;
    }
    .masthead-sub {
        font-size: 14.5px;
        color: #4B5563;
        margin-top: 6px;
        line-height: 1.5;
    }
    .pill-row {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }
    .meta-pill {
        background: #FFFFFF;
        border: 1px solid #E5E2DA;
        border-radius: 999px;
        padding: 5px 12px;
        font-size: 12px;
        font-weight: 600;
        color: #374151;
    }

    /* Navigation Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: transparent;
        border-bottom: 1px solid #E5E2DA;
        padding-bottom: 10px;
        margin-bottom: 20px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 38px;
        background: #FFFFFF !important;
        border: 1px solid #E5E2DA !important;
        border-radius: 999px !important;
        padding: 0 18px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        color: #4B5563 !important;
    }
    .stTabs [aria-selected="true"] {
        background: #111827 !important;
        border-color: #111827 !important;
        color: #FFFFFF !important;
    }
    .stTabs [data-baseweb="tab-highlight"],
    .stTabs [data-baseweb="tab-border"] {
        display: none !important;
    }

    /* Native Bordered Streamlit Bento Containers */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E5E2DA !important;
        border-radius: 16px !important;
        padding: 18px 20px !important;
        box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03) !important;
    }

    /* Bento Grid Cards */
    .bento-card {
        background: #FFFFFF;
        border: 1px solid #E5E2DA;
        border-radius: 16px;
        padding: 22px 24px;
        box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
        height: 100%;
    }
    .bento-soft {
        background: #EFECE5;
        border: 1px solid #E2DDD3;
        border-radius: 16px;
        padding: 20px 22px;
        height: 100%;
    }
    .card-kicker {
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #6B7280;
        margin-bottom: 8px;
    }
    .card-heading {
        font-size: 19px;
        font-weight: 700;
        color: #111827;
        line-height: 1.3;
        margin-bottom: 10px;
    }
    .card-body {
        font-size: 14px;
        color: #374151;
        line-height: 1.65;
    }

    /* 2x2 KPI Bento Tiles */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 12px;
        height: 100%;
    }
    .kpi-tile {
        background: #FFFFFF;
        border: 1px solid #E5E2DA;
        border-radius: 14px;
        padding: 16px 18px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .kpi-label {
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #6B7280;
    }
    .kpi-value {
        font-size: 26px;
        font-weight: 800;
        color: #111827;
        margin: 6px 0 4px 0;
        font-variant-numeric: tabular-nums;
    }
    .kpi-note {
        font-size: 12px;
        color: #4B5563;
        line-height: 1.4;
    }

    /* Ranked Shortlist Cards */
    .rank-card {
        background: #FFFFFF;
        border: 1px solid #E5E2DA;
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 10px;
    }
    .rank-card-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 10px;
        margin-bottom: 6px;
    }
    .rank-title-wrap {
        display: flex;
        align-items: center;
        gap: 9px;
        font-size: 14.5px;
        font-weight: 700;
        color: #111827;
    }
    .rank-num {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        border-radius: 999px;
        background: #111827;
        color: #FFFFFF;
        font-size: 11.5px;
        font-weight: 700;
        flex-shrink: 0;
    }
    .score-badge {
        background: #EFF6FF;
        border: 1px solid #BFDBFE;
        color: #1D4ED8;
        font-size: 12px;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 999px;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
    }
    .rank-meta {
        font-size: 12.5px;
        color: #4B5563;
        line-height: 1.5;
    }
    .rank-meta strong {
        color: #111827;
    }

    /* Driver Progress Bars */
    .bar-row {
        margin-bottom: 12px;
    }
    .bar-label {
        display: flex;
        justify-content: space-between;
        font-size: 13px;
        font-weight: 600;
        color: #1F2937;
        margin-bottom: 5px;
    }
    .bar-track {
        width: 100%;
        height: 8px;
        background: #EFECE5;
        border-radius: 999px;
        overflow: hidden;
    }
    .bar-fill {
        height: 100%;
        border-radius: 999px;
    }
    .bar-sub {
        font-size: 11.5px;
        color: #6B7280;
        margin-top: 3px;
    }

    /* Subtle Divider & Footer */
    .section-gap { height: 14px; }
    .site-footer {
        margin-top: 28px;
        padding-top: 16px;
        border-top: 1px solid #E5E2DA;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 12px;
        font-size: 12.5px;
        color: #6B7280;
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

    rec_lookup = recs.set_index("spatial_unit_id")
    opp = opp.copy()
    opp["zone_name"] = opp["spatial_unit_id"].map(rec_lookup["zone_name"]).fillna(opp["ward_name"])
    opp["recommendation_type"] = opp["spatial_unit_id"].map(rec_lookup["recommendation_type"]).fillna("No data")
    opp["robustness_status"] = opp["spatial_unit_id"].map(rec_lookup["robustness_status"]).fillna("No data")
    opp["business_rationale"] = opp["spatial_unit_id"].map(rec_lookup["business_rationale"]).fillna("No data")
    opp["site_verification"] = opp["spatial_unit_id"].map(rec_lookup["site_verification"]).fillna("No data")

    for feat in wards_geojson.get("features", []):
        feat["properties"]["spatial_unit_id"] = f"W{int(feat['properties']['wardnum']):02d}"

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


def _plain_why(row: pd.Series) -> str:
    """Summarize why a ward ranked here in plain, student-friendly language."""
    total_places = int(
        row["office_count"] + row["mall_count"] + row["hotel_count"] + row["food_bev_count"]
    )
    fast_kw = float(row["catchment_fast_kw"])
    if fast_kw == 0:
        supply_phrase = "no verified 50 kW+ fast chargers within 3 km"
    else:
        supply_phrase = f"{fast_kw:.0f} kW of nearby 50 kW+ supply within 3 km"
    return (
        f"{total_places} mapped busy places ({row['commercial_density']:.1f}/sq km) and "
        f"{row['road_density_km_per_sqkm']:.1f} km/sq km of major roads, with {supply_phrase}."
    )


def _plain_check(row: pd.Series) -> str:
    """Translate site verification into plain action items."""
    parts = ["Check parking lease availability & local power transformer space"]
    if int(row["osm_car_station_count"]) > 0 or float(row["catchment_all_car_kw"]) > 0:
        parts.append("check actual kW rating & queue lines at nearby OSM car chargers")
    return "; ".join(parts) + "."


def _build_simple_pune_map(
    opp_df: pd.DataFrame,
    wards_geojson: dict,
    chargers_df: pd.DataFrame,
    show_all_cars: bool,
) -> go.Figure:
    """Build a flat, minimal light-mode choropleth map of Pune without animation."""
    map_df = opp_df.copy()
    map_df["Score"] = map_df["opportunity_score"].round(1)
    map_df["Rank"] = map_df["rank"].astype(int)

    fig = px.choropleth_map(
        map_df,
        geojson=wards_geojson,
        locations="spatial_unit_id",
        featureidkey="properties.spatial_unit_id",
        color="Score",
        color_continuous_scale=[
            [0.0, "#F1F5F9"],
            [0.4, "#DBEAFE"],
            [0.7, "#60A5FA"],
            [1.0, "#1D4ED8"],
        ],
        range_color=[0, 100],
        hover_name="zone_name",
        hover_data={
            "spatial_unit_id": True,
            "Rank": True,
            "Score": ":.1f",
            "catchment_fast_kw": ":.1f",
        },
        labels={"catchment_fast_kw": "3 km Fast kW"},
        map_style="carto-positron",
        zoom=10.55,
        center={
            "lat": float(map_df["centroid_lat"].mean()),
            "lon": float(map_df["centroid_lon"].mean()),
        },
        opacity=0.68,
    )

    top5 = map_df[map_df["rank"] <= 5].sort_values("rank")
    fig.add_trace(
        go.Scattermap(
            lat=top5["centroid_lat"],
            lon=top5["centroid_lon"],
            mode="markers+text",
            marker=dict(size=18, color="#111827"),
            text=[str(int(r)) for r in top5["rank"]],
            textposition="middle center",
            textfont=dict(color="#FFFFFF", size=11),
            name="Top 5 wards",
            hoverinfo="skip",
        )
    )

    visible_chg = chargers_df if show_all_cars else chargers_df[chargers_df["is_fast_charger"]]
    if not visible_chg.empty:
        fig.add_trace(
            go.Scattermap(
                lat=visible_chg["latitude"],
                lon=visible_chg["longitude"],
                mode="markers",
                marker=dict(size=10, color="#059669"),
                text=visible_chg["station_name"],
                customdata=visible_chg[["power_kw", "source"]],
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "Source: %{customdata[1]} · Power: %{customdata[0]:.0f} kW"
                    "<extra></extra>"
                ),
                name="Mapped chargers",
            )
        )

    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        height=470,
        paper_bgcolor="#FFFFFF",
        coloraxis_colorbar=dict(
            title="Score",
            thickness=10,
            len=0.55,
            y=0.5,
            bgcolor="rgba(255,255,255,0.85)",
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=0.01,
            xanchor="left",
            x=0.01,
            bgcolor="rgba(255,255,255,0.92)",
            font=dict(size=11, color="#111827"),
        ),
    )
    return fig


try:
    data = load_dashboard_data()
except Exception as exc:
    st.error("Could not load processed data. Run `python3 run_pipeline.py` first.")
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
pois_in_pune = int(
    opp_df[["office_count", "mall_count", "hotel_count", "food_bev_count"]].to_numpy().sum()
)
road_km_total = float(opp_df["road_length_km"].sum())
fast_pool_count = int(chargers_df["is_fast_charger"].sum())
fast_pune_count = int(
    ((chargers_df["scope_status"] == "INSIDE_PUNE") & (chargers_df["is_fast_charger"])).sum()
)
fast_border_count = int(
    (
        (chargers_df["scope_status"] == "PCMC_BORDER_CATCHMENT")
        & (chargers_df["is_fast_charger"])
    ).sum()
)
mc_runs = int(sens_df["mc_runs"].iloc[0])
n_wide = int(sens_df["scenarios_tested"].iloc[0])
score_area_r = float(opp_df["opportunity_score"].corr(opp_df["area_sqkm"]))
comm_acc_r = float(opp_df["commercial_score"].corr(opp_df["accessibility_score"]))
top5_df = opp_df[opp_df["rank"] <= 5].sort_values("rank")
top5_hex_hits = int(recs_df.loc[recs_df["is_top5"], "hex_top10_hits"].sum())

w12_comp = comp_df.loc[comp_df["spatial_unit_id"] == "W12"].iloc[0]
w14_comp = comp_df.loc[comp_df["spatial_unit_id"] == "W14"].iloc[0]
w02_comp = comp_df.loc[comp_df["spatial_unit_id"] == "W02"].iloc[0]

# ------------------------------------------------------------
# EDITORIAL MASTHEAD
# ------------------------------------------------------------
st.markdown(
    f"""
    <div class="masthead">
        <div>
            <div class="eyebrow">GridIQ · Pune EV Infrastructure Case Study</div>
            <h1 class="masthead-title">Where should Pune install EV fast chargers next?</h1>
            <div class="masthead-sub">
                A transparent, Pune-only screening study by <strong>Ujwal Hake</strong> — comparing all
                {ward_count} electoral wards (2022 map) to shortlist where field audits should begin.
            </div>
        </div>
        <div class="pill-row">
            <span class="meta-pill">Pune Only ({ward_count} Wards)</span>
            <span class="meta-pill">PCMC = 3 km Border Context</span>
            <span class="meta-pill">Screening Shortlist</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------
# THREE VIEWS ONLY
# ------------------------------------------------------------
tab_answer, tab_evidence, tab_method = st.tabs([
    "01 · The Story & Answer",
    "02 · Explore Any Ward & Evidence",
    "03 · How I Built It & Limits",
])

# ============================================================
# VIEW 1: THE STORY & ANSWER
# ============================================================
with tab_answer:
    hero_left, hero_right = st.columns([7, 5], gap="medium")

    with hero_left:
        st.markdown(
            f"""
            <div class="bento-card">
                <div class="card-kicker">How I Spotted the Problem</div>
                <div class="card-heading">Raw counts tricked my first model — busy central Pune was being hidden by large suburbs.</div>
                <div class="card-body">
                    When I mapped public EV chargers around Pune, most fast stations clustered along highways and near the
                    PCMC border. Yet when I first counted shops and roads by ward, big outer wards like
                    <strong>Aundh–Balewadi</strong> looked #1 simply because they cover more land ({w12_comp['area_sqkm']:.1f} sq km vs. 1–6 sq km in the city centre).
                    <br/><br/>
                    To fix that, I measured every ward <strong>per square kilometre</strong>, added major road lengths,
                    cross-checked Open Charge Map against OpenStreetMap, and counted existing <strong>50 kW+ chargers within 3 km</strong>
                    (even just across the PCMC border). That uncovered five compact, under-served wards in central Pune.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with hero_right:
        st.markdown(
            f"""
            <div class="kpi-grid">
                <div class="kpi-tile">
                    <div class="kpi-label">Study Area</div>
                    <div class="kpi-value">{ward_count} wards</div>
                    <div class="kpi-note">{total_area_sqkm:.0f} sq km across Pune (2022 PMC boundaries)</div>
                </div>
                <div class="kpi-tile">
                    <div class="kpi-label">Busy Places Mapped</div>
                    <div class="kpi-value">{pois_in_pune:,}</div>
                    <div class="kpi-note">Offices, malls, hotels, restaurants &amp; cafes inside Pune</div>
                </div>
                <div class="kpi-tile">
                    <div class="kpi-label">Roads Measured</div>
                    <div class="kpi-value">{road_km_total:,.0f} km</div>
                    <div class="kpi-note">Clipped arterial &amp; collector road lengths inside wards</div>
                </div>
                <div class="kpi-tile">
                    <div class="kpi-label">Verified 50 kW+ Pool</div>
                    <div class="kpi-value">{fast_pool_count} stations</div>
                    <div class="kpi-note">{fast_pune_count} inside Pune + {fast_border_count} across PCMC border ({len(chargers_df)} total reviewed)</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-gap"></div>', unsafe_allow_html=True)

    # Main Answer Bento Row: Simple Flat Map + Top 5 Cards
    map_col, list_col = st.columns([6, 6], gap="medium")

    with map_col:
        with st.container(border=True):
            st.markdown(
                """
                <div class="card-kicker">Pune Screening Map</div>
                <div class="card-heading">Where the highest-scoring wards sit</div>
                """,
                unsafe_allow_html=True,
            )
            show_all_cars = st.checkbox(
                "Also show unverified-kW OSM & sub-50 kW stations",
                value=False,
            )
            map_fig = _build_simple_pune_map(
                opp_df=opp_df,
                wards_geojson=wards_geojson,
                chargers_df=chargers_df,
                show_all_cars=show_all_cars,
            )
            st.plotly_chart(
                map_fig,
                width="stretch",
                config={"scrollZoom": False, "displayModeBar": False},
            )
            st.markdown(
                """
                <div class="kpi-note" style="margin-top: 8px;">
                    Darker blue wards score higher. Numbered black dots mark the Top 5; green dots show existing chargers.
                </div>
                """,
                unsafe_allow_html=True,
            )

    with list_col:
        cards_html = []
        for _, row in top5_df.iterrows():
            wname = html.escape(str(row["zone_name"]))
            wid = html.escape(str(row["spatial_unit_id"]))
            why_txt = html.escape(_plain_why(row))
            chk_txt = html.escape(_plain_check(row))
            cards_html.append(
                f'<div class="rank-card">'
                f'<div class="rank-card-top">'
                f'<div class="rank-title-wrap"><span class="rank-num">{int(row["rank"])}</span>'
                f'<span>{wname} <span style="color:#6B7280;font-weight:500;">({wid})</span></span></div>'
                f'<span class="score-badge">{row["opportunity_score"]:.1f} / 100</span>'
                f'</div>'
                f'<div class="rank-meta"><strong>Why:</strong> {why_txt}<br/>'
                f'<strong>Check on site:</strong> {chk_txt}</div>'
                f'</div>'
            )
        st.markdown(
            f'<div class="bento-soft">'
            f'<div class="card-kicker">The Shortlist</div>'
            f'<div class="card-heading">Top 5 Pune areas to investigate first</div>'
            f'{"".join(cards_html)}</div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-gap"></div>', unsafe_allow_html=True)

    # Bottom Insight Strip: What Changed My Mind
    st.markdown(
        '<div class="card-kicker" style="margin-top:6px;">What Fixing My First Draft Revealed</div>',
        unsafe_allow_html=True,
    )
    ins1, ins2, ins3 = st.columns(3, gap="medium")
    with ins1:
        st.markdown(
            f"""
            <div class="bento-card">
                <div class="card-kicker">01 · Cross-Border Supply</div>
                <div class="card-heading" style="font-size:16px;">Aundh–Balewadi dropped #{int(w12_comp['phase1_rank'])} → #{int(w12_comp['phase2_rank'])}</div>
                <div class="card-body" style="font-size:13px;">
                    Raw counts made Aundh look #1. Counting 3 km spillover from Baner (75 kW) and PCMC Wakad (60 kW),
                    plus {int(w12_comp['osm_car_station_count'])} OSM car stations in Aundh, showed it is much better served than central Pune.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with ins2:
        st.markdown(
            f"""
            <div class="bento-card">
                <div class="card-kicker">02 · Size Bias Fixed</div>
                <div class="card-heading" style="font-size:16px;">Pashan–Bawdhan dropped #{int(w14_comp['phase1_rank'])} → #{int(w14_comp['phase2_rank'])}</div>
                <div class="card-body" style="font-size:13px;">
                    A {w14_comp['area_sqkm']:.1f} sq km suburb shouldn't beat a dense 2 sq km market just because it covers more area.
                    Dividing by area flipped the score-vs-size correlation to <strong>r = {score_area_r:.2f}</strong>.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with ins3:
        st.markdown(
            f"""
            <div class="bento-card">
                <div class="card-kicker">03 · Two Charger Sources</div>
                <div class="card-heading" style="font-size:16px;">Tingrenagar dropped #{int(w02_comp['phase1_rank'])} → #{int(w02_comp['phase2_rank'])}</div>
                <div class="card-body" style="font-size:13px;">
                    Open Charge Map missed a 60 kW station near Pune Airport mapped on OpenStreetMap.
                    Combining both sources caught it immediately instead of recommending an already-served ward.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ============================================================
# VIEW 2: EXPLORE ANY WARD & EVIDENCE
# ============================================================
with tab_evidence:
    st.markdown(
        """
        <div class="bento-card" style="margin-bottom:14px;">
            <div class="card-kicker">Ward Report Card</div>
            <div class="card-heading">Inspect any of Pune's 58 wards</div>
            <div class="card-body">
                Pick a ward below (or filter the full table) to see its score, three driver values, nearby chargers,
                how sensitive its rank is across 1,000 weight tests, and what a team needs to verify in person.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    f1, f2, f3 = st.columns([5, 3, 2])
    selected_ward = f1.selectbox(
        "Choose a Pune ward",
        options=opp_df["zone_name"].tolist(),
        index=0,
    )
    search_filter = f2.text_input(
        "Filter full table by name or ID",
        value="",
        placeholder="e.g. Baner, W12, Pune Station...",
    )
    f3.markdown('<div style="height:28px;"></div>', unsafe_allow_html=True)
    f3.download_button(
        label="Export CSV",
        data=opp_df.to_csv(index=False).encode("utf-8"),
        file_name="gridiq_pune_58_wards.csv",
        mime="text/csv",
        width="stretch",
    )

    w_opp = opp_df[opp_df["zone_name"] == selected_ward].iloc[0]
    w_id = w_opp["spatial_unit_id"]
    w_sens = sens_df[sens_df["spatial_unit_id"] == w_id].iloc[0]
    w_comp = comp_df[comp_df["spatial_unit_id"] == w_id].iloc[0]

    # Report Card Bento Row
    rc_left, rc_mid, rc_right = st.columns([4, 4, 4], gap="medium")

    with rc_left:
        st.markdown(
            f"""
            <div class="bento-card">
                <div class="card-kicker">Selected Ward · {html.escape(str(w_id))}</div>
                <div class="card-heading">{html.escape(str(selected_ward))}</div>
                <div style="display:flex; gap:10px; flex-wrap:wrap; margin:10px 0 14px 0;">
                    <span class="score-badge">Rank #{int(w_opp['rank'])} of {ward_count}</span>
                    <span class="meta-pill">Score {w_opp['opportunity_score']:.1f} / 100</span>
                    <span class="meta-pill">{w_opp['area_sqkm']:.2f} sq km</span>
                </div>
                <div class="card-body" style="font-size:13px;">
                    <strong>Why it scored here:</strong> {html.escape(_plain_why(w_opp))}<br/><br/>
                    <strong>Phase 1 → Phase 2 change:</strong> #{int(w_comp['phase1_rank'])} → #{int(w_comp['phase2_rank'])}
                    ({int(w_comp['rank_delta_p1_to_p2']):+d} places). {html.escape(str(w_comp['rank_change_reason']))}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with rc_mid:
        c_val = float(w_opp["commercial_score"])
        a_val = float(w_opp["accessibility_score"])
        g_val = float(w_opp["supply_gap_score"])
        st.markdown(
            f"""
            <div class="bento-card">
                <div class="card-kicker">The Three Score Drivers (0–100)</div>
                <div class="bar-row">
                    <div class="bar-label"><span>Busy Places Density (40%)</span><span>{c_val:.1f}</span></div>
                    <div class="bar-track"><div class="bar-fill" style="width:{c_val:.1f}%;background:#1D4ED8;"></div></div>
                    <div class="bar-sub">{w_opp['commercial_density']:.2f} weighted venues per sq km</div>
                </div>
                <div class="bar-row">
                    <div class="bar-label"><span>Main Road Access (35%)</span><span>{a_val:.1f}</span></div>
                    <div class="bar-track"><div class="bar-fill" style="width:{a_val:.1f}%;background:#0F766E;"></div></div>
                    <div class="bar-sub">{w_opp['road_density_km_per_sqkm']:.2f} weighted road km per sq km</div>
                </div>
                <div class="bar-row" style="margin-bottom:0;">
                    <div class="bar-label"><span>Missing 50 kW+ Chargers (25%)</span><span>{g_val:.1f}</span></div>
                    <div class="bar-track"><div class="bar-fill" style="width:{g_val:.1f}%;background:#B45309;"></div></div>
                    <div class="bar-sub">{w_opp['catchment_fast_kw']:.1f} kW within 3 km · {int(w_opp['osm_car_station_count'])} OSM car stations in ward</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with rc_right:
        st.markdown(
            f"""
            <div class="bento-soft">
                <div class="card-kicker">Stability &amp; What to Check On Site</div>
                <div class="card-body" style="font-size:13px;">
                    <strong>Across {int(w_sens['mc_runs']):,} weight tests:</strong>
                    ranked between <strong>#{int(w_sens['mc_best_rank'])} and #{int(w_sens['mc_worst_rank'])}</strong>
                    (landed in Top 10 in <strong>{w_sens['mc_top10_pct']:.0f}%</strong> of runs;
                    {int(w_sens['hex_top10_hits'])} Top-10 equal-size hex hit(s)).<br/><br/>
                    <strong>Cross-checks:</strong>
                    Percentile rank #{int(w_opp['pct_norm_rank'])} ·
                    All-car supply rank #{int(w_opp['enriched_supply_rank'])}.<br/><br/>
                    <strong>What to verify on site:</strong> {html.escape(_plain_check(w_opp))}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-gap"></div>', unsafe_allow_html=True)

    # Evidence Charts Row
    ev_left, ev_right = st.columns([5, 7], gap="medium")

    with ev_left:
        with st.container(border=True):
            st.markdown(
                """
                <div class="card-kicker">Mapped Venues in Selected Ward</div>
                <div class="card-heading" style="font-size:16px;">What kinds of busy places sit here?</div>
                """,
                unsafe_allow_html=True,
            )
            poi_bars = pd.DataFrame(
                {
                    "Category": ["Restaurants", "Cafes", "Fast Food", "Offices", "Hotels", "Malls"],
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
                x="Count",
                y="Category",
                orientation="h",
                text="Count",
                color_discrete_sequence=["#1D4ED8"],
            )
            fig_poi.update_traces(textposition="outside")
            fig_poi.update_layout(
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                height=260,
                margin=dict(l=10, r=30, t=10, b=10),
                xaxis_title="Count in ward",
                yaxis_title=None,
                yaxis=dict(autorange="reversed"),
            )
            st.plotly_chart(fig_poi, width="stretch", config={"displayModeBar": False})

    with ev_right:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="card-kicker">Size-Bias &amp; Robustness Proof</div>
                <div class="card-heading" style="font-size:16px;">Do bigger wards win unfairly? No (r = {score_area_r:.2f})</div>
                """,
                unsafe_allow_html=True,
            )
            scatter_df = opp_df.copy()
            scatter_df["Group"] = scatter_df.apply(
                lambda r: (
                    "Top 5"
                    if r["rank"] <= 5
                    else ("Within 3 km of 50 kW+" if r["catchment_fast_kw"] > 0 else "Other wards")
                ),
                axis=1,
            )
            fig_area = px.scatter(
                scatter_df,
                x="area_sqkm",
                y="opportunity_score",
                color="Group",
                hover_name="zone_name",
                hover_data={"spatial_unit_id": True, "rank": True},
                color_discrete_map={
                    "Top 5": "#1D4ED8",
                    "Within 3 km of 50 kW+": "#059669",
                    "Other wards": "#9CA3AF",
                },
            )
            fig_area.update_layout(
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                height=260,
                margin=dict(l=10, r=10, t=10, b=10),
                xaxis_title="Ward area (sq km)",
                yaxis_title="Score (0–100)",
                legend=dict(orientation="h", y=1.12, x=0, title=None),
            )
            st.plotly_chart(fig_area, width="stretch", config={"displayModeBar": False})

    st.markdown('<div class="section-gap"></div>', unsafe_allow_html=True)

    # Interactive Priority Tester + Filtered Full Table
    test_left, test_right = st.columns([6, 6], gap="medium")

    with test_left:
        with st.container(border=True):
            st.markdown(
                """
                <div class="card-kicker">Interactive Sanity Check</div>
                <div class="card-heading" style="font-size:17px;">Try changing the 3 priorities yourself</div>
                """,
                unsafe_allow_html=True,
            )
            b1, b2, b3, b4 = st.columns(4)
            if "w_c" not in st.session_state:
                st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.40, 0.35, 0.25
            if b1.button("Balanced (40/35/25)"):
                st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.40, 0.35, 0.25
            if b2.button("Busy Places (55/25/20)"):
                st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.55, 0.25, 0.20
            if b3.button("Road Access (25/55/20)"):
                st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.25, 0.55, 0.20
            if b4.button("Missing Chargers (20/20/60)"):
                st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.20, 0.20, 0.60

            s1, s2, s3 = st.columns(3)
            w_c = s1.slider("Busy Places", 0.0, 1.0, float(st.session_state.w_c), 0.05)
            w_a = s2.slider("Road Access", 0.0, 1.0, float(st.session_state.w_a), 0.05)
            w_g = s3.slider("Missing Chargers", 0.0, 1.0, float(st.session_state.w_g), 0.05)

            total_w = w_c + w_a + w_g
            if total_w == 0:
                w1_n, w2_n, w3_n = 0.40, 0.35, 0.25
            else:
                w1_n, w2_n, w3_n = w_c / total_w, w_a / total_w, w_g / total_w

            sim_df = opp_df.copy()
            sim_df["sim_score"] = (
                w1_n * sim_df["commercial_score"]
                + w2_n * sim_df["accessibility_score"]
                + w3_n * sim_df["supply_gap_score"]
            ).round(1)
            sim_df = sim_df.sort_values(
                ["sim_score", "spatial_unit_id"], ascending=[False, True]
            ).reset_index(drop=True)
            sim_df["sim_rank"] = sim_df.index + 1
            sim_df["shift"] = sim_df["rank"] - sim_df["sim_rank"]

            overlap_n = len(
                set(opp_df.loc[opp_df["rank"] <= 5, "spatial_unit_id"])
                & set(sim_df.head(5)["spatial_unit_id"])
            )
            max_shift = int(sim_df.head(10)["shift"].abs().max())

            if overlap_n == 5:
                live_msg = f"All 5 original Top-5 wards stay in Top 5 under ({w1_n:.0%}/{w2_n:.0%}/{w3_n:.0%})."
            elif overlap_n >= 3:
                live_msg = f"{overlap_n} of 5 original Top-5 wards hold under ({w1_n:.0%}/{w2_n:.0%}/{w3_n:.0%}); Top-10 ranks shift by up to {max_shift} places."
            else:
                live_msg = f"Only {overlap_n} of 5 original Top-5 wards hold under ({w1_n:.0%}/{w2_n:.0%}/{w3_n:.0%}) — shortlist shifts strongly with these weights."

            st.info(live_msg)
            st.dataframe(
                sim_df.head(8)[["sim_rank", "spatial_unit_id", "zone_name", "sim_score", "shift"]].rename(
                    columns={
                        "sim_rank": "New Rank",
                        "spatial_unit_id": "ID",
                        "zone_name": "Ward",
                        "sim_score": "Score",
                        "shift": "Shift",
                    }
                ),
                width="stretch",
                hide_index=True,
            )

    with test_right:
        table_df = opp_df.copy()
        if search_filter.strip():
            table_df = table_df[
                table_df["zone_name"].str.contains(search_filter, case=False, na=False)
                | table_df["spatial_unit_id"].str.contains(search_filter, case=False, na=False)
            ]
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="card-kicker">Full Ward Ranking</div>
                <div class="card-heading" style="font-size:17px;">Showing {len(table_df)} of {ward_count} Pune wards</div>
                """,
                unsafe_allow_html=True,
            )
            st.dataframe(
                table_df[
                    [
                        "rank",
                        "spatial_unit_id",
                        "zone_name",
                        "area_sqkm",
                        "opportunity_score",
                        "catchment_fast_kw",
                        "osm_car_station_count",
                    ]
                ].rename(
                    columns={
                        "rank": "Rank",
                        "spatial_unit_id": "ID",
                        "zone_name": "Ward Name",
                        "area_sqkm": "Area (sq km)",
                        "opportunity_score": "Score",
                        "catchment_fast_kw": "3km Fast kW",
                        "osm_car_station_count": "OSM Car Stns",
                    }
                ),
                width="stretch",
                height=360,
                hide_index=True,
            )

# ============================================================
# VIEW 3: HOW I BUILT IT & LIMITS
# ============================================================
with tab_method:
    m1, m2, m3 = st.columns(3, gap="medium")

    with m1:
        st.markdown(
            f"""
            <div class="bento-card">
                <div class="card-kicker">Step 01 · Simple Scoring Formula</div>
                <div class="card-heading" style="font-size:17px;">Three fair questions per sq km</div>
                <div class="card-body" style="font-size:13.5px;">
                    Every ward in Pune ({ward_count} wards from the 2022 PMC boundary) is scored from 0 to 100:<br/><br/>
                    <strong>1. Busy Places (40%)</strong> — offices, malls, hotels, restaurants, cafes &amp; fast food per sq km.<br/><br/>
                    <strong>2. Road Access (35%)</strong> — actual km of major roads inside the ward per sq km.<br/><br/>
                    <strong>3. Missing Fast Chargers (25%)</strong> — inverse of verified 50 kW+ fast chargers within 3 km (including PCMC border chargers).
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m2:
        st.markdown(
            f"""
            <div class="bento-card">
                <div class="card-kicker">Step 02 · How I Checked My Work</div>
                <div class="card-heading" style="font-size:17px;">Tested without relying on ward borders</div>
                <div class="card-body" style="font-size:13.5px;">
                    • <strong>Tested {mc_runs:,} random weight combos &amp; {n_wide} wide grids:</strong> Top-2 wards stayed in the Top 10 in 100% of runs.<br/><br/>
                    • <strong>Re-ran on {len(hex_df)} equal-size hexagons (~1.2 sq km each):</strong> All Top-5 wards contain Top-10 hex hotspots ({top5_hex_hits}/10 total).<br/><br/>
                    • <strong>Checked correlation (r = {comm_acc_r:.2f}):</strong> Re-scoring with uncorrelated road residuals still kept 4 of the Top 5.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m3:
        st.markdown(
            """
            <div class="bento-soft">
                <div class="card-kicker">Step 03 · Honest Limits</div>
                <div class="card-heading" style="font-size:17px;">What this model cannot tell you</div>
                <div class="card-body" style="font-size:13.5px;">
                    • <strong>Not a demand or profit forecast:</strong> Tells teams where to visit first, not how much revenue a charger will earn.<br/><br/>
                    • <strong>No ward-level EV counts:</strong> RTO totals (4,512 Pune EVs) only cover the whole city, so busy shops act as a footfall stand-in.<br/><br/>
                    • <strong>Unrated OSM chargers:</strong> Only 4 stations have verified 50 kW+ labels; most OSM pins miss power ratings.<br/><br/>
                    • <strong>Straight-line 3 km:</strong> Real Pune traffic and one-ways can stretch 3 km driving distance.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-gap"></div>', unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown(
            """
            <div class="card-kicker">Open Data &amp; Reproducibility</div>
            <div class="card-heading" style="font-size:17px;">Sources, licenses &amp; excluded datasets</div>
            """,
            unsafe_allow_html=True,
        )
        sources_df = pd.DataFrame(
            [
                {
                    "Dataset": "Pune Electoral Wards (2022)",
                    "Where it came from": "DataMeet / PMC Official Gazette",
                    "What's used": f"{ward_count} wards ({total_area_sqkm:.1f} sq km)",
                    "License": "CC BY-SA 2.5 India",
                },
                {
                    "Dataset": "Commercial Places & Major Roads",
                    "Where it came from": "OpenStreetMap (Overpass API)",
                    "What's used": f"{len(pois_df):,} POIs ({pois_in_pune:,} inside Pune) & {road_km_total:,.1f} km clipped roads",
                    "License": "© OpenStreetMap contributors (ODbL)",
                },
                {
                    "Dataset": "EV Charging Stations",
                    "Where it came from": "Open Charge Map + OpenStreetMap",
                    "What's used": f"{len(chargers_df)} deduplicated car stations ({fast_pool_count} verified >=50 kW incl. PCMC border)",
                    "License": "CC BY-SA 4.0 / ODbL",
                },
                {
                    "Dataset": "Excluded Data (Disclosed)",
                    "Where it came from": "OSM Parking & Vahan RTO Totals",
                    "What's used": "61 parking pins in 17/58 wards (too sparse) & 4,512 Pune EVs (city-wide only)",
                    "License": "Excluded from score calculation",
                },
            ]
        )
        st.dataframe(sources_df, width="stretch", hide_index=True)

st.markdown(
    f"""
    <div class="site-footer">
        <span><strong>GridIQ</strong> · Pune EV Charging Screening Study ({ward_count} Electoral Wards, 2022)</span>
        <span>Built by <strong>Ujwal Hake</strong> · Reproduced with <code>python3 run_pipeline.py</code></span>
    </div>
    """,
    unsafe_allow_html=True,
)
