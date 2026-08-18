# GridIQ — EV Charging Network Optimization

> A geospatial data analytics and decision-support system for identifying priority areas for EV DC fast-charging expansion across Pune and PCMC.

## Overview

GridIQ addresses a practical infrastructure planning question:

**Where should an EV charging network investigate its next expansion opportunities?**

The project combines:

- Commercial activity
- Major-road accessibility
- Existing DC charging infrastructure
- Broader EV registration context

to create a transparent opportunity score for **81 spatial units across Pune and PCMC**.

GridIQ is designed as a **decision-support system**, not a direct prediction or automatic site-selection model.

The output identifies areas where detailed site investigation should begin.

---

## Business Problem

EV adoption creates a growing need for accessible and strategically located charging infrastructure.

However, deciding where to expand a charging network requires multiple signals:

- Where is commercial activity concentrated?
- Which areas have strong road accessibility?
- Where is existing DC charging supply limited?
- Which candidate areas remain strong when model assumptions change?

GridIQ brings these signals together into a structured analytical framework.

---

## Objective

The primary objective is:

> **Identify and rank spatial areas where additional EV DC charging infrastructure should be investigated first.**

The project also aims to:

1. Build a reproducible spatial-analysis pipeline.
2. Combine multiple public datasets into a common spatial framework.
3. Create a transparent opportunity-scoring model.
4. Test ranking stability under alternative model assumptions.
5. Translate analytical results into business recommendations.
6. Present the results through an interactive dashboard.

---

# Study Area

The analysis covers Pune and PCMC.

| Area | Spatial Units |
|---|---:|
| Pune | 15 |
| PCMC | 66 |
| **Total** | **81** |

Spatial data was standardized using:

**EPSG:4326**

---

# Data

## Commercial POIs

Commercial activity was represented using OpenStreetMap points of interest.

| Category | Records |
|---|---:|
| Restaurants | 1,015 |
| Offices | 590 |
| Hotels | 172 |
| Malls | 69 |
| **Total** | **1,846** |

These categories were used as proxies for areas that can generate trip activity and potential charging demand.

---

## Major Roads

A total of:

**6,531 major road records**

were processed.

Road classes included:

- Motorway
- Trunk
- Primary
- Secondary
- Tertiary

Road accessibility was used as a proxy for how easily a charging location could serve surrounding movement.

---

## Existing DC Charging Infrastructure

The final model contains:

**14 spatially assigned DC charging stations.**

Existing supply is incorporated into the opportunity model so that highly active areas with existing charging infrastructure are not automatically treated as expansion priorities.

---

## EV Registration Context

The project uses:

**6,829 EV registrations**

as broader demand context.

### Important limitation

The available registration data is not available at individual ward level.

Therefore, GridIQ **does not claim to estimate ward-level EV demand**.

EV registrations are used as contextual evidence rather than a direct spatial demand variable.

---

# Analytical Methodology

The project follows this pipeline:

