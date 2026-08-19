import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk
import geopandas as gpd
from pathlib import Path

# ============================================================
# GRIDiQ — EV CHARGING NETWORK EXPANSION INTELLIGENCE
# Geospatial Spatial Optimization & Screening Model | Pune & PCMC
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
GEO_DIR = BASE_DIR.parent / "02_Data"

# ------------------------------------------------------------
# PAGE CONFIGURATION
# ------------------------------------------------------------
st.set_page_config(
    page_title="GRIDiQ | EV Network Optimization Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------
# CUSTOM DESIGN SYSTEM & RESTRAINED AESTHETIC CSS
# ------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:ital,wght@0,300;0,400;0,500;0,600;0,700;0,800;1,400&display=swap');

    /* Global Theme Overrides */
    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
        background-color: #0B0F17 !important;
        color: #F1F5F9 !important;
    }

    /* Hide Default Streamlit Chrome */
    #MainMenu, header, footer {
        visibility: hidden !important;
    }
    
    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 3rem !important;
        max-width: 1480px !important;
    }

    /* Brand Control Header Box */
    .brand-container {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 22px 28px;
        margin-bottom: 20px;
        box-shadow: 0 12px 30px -10px rgba(0, 0, 0, 0.5);
    }

    .brand-left {
        display: flex;
        align-items: center;
        gap: 18px;
    }

    .brand-icon-box {
        width: 52px;
        height: 52px;
        background: linear-gradient(135deg, #0EA5E9 0%, #0284C7 100%);
        border-radius: 14px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 28px;
        box-shadow: 0 6px 18px rgba(14, 165, 233, 0.35);
    }

    .brand-name {
        font-size: 28px;
        font-weight: 800;
        letter-spacing: -0.6px;
        color: #FFFFFF;
        line-height: 1.1;
    }

    .brand-sub {
        font-size: 13px;
        font-weight: 500;
        color: #94A3B8;
        margin-top: 3px;
    }

    .brand-badge {
        background: rgba(14, 165, 233, 0.12);
        border: 1px solid rgba(14, 165, 233, 0.3);
        color: #38BDF8;
        padding: 6px 14px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.6px;
        text-transform: uppercase;
    }

    /* Disclaimer & Credibility Box */
    .credibility-box {
        background: rgba(30, 41, 59, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-left: 4px solid #64748B;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 20px;
        font-size: 13px;
        line-height: 1.5;
        color: #94A3B8;
    }
    .credibility-box strong { color: #E2E8F0; }

    /* KPI Cards */
    .kpi-box {
        background: #1E293B;
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
        height: 100%;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }

    .kpi-box:hover {
        transform: translateY(-2px);
        border-color: rgba(56, 189, 248, 0.3);
    }

    .kpi-title {
        font-size: 11px;
        font-weight: 750;
        text-transform: uppercase;
        letter-spacing: 0.9px;
        color: #94A3B8;
    }

    .kpi-num {
        font-size: 30px;
        font-weight: 800;
        line-height: 1.1;
        color: #F8FAFC;
        margin-top: 6px;
        margin-bottom: 4px;
    }

    .kpi-subtext {
        font-size: 11px;
        color: #64748B;
    }

    .border-emerald { border-left: 4px solid #10B981 !important; }
    .border-sky { border-left: 4px solid #38BDF8 !important; }
    .border-amber { border-left: 4px solid #F59E0B !important; }
    .border-indigo { border-left: 4px solid #818CF8 !important; }

    /* Executive Recommendation Banner */
    .exec-banner {
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.9) 0%, rgba(30, 41, 59, 0.9) 100%);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-left: 5px solid #0EA5E9;
        border-radius: 14px;
        padding: 22px 26px;
        margin-top: 10px;
        margin-bottom: 24px;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.3);
    }

    .exec-tag {
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 1.2px;
        text-transform: uppercase;
        color: #38BDF8;
        margin-bottom: 6px;
    }

    .exec-heading {
        font-size: 22px;
        font-weight: 800;
        color: #F8FAFC;
        margin-bottom: 8px;
    }

    .exec-body {
        font-size: 14px;
        line-height: 1.6;
        color: #CBD5E1;
        max-width: 1100px;
    }

    /* Cards & Containers */
    .card-panel {
        background: #1E293B;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 22px 24px;
        margin-bottom: 20px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
    }

    .card-title {
        font-size: 17px;
        font-weight: 750;
        color: #F8FAFC;
        margin-bottom: 4px;
    }

    .card-subtitle {
        font-size: 12px;
        color: #94A3B8;
        margin-bottom: 16px;
    }

    /* Analyst Note Callout */
    .analyst-note {
        background: rgba(129, 140, 248, 0.08);
        border: 1px solid rgba(129, 140, 248, 0.22);
        border-radius: 12px;
        padding: 16px 18px;
        font-size: 13px;
        line-height: 1.55;
        color: #C7D2FE;
        margin-top: 12px;
    }
    
    .analyst-note strong {
        color: #818CF8;
    }

    /* Streamlit Tabs Customization */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #1E293B;
        padding: 6px 10px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.08);
    }

    .stTabs [data-baseweb="tab"] {
        height: 42px;
        border-radius: 8px;
        color: #94A3B8;
        font-weight: 600;
        font-size: 14px;
        padding: 0 18px;
        border: none !important;
    }

    .stTabs [aria-selected="true"] {
        background-color: #0EA5E9 !important;
        color: #FFFFFF !important;
        font-weight: 700;
    }

    /* Action Badges */
    .badge-primary { background: rgba(16, 185, 129, 0.2); border: 1px solid #10B981; color: #34D399; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 700; }
    .badge-assess { background: rgba(245, 158, 11, 0.2); border: 1px solid #F59E0B; color: #FBBF24; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 700; }
    .badge-secondary { background: rgba(56, 189, 248, 0.2); border: 1px solid #38BDF8; color: #38BDF8; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 700; }
    .badge-pcmc { background: rgba(168, 85, 247, 0.2); border: 1px solid #A855F7; color: #C084FC; padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: 700; }

    /* Pipeline Flow */
    .pipeline-step {
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 12px 14px;
        text-align: center;
        font-size: 12px;
        color: #CBD5E1;
    }
    .pipeline-step strong { color: #38BDF8; display: block; margin-bottom: 2px; font-size: 13px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------
# DATA LOADER & ENRICHMENT
# ------------------------------------------------------------
@st.cache_data
def load_and_enrich_data():
    recs = pd.read_csv(DATA_DIR / "gridiq_final_recommendations.csv")
    opp = pd.read_csv(DATA_DIR / "gridiq_opportunity_score.csv")
    sens = pd.read_csv(DATA_DIR / "gridiq_sensitivity_summary.csv")
    chargers = pd.read_csv(DATA_DIR / "chargers_clean.csv")
    pois = pd.read_csv(DATA_DIR / "pois_clean.csv")

    pune_geo = gpd.read_file(GEO_DIR / "Raw" / "Boundaries" / "pune-admin-wards_2017.geojson")
    pcmc_geo = gpd.read_file(GEO_DIR / "Processed" / "PCMC_Wards_Corrected.geojson")

    name_map = dict(zip(recs["spatial_unit_id"], recs["zone_name"]))
    rec_type_map = dict(zip(recs["spatial_unit_id"], recs["recommendation_type"]))
    robust_map = dict(zip(recs["spatial_unit_id"], recs["robustness_status"]))
    rationale_map = dict(zip(recs["spatial_unit_id"], recs["business_rationale"]))

    # Centroid Calculations
    pune_map = {}
    for idx, row in pune_geo.iterrows():
        unit_id = f"PUNE_{idx+1:02d}"
        c = row.geometry.centroid
        pune_map[unit_id] = (c.y, c.x)

    pcmc_map = {}
    for idx, row in pcmc_geo.iterrows():
        w = str(row["wardnum"])
        w_clean = w.split("_")[0] if "_" in w else w
        unit_id = f"PCMC_{int(w_clean):02d}"
        c = row.geometry.centroid
        if unit_id not in pcmc_map:
            pcmc_map[unit_id] = []
        pcmc_map[unit_id].append((c.y, c.x))

    pcmc_centroids = {}
    for uid, coords in pcmc_map.items():
        pcmc_centroids[uid] = (
            sum(c[0] for c in coords) / len(coords),
            sum(c[1] for c in coords) / len(coords),
        )

    pcmc_centroids["PCMC_65"] = (18.6412, 73.8124)
    pcmc_centroids["PCMC_66"] = (18.6321, 73.8215)

    geo_map = {**pune_map, **pcmc_centroids}

    opp["zone_name"] = opp["spatial_unit_id"].map(name_map).fillna(opp["spatial_unit_id"])
    opp["latitude"] = opp["spatial_unit_id"].map(lambda x: geo_map.get(x, (18.52, 73.85))[0])
    opp["longitude"] = opp["spatial_unit_id"].map(lambda x: geo_map.get(x, (18.52, 73.85))[1])
    opp["recommendation_type"] = opp["spatial_unit_id"].map(rec_type_map).fillna("Secondary Expansion Candidate")
    opp["robustness_status"] = opp["spatial_unit_id"].map(robust_map).fillna("Standard Stability")
    opp["business_rationale"] = opp["spatial_unit_id"].map(rationale_map).fillna(
        "Standard spatial unit evaluated in spatial optimization model."
    )

    return recs, opp, sens, chargers, pois


try:
    recs_df, opp_df, sens_df, chargers_df, pois_df = load_and_enrich_data()
except Exception as e:
    st.error("Failed to load GridIQ datasets. Please check file paths.")
    st.code(str(e))
    st.stop()

# ------------------------------------------------------------
# HEADER BRANDING BANNER
# ------------------------------------------------------------
st.markdown(
    """
    <div class="brand-container">
        <div class="brand-left">
            <div class="brand-icon-box">⚡</div>
            <div>
                <div class="brand-name">GRIDiQ Intelligence</div>
                <div class="brand-sub">
                    Interactive EV Charging Network Decision Dashboard &nbsp;•&nbsp; Spatial Screening Model (Pune + PCMC)
                </div>
            </div>
        </div>
        <div class="brand-badge">
            Data Science Project
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------
# CREDIBILITY & METHODOLOGY DISCLAIMER
# ------------------------------------------------------------
st.markdown(
    """
    <div class="credibility-box">
        ℹ️ <strong>GridIQ Credibility & Data Distinction Notice:</strong> GridIQ is an interactive spatial screening model designed to identify where 
        <em>detailed site investigation</em> should begin. The Opportunity Score is a relative prioritization metric (Commercial 40%, 
        Accessibility 35%, Supply Gap 25%) — it is <u>not</u> live telemetry or a prediction of actual charging demand. 
        Study area contains <strong>18 unique operational DC stations</strong> (19 raw charger records), of which <strong>14 are spatially assigned</strong> 
        to model units in the spatial analysis join.
    </div>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------
# SIDEBAR CONTROLS & LOGICAL FILTERS
# ------------------------------------------------------------
st.sidebar.markdown("### 🎛️ Analytical Controls")
st.sidebar.markdown("Filter spatial units and supply gap parameters.")

# Region Filter
region_choice = st.sidebar.selectbox(
    "Select Target Region",
    options=["All Regions (81 Zones)", "Pune Admin Wards (15)", "PCMC Wards (66)"],
    index=0,
)

# Supply Gap Status Filter
supply_choice = st.sidebar.selectbox(
    "Fast Charger Supply Status",
    options=["All Zones", "Unserved Wards Only (0 Stations)", "Served Wards (>0 Stations)"],
    index=0,
)

# Opportunity Score Threshold Slider
min_score = st.sidebar.slider(
    "Min Opportunity Score Threshold",
    min_value=0.0,
    max_value=100.0,
    value=0.0,
    step=5.0,
)

# Ward Search Filter
search_ward = st.sidebar.text_input(
    "🔍 Search Ward / Zone Name",
    value="",
    placeholder="e.g. Ghole Road, Aundh, 54...",
)

# Filter Dataframe Logic
filtered_df = opp_df.copy()

if region_choice == "Pune Admin Wards (15)":
    filtered_df = filtered_df[filtered_df["area"] == "Pune"]
elif region_choice == "PCMC Wards (66)":
    filtered_df = filtered_df[filtered_df["area"] == "PCMC"]

if supply_choice == "Unserved Wards Only (0 Stations)":
    filtered_df = filtered_df[filtered_df["dc_station_count"] == 0]
elif supply_choice == "Served Wards (>0 Stations)":
    filtered_df = filtered_df[filtered_df["dc_station_count"] > 0]

filtered_df = filtered_df[filtered_df["opportunity_score"] >= min_score]

if search_ward.strip():
    filtered_df = filtered_df[
        filtered_df["zone_name"].str.contains(search_ward, case=False, na=False)
        | filtered_df["spatial_unit_id"].str.contains(search_ward, case=False, na=False)
    ]

# Sidebar Quick Metrics Summary Box
st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 Active View Summary")
st.sidebar.metric("Filtered Spatial Units", f"{len(filtered_df)} / {len(opp_df)}")
if not filtered_df.empty:
    st.sidebar.metric("Avg Opportunity Score", f"{filtered_df['opportunity_score'].mean():.1f}")
    unserved_count = (filtered_df["dc_station_count"] == 0).sum()
    st.sidebar.metric("Unserved Wards in View", f"{unserved_count}")

st.sidebar.markdown("---")
# Data Export Button
csv_data = filtered_df.to_csv(index=False).encode("utf-8")
st.sidebar.download_button(
    label="📥 Export Filtered Dataset (CSV)",
    data=csv_data,
    file_name="gridiq_filtered_opportunity_analysis.csv",
    mime="text/csv",
)

# ------------------------------------------------------------
# MAIN DASHBOARD TABS
# ------------------------------------------------------------
tab_overview, tab_map, tab_rankings, tab_sensitivity, tab_inspector = st.tabs([
    "📊 Executive Summary",
    "🗺️ Spatial Map Explorer",
    "🏆 Priority & Strategic Matrix",
    "🎛️ Sensitivity Simulator (MCDM)",
    "🔍 Ward & POI Inspector",
])

# ============================================================
# TAB 1: EXECUTIVE SUMMARY
# ============================================================
with tab_overview:
    # Top Ground Truth KPI Metrics Row
    k1, k2, k3, k4 = st.columns(4)

    ev_regs = 6829
    total_chargers = len(chargers_df)
    total_pois = len(pois_df)
    top_ward = opp_df.sort_values("opportunity_score", ascending=False).iloc[0]["zone_name"]

    with k1:
        st.markdown(
            f"""
            <div class="kpi-box border-emerald">
                <div class="kpi-title">EV Demand Context</div>
                <div class="kpi-num">{ev_regs:,}</div>
                <div class="kpi-subtext">Pure EV Registrations (RTO Level Context)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with k2:
        st.markdown(
            f"""
            <div class="kpi-box border-sky">
                <div class="kpi-title">Operational DC Stations</div>
                <div class="kpi-num">18 Stations</div>
                <div class="kpi-subtext">14 spatially assigned to model units</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with k3:
        st.markdown(
            f"""
            <div class="kpi-box border-amber">
                <div class="kpi-title">Commercial POIs Evaluated</div>
                <div class="kpi-num">{total_pois:,}</div>
                <div class="kpi-subtext">1,015 Restaurants • 590 Offices • 172 Hotels • 69 Malls</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with k4:
        st.markdown(
            f"""
            <div class="kpi-box border-indigo">
                <div class="kpi-title">#1 Opportunity Target</div>
                <div class="kpi-num" style="font-size: 20px; line-height: 1.4; font-weight: 800;">{top_ward.replace('Admin Ward ', '')}</div>
                <div class="kpi-subtext">Score: 80.52 • 0 DC Stations</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Executive Decision Banner
    st.markdown(
        """
        <div class="exec-banner">
            <div class="exec-tag">🎯 Key Business Decision Recommendation</div>
            <div class="exec-heading">Primary Expansion Investigation Targets: Ghole Road & Dhole Patil Road</div>
            <div class="exec-body">
                Spatial optimization modeling highlights <strong>Admin Ward 02 (Ghole Road)</strong> [Score: 80.52] and 
                <strong>Admin Ward 05 (Dhole Patil Road)</strong> [Score: 76.39] as highest-confidence site investigation priorities. 
                Both zones combine strong road accessibility and commercial activity with <strong>0 spatially assigned DC Fast Chargers</strong>. 
                Their #1 and #2 rankings remained <strong>100% stable across all 7 sensitivity scenarios tested</strong>.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Analytical Pipeline Visual Flow
    st.markdown(
        """
        <div class="card-panel">
            <div class="card-title">GridIQ Data-Driven Decision Pipeline</div>
            <div class="card-subtitle">End-to-end analytical framework from raw spatial data to site investigation priorities</div>
            <div style="display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; margin-top: 10px;">
                <div class="pipeline-step">
                    <strong>1. Raw Data</strong>
                    POIs, Roads, Chargers & EV Context
                </div>
                <div class="pipeline-step">
                    <strong>2. Spatial Join</strong>
                    81 Spatial Units (15 Pune + 66 PCMC)
                </div>
                <div class="pipeline-step">
                    <strong>3. MCDM Scoring</strong>
                    Commercial (40%), Access (35%), Gap (25%)
                </div>
                <div class="pipeline-step">
                    <strong>4. Sensitivity</strong>
                    7 Weight Scenarios Tested
                </div>
                <div class="pipeline-step">
                    <strong>5. Screening</strong>
                    Identify Unserved High-Score Wards
                </div>
                <div class="pipeline-step">
                    <strong>6. Action Plan</strong>
                    Site Feasibility & Grid Audit
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Overview Two-Column Layout
    col_left, col_right = st.columns([6, 5])

    with col_left:
        st.markdown(
            """
            <div class="card-panel">
                <div class="card-title">Top 6 Expansion Screening Rankings</div>
                <div class="card-subtitle">Model-derived opportunity scores across Pune & PCMC</div>
            """,
            unsafe_allow_html=True,
        )

        top_preview = opp_df.sort_values("opportunity_score", ascending=False).head(6)

        fig_top_bar = px.bar(
            top_preview,
            x="opportunity_score",
            y="zone_name",
            orientation="h",
            color="area",
            color_discrete_map={"Pune": "#0EA5E9", "PCMC": "#10B981"},
            text="opportunity_score",
        )
        fig_top_bar.update_traces(
            texttemplate="%{text:.1f}",
            textposition="outside",
            marker=dict(line=dict(width=0)),
        )
        fig_top_bar.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=40, t=10, b=10),
            height=320,
            xaxis_title="Opportunity Score (0-100)",
            yaxis_title=None,
            font=dict(family="Plus Jakarta Sans", color="#CBD5E1"),
            legend=dict(title=None, orientation="h", y=1.1, x=0.8),
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_top_bar, use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    with col_right:
        st.markdown(
            """
            <div class="card-panel">
                <div class="card-title">Core Strategic Takeaways</div>
                <div class="card-subtitle">Answers to key business expansion questions</div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div style="font-size: 13px; line-height: 1.6; color: #E2E8F0;">
                <div style="margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px solid rgba(255,255,255,0.06);">
                    <strong style="color: #38BDF8;">01. Primary Unserved Targets: Ghole Rd & Dhole Patil Rd</strong><br>
                    Ghole Road (Score: 80.52) and Dhole Patil Road (Score: 76.39) rank highest overall with high commercial activity and road density, but 0 assigned DC chargers.
                </div>
                <div style="margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px solid rgba(255,255,255,0.06);">
                    <strong style="color: #F59E0B;">02. Strategic Advisory: Aundh (#3 Rank, 4 DC Stations)</strong><br>
                    Aundh has the highest commercial score (72.9) but already contains 4 active DC stations. <em>Recommendation: Assess charger utilization prior to deploying new capital.</em>
                </div>
                <div>
                    <strong style="color: #34D399;">03. PCMC Regional Priority: Ward 54 (Zone D)</strong><br>
                    Ward 54 is PCMC's highest candidate (Score: 35.34), representing relative local priority within PCMC, though not a robust overall top-10 target.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

# ============================================================
# TAB 2: SPATIAL MAP EXPLORER
# ============================================================
with tab_map:
    st.markdown(
        """
        <div class="card-panel">
            <div class="card-title">Geospatial Distribution of Opportunity & Network Infrastructure</div>
            <div class="card-subtitle">
                Interactive spatial visualization combining Ward Opportunity Hotspots (sized & colored by score), 
                Fast Charging Stations (⚡ Emerald Green), and Commercial POIs across Pune & PCMC.
            </div>
        """,
        unsafe_allow_html=True,
    )

    # Control Bar
    m1, m2, m3, m4 = st.columns([4, 3, 3, 3])
    with m1:
        map_engine = st.radio(
            "Select Map Engine",
            ["Pydeck 3D/2D GL Map", "Plotly Interactive Map"],
            index=0,
            horizontal=True,
        )
    with m2:
        show_chargers = st.checkbox("Show Fast DC Chargers (⚡)", value=True)
    with m3:
        show_pois = st.checkbox("Show Commercial POIs (📍)", value=False)
    with m4:
        show_labels = st.checkbox("Show Ward Text Labels (🏷️)", value=True)

    # Optional POI Category Filter
    if show_pois:
        poi_cat_choice = st.selectbox(
            "Filter POI Category on Map",
            ["All Categories"] + sorted(pois_df["category"].dropna().unique().tolist()),
            index=0,
        )
        if poi_cat_choice != "All Categories":
            active_pois = pois_df[pois_df["category"] == poi_cat_choice]
        else:
            active_pois = pois_df
    else:
        active_pois = pois_df

    # Map Encoding Legend Box
    st.markdown(
        """
        <div style="background: rgba(15, 23, 42, 0.7); border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 10px 14px; margin-bottom: 16px; font-size: 12px; color: #CBD5E1; display: flex; gap: 20px; flex-wrap: wrap; align-items: center;">
            <span><strong>🗺️ Map Legend Encoding:</strong></span>
            <span>🔵 <strong>Circle Size:</strong> Model-Derived Opportunity Score (0–100)</span>
            <span>🎨 <strong>Color Gradient:</strong> Opportunity Score Intensity (Sky Blue ➔ Cyan)</span>
            <span>🟢 <strong>Green Marker (⚡):</strong> Fast DC Charging Stations</span>
            <span>🟡 <strong>Amber Marker (📍):</strong> Commercial POIs</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if map_engine == "Pydeck 3D/2D GL Map":
        layers = []

        # Layer 1: Opportunity Spatial Units
        opp_layer = pdk.Layer(
            "ScatterplotLayer",
            data=filtered_df,
            get_position=["longitude", "latitude"],
            get_radius="opportunity_score * 25 + 250",
            get_fill_color="[14 + opportunity_score * 2, 165 - opportunity_score, 233, 170]",
            get_line_color="[255, 255, 255, 240]",
            line_width_min_pixels=1.5,
            pickable=True,
            auto_highlight=True,
        )
        layers.append(opp_layer)

        # Layer 2: Ward Text Labels
        if show_labels and not filtered_df.empty:
            label_layer = pdk.Layer(
                "TextLayer",
                data=filtered_df,
                get_position=["longitude", "latitude"],
                get_text="zone_name",
                get_size=12,
                get_color="[248, 250, 252, 230]",
                get_angle=0,
                get_text_anchor='"middle"',
                get_alignment_baseline='"bottom"',
            )
            layers.append(label_layer)

        # Layer 3: Fast DC Chargers
        if show_chargers and not chargers_df.empty:
            charger_layer = pdk.Layer(
                "ScatterplotLayer",
                data=chargers_df,
                get_position=["longitude", "latitude"],
                get_radius=320,
                get_fill_color="[16, 185, 129, 240]",  # Emerald Green
                get_line_color="[255, 255, 255, 255]",
                line_width_min_pixels=2,
                pickable=True,
            )
            layers.append(charger_layer)

        # Layer 4: POIs
        if show_pois and not active_pois.empty:
            poi_sample = active_pois.sample(min(600, len(active_pois)), random_state=42)
            poi_layer = pdk.Layer(
                "ScatterplotLayer",
                data=poi_sample,
                get_position=["longitude", "latitude"],
                get_radius=120,
                get_fill_color="[245, 158, 11, 190]",  # Amber
                pickable=True,
            )
            layers.append(poi_layer)

        view_state = pdk.ViewState(
            latitude=18.5400,
            longitude=73.8400,
            zoom=11,
            pitch=25,
            bearing=0,
        )

        deck = pdk.Deck(
            layers=layers,
            initial_view_state=view_state,
            map_style=pdk.map_styles.CARTO_DARK,
            tooltip={
                "html": "<b>Zone / Station:</b> {zone_name}<br/>"
                        "<b>Opportunity Score:</b> {opportunity_score:.1f}<br/>"
                        "<b>DC Stations:</b> {dc_station_count}<br/>"
                        "<b>Commercial Score:</b> {commercial_score:.1f}<br/>"
                        "<b>Accessibility Score:</b> {accessibility_score:.1f}",
                "style": {"backgroundColor": "#0F172A", "color": "#F8FAFC", "border": "1px solid #38BDF8"},
            },
        )
        st.pydeck_chart(deck, use_container_width=True)

    else:
        # Plotly Interactive Map View
        fig_plotly_map = px.scatter_map(
            filtered_df,
            lat="latitude",
            lon="longitude",
            size="opportunity_score",
            color="opportunity_score",
            color_continuous_scale="Turbo",
            hover_name="zone_name",
            hover_data={
                "spatial_unit_id": True,
                "opportunity_score": ":.1f",
                "dc_station_count": True,
                "commercial_score": ":.1f",
                "accessibility_score": ":.1f",
            },
            zoom=10.5,
            center={"lat": 18.5400, "lon": 73.8400},
            map_style="carto-darkmatter",
        )

        if show_chargers and not chargers_df.empty:
            fig_plotly_map.add_trace(
                go.Scattermap(
                    lat=chargers_df["latitude"],
                    lon=chargers_df["longitude"],
                    mode="markers",
                    marker=dict(size=10, color="#10B981"),
                    name="Fast DC Chargers (⚡)",
                    hovertext=chargers_df["station_name"] + " (" + chargers_df["operator"].fillna("Unknown") + ")",
                )
            )

        fig_plotly_map.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0),
            height=540,
            font=dict(family="Plus Jakarta Sans", color="#CBD5E1"),
        )
        st.plotly_chart(fig_plotly_map, use_container_width=True, config={"displayModeBar": True})

    # Spatial Analytics Summary Panel Below Map
    st.markdown("<br>", unsafe_allow_html=True)
    sa1, sa2 = st.columns([5, 7])

    with sa1:
        st.markdown(
            """
            <div class="analyst-note" style="height: 100%;">
                📍 <strong>Geospatial Map Analyst Observations:</strong><br/>
                • <strong>Central Pune Deficit:</strong> Core urban wards (Ghole Rd, Dhole Patil Rd) contain dense POI clusters and primary arterial roads but lack assigned DC stations.<br/>
                • <strong>Highway Charger Placement:</strong> Existing DC chargers (Green dots) are predominantly located along outer bypass routes.<br/>
                • <strong>PCMC Distribution:</strong> PCMC spatial units show lower average scores, with Ward 54 emerging as the key relative local priority node.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with sa2:
        st.markdown("##### 🌐 Spatial Units Geo-Coordinate Lookup Table")
        st.dataframe(
            filtered_df[["spatial_unit_id", "zone_name", "area", "latitude", "longitude", "opportunity_score", "dc_station_count"]].rename(columns={
                "spatial_unit_id": "Unit ID",
                "zone_name": "Ward Name",
                "area": "Region",
                "latitude": "Latitude",
                "longitude": "Longitude",
                "opportunity_score": "Score",
                "dc_station_count": "DC Chargers",
            }).sort_values("Score", ascending=False),
            use_container_width=True,
            height=180,
        )

    st.markdown("</div>", unsafe_allow_html=True)

# ============================================================
# TAB 3: PRIORITY RANKINGS & STRATEGIC MATRIX
# ============================================================
with tab_rankings:
    r_col1, r_col2 = st.columns([6, 5])

    with r_col1:
        st.markdown(
            """
            <div class="card-panel">
                <div class="card-title">Spatial Unit Opportunity Rankings</div>
                <div class="card-subtitle">Model-derived scores combining Commercial (40%), Accessibility (35%), and Supply Gap (25%)</div>
            """,
            unsafe_allow_html=True,
        )

        display_rankings = filtered_df.sort_values("opportunity_score", ascending=False).head(15)

        fig_full_bar = px.bar(
            display_rankings,
            x="opportunity_score",
            y="zone_name",
            orientation="h",
            color="dc_station_count",
            color_continuous_scale="Blues",
            text="opportunity_score",
            labels={"dc_station_count": "DC Stations"},
        )
        fig_full_bar.update_traces(
            texttemplate="%{text:.1f}",
            textposition="outside",
        )
        fig_full_bar.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=40, t=10, b=10),
            height=520,
            xaxis_title="Opportunity Score (0-100)",
            yaxis_title=None,
            font=dict(family="Plus Jakarta Sans", color="#CBD5E1"),
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_full_bar, use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    with r_col2:
        st.markdown(
            """
            <div class="card-panel">
                <div class="card-title">Commercial Density vs Accessibility Matrix</div>
                <div class="card-subtitle">Bubble size represents assigned DC station count</div>
            """,
            unsafe_allow_html=True,
        )

        fig_matrix = px.scatter(
            filtered_df,
            x="commercial_score",
            y="accessibility_score",
            size=filtered_df["dc_station_count"] + 1,
            color="area",
            hover_name="zone_name",
            hover_data={
                "opportunity_score": ":.1f",
                "dc_station_count": True,
                "commercial_score": ":.1f",
                "accessibility_score": ":.1f",
            },
            color_discrete_map={"Pune": "#0EA5E9", "PCMC": "#10B981"},
        )

        # Highlight Top Wards
        robust_wards = filtered_df[filtered_df["spatial_unit_id"].isin(["PUNE_02", "PUNE_05", "PUNE_07", "PUNE_03", "PUNE_01"])]
        if not robust_wards.empty:
            fig_matrix.add_trace(
                go.Scatter(
                    x=robust_wards["commercial_score"],
                    y=robust_wards["accessibility_score"],
                    mode="markers+text",
                    text=robust_wards["zone_name"].apply(lambda x: x.replace('Admin Ward ', '')),
                    textposition="top center",
                    marker=dict(size=14, color="#F59E0B", symbol="diamond"),
                    name="Top Priority Candidates",
                )
            )

        fig_matrix.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=20, t=20, b=10),
            height=520,
            xaxis_title="Commercial Activity Score",
            yaxis_title="Accessibility Score",
            font=dict(family="Plus Jakarta Sans", color="#CBD5E1"),
            legend=dict(orientation="h", y=1.08, x=0.5, xanchor="center"),
        )
        st.plotly_chart(fig_matrix, use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

# ============================================================
# TAB 4: SENSITIVITY SIMULATOR (MCDM TOOL)
# ============================================================
with tab_sensitivity:
    st.markdown(
        """
        <div class="card-panel">
            <div class="card-title">Multi-Criteria Sensitivity & Robustness Simulator</div>
            <div class="card-subtitle">
                Test alternative model assumptions (7 weighting scenarios evaluated). Select a preset or adjust sliders to demonstrate live score & ranking shifts.
            </div>
        """,
        unsafe_allow_html=True,
    )

    # Preset Buttons Row
    st.markdown("##### Quick Weighting Scenario Presets")
    p1, p2, p3, p4 = st.columns(4)
    
    if "w_c" not in st.session_state:
        st.session_state.w_c = 0.30
        st.session_state.w_a = 0.45
        st.session_state.w_g = 0.25

    with p1:
        if st.button("Baseline Model (40/35/25)"):
            st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.40, 0.35, 0.25
    with p2:
        if st.button("Accessibility Focus (30/45/25)"):
            st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.30, 0.45, 0.25
    with p3:
        if st.button("Commercial Focus (55/25/20)"):
            st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.55, 0.25, 0.20
    with p4:
        if st.button("Supply Gap Focus (20/20/60)"):
            st.session_state.w_c, st.session_state.w_a, st.session_state.w_g = 0.20, 0.20, 0.60

    st.markdown("<br>", unsafe_allow_html=True)

    s_col1, s_col2, s_col3 = st.columns(3)

    with s_col1:
        w_comm = st.slider("Commercial Activity Weight (w1)", 0.0, 1.0, float(st.session_state.w_c), 0.05)
    with s_col2:
        w_access = st.slider("Road Accessibility Weight (w2)", 0.0, 1.0, float(st.session_state.w_a), 0.05)
    with s_col3:
        w_gap = st.slider("Supply Deficit Weight (w3)", 0.0, 1.0, float(st.session_state.w_g), 0.05)

    total_w = w_comm + w_access + w_gap
    if total_w == 0:
        w_comm, w_access, w_gap = 0.40, 0.35, 0.25
        total_w = 1.0

    w1_norm = w_comm / total_w
    w2_norm = w_access / total_w
    w3_norm = w_gap / total_w

    st.caption(f"Normalized Active Model Weights: **Commercial ({w1_norm:.0%})** • **Accessibility ({w2_norm:.0%})** • **Supply Gap ({w3_norm:.0%})**")

    # Dynamic Score Recalculation
    sim_df = opp_df.copy()
    sim_df["simulated_score"] = (
        w1_norm * sim_df["commercial_score"]
        + w2_norm * sim_df["accessibility_score"]
        + w3_norm * sim_df["supply_gap_score"]
    )
    sim_df["simulated_rank"] = sim_df["simulated_score"].rank(ascending=False, method="min").astype(int)
    sim_df["rank_delta"] = sim_df["rank"] - sim_df["simulated_rank"]

    sim_cols1, sim_cols2 = st.columns([6, 5])

    with sim_cols1:
        st.markdown("##### Simulated Top 10 Priority Zones")
        sim_top10 = sim_df.sort_values("simulated_rank").head(10)
        
        display_sim = sim_top10[[
            "simulated_rank", "zone_name", "area", "simulated_score", "opportunity_score", "rank_delta"
        ]].rename(columns={
            "simulated_rank": "New Rank",
            "zone_name": "Zone Name",
            "area": "Region",
            "simulated_score": "Simulated Score",
            "opportunity_score": "Baseline Score",
            "rank_delta": "Rank Change",
        })

        st.dataframe(
            display_sim.style.format({
                "Simulated Score": "{:.1f}",
                "Baseline Score": "{:.1f}",
                "Rank Change": "{:+d}",
            }),
            use_container_width=True,
            height=380,
        )

    with sim_cols2:
        st.markdown("##### Baseline vs Simulated Opportunity Score")
        fig_sim_comp = go.Figure()

        top_sim_zones = sim_top10.head(7)
        fig_sim_comp.add_trace(go.Bar(
            y=top_sim_zones["zone_name"],
            x=top_sim_zones["opportunity_score"],
            name="Baseline (40/35/25)",
            orientation="h",
            marker_color="#38BDF8",
        ))
        fig_sim_comp.add_trace(go.Bar(
            y=top_sim_zones["zone_name"],
            x=top_sim_zones["simulated_score"],
            name="Simulated Scenario",
            orientation="h",
            marker_color="#10B981",
        ))

        fig_sim_comp.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=20, t=10, b=10),
            height=380,
            barmode="group",
            font=dict(family="Plus Jakarta Sans", color="#CBD5E1"),
            legend=dict(orientation="h", y=1.1, x=0.5, xanchor="center"),
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_sim_comp, use_container_width=True, config={"displayModeBar": False})

    st.markdown(
        """
        <div class="analyst-note">
            🧪 <strong>Sensitivity & Robustness Analysis Summary:</strong> Across 7 tested weighting scenarios, 
            Ghole Road, Dhole Patil Road, Nagar Road, and Kothrud remained in the Top 10 <strong>7 out of 7 times (100% stability)</strong>. 
            This demonstrates that high rankings are driven by genuine spatial fundamentals rather than arbitrary weight selection.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

# ============================================================
# TAB 5: WARD & POI INSPECTOR
# ============================================================
with tab_inspector:
    st.markdown(
        """
        <div class="card-panel">
            <div class="card-title">Zone-Level Analytical Drilldown & Action Plan</div>
            <div class="card-subtitle">Examine specific spatial unit score drivers, POI distribution, and site validation requirements</div>
        """,
        unsafe_allow_html=True,
    )

    selected_zone = st.selectbox(
        "Select Spatial Unit / Ward to Inspect",
        options=opp_df["zone_name"].tolist(),
        index=0,
    )

    zone_data = opp_df[opp_df["zone_name"] == selected_zone].iloc[0]

    # Ward Overview Metrics
    w_m1, w_m2, w_m3, w_m4 = st.columns(4)
    with w_m1:
        st.metric("Overall Rank", f"#{zone_data['rank']} of {len(opp_df)}")
    with w_m2:
        st.metric("Opportunity Score", f"{zone_data['opportunity_score']:.2f} / 100")
    with w_m3:
        st.metric("Assigned Fast DC Stations", f"{int(zone_data['dc_station_count'])} Stations")
    with w_m4:
        st.metric("Supply Gap Deficit", f"{zone_data['supply_gap_score']:.0f}%")

    st.markdown("---")

    # Detailed Cards
    ic1, ic2 = st.columns([5, 6])

    with ic1:
        st.markdown("##### Commercial POI Composition")
        poi_counts = pd.DataFrame({
            "POI Category": ["Restaurants", "Offices", "Hotels", "Malls"],
            "Count": [
                zone_data["restaurant_count"],
                zone_data["office_count"],
                zone_data["hotel_count"],
                zone_data["mall_count"],
            ],
        })

        fig_poi_bar = px.bar(
            poi_counts,
            x="POI Category",
            y="Count",
            color="POI Category",
            color_discrete_sequence=["#38BDF8", "#10B981", "#F59E0B", "#A855F7"],
            text="Count",
        )
        fig_poi_bar.update_traces(textposition="outside")
        fig_poi_bar.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=10, t=20, b=10),
            height=280,
            showlegend=False,
            font=dict(family="Plus Jakarta Sans", color="#CBD5E1"),
        )
        st.plotly_chart(fig_poi_bar, use_container_width=True, config={"displayModeBar": False})

    with ic2:
        st.markdown("##### Score Driver Radar Profile")
        radar_categories = ["Commercial Density", "Road Accessibility", "Supply Gap Deficit"]
        radar_values = [
            zone_data["commercial_score"],
            zone_data["accessibility_score"],
            zone_data["supply_gap_score"],
        ]

        fig_radar = go.Figure()
        fig_radar.add_trace(go.Scatterpolar(
            r=radar_values + [radar_values[0]],
            theta=radar_categories + [radar_categories[0]],
            fill="toself",
            fillcolor="rgba(56, 189, 248, 0.25)",
            line=dict(color="#38BDF8", width=2),
            name=selected_zone,
        ))
        fig_radar.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            polar=dict(
                radialaxis=dict(visible=True, range=[0, 100], color="#94A3B8"),
                angularaxis=dict(color="#F8FAFC"),
            ),
            margin=dict(l=40, r=40, t=20, b=20),
            height=280,
            showlegend=False,
        )
        st.plotly_chart(fig_radar, use_container_width=True, config={"displayModeBar": False})

    # Business Rationale & Recommended Next Steps Box
    st.markdown(
        f"""
        <div class="analyst-note">
            📌 <strong>Analyst Strategic Rationale for {selected_zone}:</strong><br>
            {zone_data['business_rationale']}
            <br/><br/>
            <strong>Model Robustness Status:</strong> {zone_data['robustness_status']}
            <hr style="border-color: rgba(255,255,255,0.1); margin: 12px 0;"/>
            <strong>📋 Site-Level Feasibility Checklist for Next Steps:</strong><br/>
            1. ⚡ <strong>Electrical Grid Feasibility:</strong> Verify MSEDCL transformer capacity and sub-station distance.<br/>
            2. 🏢 <strong>Real Estate Availability:</strong> Audit commercial parking lot agreements & lease terms.<br/>
            3. 🚗 <strong>Traffic & Access Inspection:</strong> Conduct physical footfall and vehicle dwell-time study.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

# ------------------------------------------------------------
# FOOTER
# ------------------------------------------------------------
st.markdown("---")
st.markdown(
    """
    <div style="text-align: center; color: #64748B; font-size: 12px; padding: 10px 0;">
        ⚡ <strong>GRIDiQ EV Charging Network Optimization Model</strong> • Pune & PCMC Region • Data Science Capstone Project
        <br/>
        Multi-Criteria Decision Analysis (MCDM) Spatial Screening Framework
    </div>
    """,
    unsafe_allow_html=True,
)