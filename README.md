# GridIQ — Pune EV Charging Site Screening

> **60-Second Summary:** GridIQ helps charge-point operators, commercial property owners, fleet operators, real-estate developers, and municipal planners decide **which parts of Pune to investigate first** for installing EV fast chargers—and shows the evidence and honest limits behind every rank. It screens all **58 Pune electoral wards (2022 PMC boundaries, 506.9 sq km)** using three density-normalised open datasets: commercial venue density (`40%`), clipped major-road length density (`35%`), and a 3 km distance-decay fast-charger gap over verified `>=50 kW` stations (`25%`). **PCMC is excluded from scoring** and included strictly as **3 km border-context competition** for adjacent Pune wards such as Baner and Aundh. Density normalisation removes large-ward size bias (score vs. ward area $r = -0.51$) and uncovers Pune's central commercial deficit: **`W16` (Fergusson College–Erandwane)**, **`W17` (Shaniwar Peth–Navi Peth)**, **`W20` (Pune Station)**, **`W19` (Rasta Peth)**, and **`W10` (Shivajinagar)** rank top 5 across both wards and an independent 423-cell equal-area hexagon grid. GridIQ is a **screening tool**—it shortlists wards for field audits rather than predicting demand, revenue, or ROI.

**Live Dashboard:** [gridiq-ev-charging.streamlit.app](https://gridiq-ev-charging.streamlit.app/)

---

## Decision, Clients & Deliverables

- **Clients:** Charge-point operators (CPOs), mall/hotel/office owners, fleet operators, real-estate developers, and municipal planners.
- **Core Decision:** *"In which parts of Pune should we investigate installing chargers first, and why?"*
- **Deliverables:**
  1. **Top-5 Shortlist** with a computed *"why"* line and *"what to verify on site"* checklist per ward.
  2. **Area Report Card** (for any of the 58 wards in the [3-view Streamlit dashboard](https://gridiq-ev-charging.streamlit.app/)) showing opportunity score, driver densities, supply status, Monte Carlo robustness, and on-site checks.

---

## Method & Upgrades Over Legacy Baseline

Each ward $i \in \{W01, \dots, W58\}$ is scored on a $0\text{–}100$ composite index using min-max normalised densities:

1. **Commercial Activity Density (`40%`):** Weighted count of deduplicated OpenStreetMap POIs inside the ward divided by ward area ($\text{km}^2$): `office` (`0.30`), `mall` (`0.30`), `hotel` (`0.20`), and combined food & beverage (`restaurant` + `cafe` + `fast_food`, `0.20`).
2. **Road Accessibility Density (`35%`):** Major OSM roads (`motorway`/`trunk` `1.00`, `primary` `0.85`, `secondary` `0.70`, `tertiary` `0.50`) clipped to each ward polygon in UTM Zone 43N (`EPSG:32643`), summed by weighted km, and divided by ward area ($\text{km}^2$). Replacing the legacy way-count proxy removes segment-splitting bias and reduces commercial-vs-road correlation from $r=0.86$ down to $r=0.42$.
3. **Competitive Supply Gap (`25%`):** Cross-checks Open Charge Map (18 DC stations) with OpenStreetMap `amenity=charging_station` (37 elements; two-wheeler/private points excluded, deduplicated at `150 m`), yielding **40 unique car stations** (**4 verified `>=50 kW`** across Pune + PCMC border). Supply is modelled as a **3 km centroid linear distance-decay kW pool**, inverted into a gap score (`100 - min_max(catchment_fast_kw)`).

---

## Key Results & Robustness

### Top-5 Screening Shortlist (`gridiq_final_recommendations.csv`)

| Rank | Ward ID & Name | Score | Area ($\text{km}^2$) | 3 km Fast kW | MC Rank Range (1,000 runs) | MC Top-10 % | Top-10 Hex Hits | What to Verify on Site |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| **1** | `W16` Fergusson College - Erandwane | 89.9 | 5.81 | 0.0 | #1–#10 | 100.0% | 2 | Audit nearby OSM stations (`10.7 kW` all-car proxy), parking leases & MSEDCL transformer headroom |
| **2** | `W17` Shaniwar peth - Navi Peth | 84.4 | 2.28 | 0.0 | #2–#10 | 100.0% | 1 | Audit nearby station power ratings, parking leases & MSEDCL transformer headroom |
| **3** | `W20` Pune Station - Matoshri Ramabai Rd | 73.0 | 4.17 | 0.0 | #3–#14 | 86.4% | 1 | Confirm commercial parking leases, MSEDCL headroom & weight sensitivity |
| **4** | `W19` Rasta Peth - Stadium | 70.0 | 1.03 | 0.0 | #1–#11 | 99.8% | 1 | Confirm compact sub-ward parking leases & MSEDCL LT/HT headroom |
| **5** | `W10` Shivajinagar Gaothan - Sangamwadi | 67.5 | 7.40 | 0.0 | #4–#14 | 94.6% | 2 | Audit nearby OSM stations, commercial bay leases & MSEDCL headroom |

### Why Ranks Shifted (`gridiq_phase_comparison.csv`)

- **Size bias eliminated:** Score vs. ward area correlation is $r = -0.51$ on electoral wards and $r = 0.02$ on 423 equal-area hexagons (~1.20 $\text{km}^2$ each). Large outer `W14 Pashan - Bawdhan` (`19.15 km²`) drops from **#6 → #36** once raw counts are divided by area.
- **Border spillover & OSM cross-check matter:** `W12 Aundh - Balewadi` drops from **#1 → #18** (and **#26** when including unverified-kW OSM car stations) because 3 km catchment captures `Crystal Kia (75 kW)` in Baner and PCMC border station `Garve Hyundai (60 kW)`, plus 5 unverified-kW OSM car stations inside Aundh. `W02 Tingrenagar` drops **#32 → #57** after OSM revealed a `60 kW` charger missed by OCM.
- **Cross-method agreement:** Under **1,000 Dirichlet Monte Carlo draws**, **36 wide weight scenarios (10%–80%)**, **percentile-rank scaling**, and **OLS-decorrelated road scores**, at least **4 of 5** Top-5 wards persist; the 5 shortlisted wards contain **7 of the top 10 equal-area hexagon hotspots**.

---

## Honest Limits

- **No ward-level EV demand telemetry:** Vahan MH12 registrations (`4,512` pure EVs) exist only at the city/RTO level and are excluded from scoring; OSM commercial density serves strictly as a demand proxy.
- **Unverified OSM charger power ratings:** Only 4 of 40 pooled OCM+OSM car stations have verified `>=50 kW` ratings. Treating all non-scooter OSM stations with a `22 kW` proxy leaves the Top 5 unchanged (`enriched_supply_rank`), but real power output and charger uptime must be verified in the field.
- **Euclidean catchment & static snapshots:** The 3 km decay uses straight-line centroid distance in `EPSG:32643`, not routed driving time. Compact wards (`~1 km²`, e.g. `W27 Kasewadi`, MC range `#1–#25`) are sensitive to arterial road-density weighting.
- **Parking data omitted:** `parking_raw.json` covers only 61 points across 17/58 Pune wards and is excluded as too sparse to score fairly.

---

## Data Sources & Attribution

| Dataset | Source | Coverage | License |
|---|---|---|---|
| Pune Electoral Wards (2022) | DataMeet / PMC Gazette | 58 wards (`506.91 sq km`) | CC BY-SA 2.5 India |
| PCMC Wards (Border Context Only) | PCMC GeoJSON | Border distance check only (unscored) | Open civic boundary data |
| Commercial POIs & Major Roads | OpenStreetMap (Overpass API) | 2,741 unique POIs (`1,790` inside Pune); `1,041.95 km` clipped roads | © OpenStreetMap contributors ([ODbL](https://opendatacommons.org/licenses/odbl/)) |
| Charging Stations | Open Charge Map + OSM `amenity=charging_station` | 18 OCM DC + 22 deduplicated OSM car points (`4` verified `>=50 kW`) | CC BY-SA 4.0 (OCM) / ODbL (OSM) |

---

## Quickstart (One Command to Reproduce Everything)

Requires **Python 3.13** (pinned in `.python-version` and `pyproject.toml`):

```bash
pip install -r requirements-dev.txt

# 1. Regenerate all 10 CSV outputs deterministically from 02_Data/Raw/
python3 run_pipeline.py

# 2. Run linter and full test suite (12 automated checks incl. exact CSV reproducibility & AppTest)
ruff check gridiq tests run_pipeline.py 05_Dashboard/app.py
pytest -v

# 3. Launch the 3-view client dashboard
streamlit run 05_Dashboard/app.py
```

### Repository Structure

```text
├── gridiq/                # Config, data loading, spatial units (wards + hex grid), scoring, robustness, report cards
├── tests/                 # Geometry, non-size-bias, catchment, Monte Carlo, reproducibility, and Streamlit AppTest checks
├── run_pipeline.py        # Single command to regenerate 02_Data/Processed/*.csv from 02_Data/Raw/
├── 05_Dashboard/app.py    # 3-view Streamlit dashboard (The Answer, The Evidence + Area Report Card, Method & Limits)
├── 02_Data/               # Raw OpenStreetMap/OCM/DataMeet snapshots and reproducible processed CSVs
├── portfolio/             # Separated personal portfolio website & Google certificate
└── .github/workflows/     # CI workflow running ruff lint + pytest on Python 3.13
```