```text
Business Problem
       ↓
Data Collection
       ↓
Data Cleaning
       ↓
Spatial Validation
       ↓
Spatial Join
       ↓
Commercial Activity
       ↓
Road Accessibility
       ↓
Existing DC Supply
       ↓
Opportunity Score
       ↓
Sensitivity Analysis
       ↓
Priority Zones
       ↓
Business Recommendations
       ↓
Interactive Dashboard

Opportunity Scoring Model
GridIQ uses a transparent weighted screening model.
Component	Weight
Commercial Activity	40%
Road Accessibility	35%
Existing Supply / Supply Gap	25%
Conceptually:
Opportunity Score
=
Commercial Activity × 40%
+
Accessibility × 35%
+
Supply Gap × 25%
The components are normalized before combining them.
Interpretation
A higher score indicates:
Higher relative priority for further investigation.
It does not mean:
"A charging station should definitely be built here."
Spatial Validation
Spatial data was validated before scoring.
Checks included:
Coordinate reference system consistency
Polygon geometry validity
POI boundary assignment
Spatial-unit coverage
Duplicate/multiple spatial assignments
Boundary overlap diagnostics
The final study framework contains:
81 spatial units
with the POI and road datasets integrated into the analytical workflow.
Sensitivity Analysis
A recommendation should not depend entirely on one arbitrary set of model weights.
GridIQ tested:
7 alternative weighting scenarios.
The purpose was to determine whether important zones remained strong when the relative importance of model components changed.
Result
Several leading Pune candidates remained in the top 10 across all tested scenarios.
Examples:
PUNE_02 — 7/7 top-10
PUNE_05 — 7/7 top-10
PUNE_07 — 7/7 top-10
PUNE_03 — 7/7 top-10
This provides evidence that the strongest recommendations are stable under the tested weighting assumptions.
Key Findings
1. Ghole Road — PUNE_02
Opportunity Score: 80.52
Rank: #1
Existing DC stations: 0
Commercial activity: 37.4
Accessibility: 333.90
Top-10 stability: 7/7
Recommendation
Primary site investigation
Ghole Road is the strongest current opportunity because it combines meaningful commercial activity and strong accessibility with no spatially assigned DC station.
2. Dhole Patil Road — PUNE_05
Opportunity Score: 76.39
Rank: #2
Existing DC stations: 0
Commercial activity: 38.7
Accessibility: 287.65
Top-10 stability: 7/7
Recommendation
Primary site investigation
Dhole Patil Road provides another strong combination of commercial activity, accessibility and limited existing spatially assigned DC supply.
3. Aundh — PUNE_01
Opportunity Score: 68.72
Rank: #3
Existing DC stations: 4
Commercial activity: 72.9
Accessibility: 273.95
Top-10 stability: 7/7
Recommendation
Assess existing utilization before additional capacity.
Aundh has very strong commercial activity and accessibility, but four spatially assigned DC stations already exist.
This demonstrates an important principle:
High activity does not automatically mean new infrastructure is required.
Existing capacity and utilization must also be considered.
4. Nagar Road — PUNE_07
Opportunity Score: 58.71
Recommendation
Secondary expansion candidate
5. Kothrud–Karve Road — PUNE_03
Opportunity Score: 54.56
Recommendation
Secondary expansion candidate
6. PCMC Zone 54 — PCMC_54
Opportunity Score: 35.34
Identified as the highest-ranked PCMC candidate in the current model.
However, its overall ranking is not robust enough to classify it as a top-10 opportunity across the complete study area.
Recommendation
PCMC relative priority
Priority Summary
Priority	Zone	Score	Recommendation
1	Ghole Road	80.52	Primary investigation
2	Dhole Patil Road	76.39	Primary investigation
3	Aundh	68.72	Assess utilization
4	Nagar Road	58.71	Secondary candidate
5	Kothrud–Karve Road	54.56	Secondary candidate
PCMC	Zone 54	35.34	PCMC relative priority
Business Interpretation
The analysis suggests that the strongest expansion opportunities are not simply the locations with the highest number of businesses.
A stronger candidate combines:
Commercial activity
Road accessibility
Limited existing DC supply
Stability under reasonable changes to model assumptions
This changes the question from:
"Where are there many businesses?"
to:
"Where do multiple signals suggest that further charging-site investigation is justified?"
Dashboard
GridIQ includes an interactive Streamlit dashboard designed as a decision-support interface.
The dashboard allows users to:
Review the overall opportunity landscape
Explore priority zones
Compare opportunity scores
Inspect commercial activity
Inspect road accessibility
Review existing DC supply
Review business recommendations
Explore model robustness
Export analytical results
The dashboard represents the current analytical data snapshot rather than live charging-network telemetry.
Technology Stack
Programming
Python
Data Analysis
Pandas
NumPy
Geospatial Analysis
GeoPandas
Shapely
PyProj
Visualization
Plotly
Streamlit
Data Sources
OpenStreetMap
Overpass API
EV registration data
Project Structure
GridIQ/
│
├── README.md
├── requirements.txt
├── .gitignore
│
├── 02_Data/
│   ├── Raw/
│   └── Processed/
│
├── 04_Python/
│
├── 05_Dashboard/
│   ├── app.py
│   ├── assets/
│   ├── components/
│   └── data/
│
└── 06_Documentation/
How to Run
1. Clone the repository
git clone <repository-url>
cd GridIQ
2. Create a virtual environment
python3 -m venv .venv
Activate it:
source .venv/bin/activate
3. Install dependencies
pip install -r requirements.txt
4. Run the dashboard
python3 -m streamlit run 05_Dashboard/app.py
Limitations
GridIQ is a screening and decision-support model.
The current analysis does not directly model:
Exact charging demand
Charging utilization
Traffic volume
Land availability
Land or lease cost
Electricity connection capacity
Transformer constraints
CAPEX
OPEX
Revenue
ROI
Charger-level utilization
Competition between individual charging stations
These factors should be incorporated during detailed site-level feasibility analysis.
Future Improvements
Potential future extensions include:
Traffic-volume data
EV fleet or vehicle-density data
Charger utilization data
Electricity-grid capacity
Land and rental economics
Charging-station competition
Travel-time analysis
Network optimization
Demand forecasting
Station-level ROI modelling
These are intentionally outside the current scope to keep the first analytical model transparent and interpretable.
Final Business Recommendation
Ghole Road and Dhole Patil Road should be treated as the first areas for detailed site investigation, while Aundh should first be evaluated for utilization of its existing charging capacity.
GridIQ demonstrates how publicly available geospatial data can be transformed into a structured business decision framework.
Author
Ujwal Hake
Computer Science Student
Data Analytics · Geospatial Analytics · Business Intelligence
Disclaimer
GridIQ is an academic/portfolio data analytics project.
The opportunity scores represent relative analytical priorities and should not be interpreted as investment, engineering, regulatory, or infrastructure-development recommendations without further site-level validation.