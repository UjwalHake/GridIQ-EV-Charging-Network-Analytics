# GridIQ — EV Charging Network Optimization

> A geospatial data analytics and decision-support system for identifying priority areas for EV DC fast-charging expansion across Pune and PCMC.

## 🚀 Live Dashboard

**[Open the Interactive GridIQ Dashboard](https://gridiq-ev-charging.streamlit.app/)**

GridIQ is a geospatial decision-support system for identifying and prioritizing areas for EV DC fast-charging expansion across Pune and PCMC.

### Key Result

**81 spatial units analyzed → 1,846 commercial POIs → 6,531 major-road records → 18 unique operational DC stations → 7 sensitivity scenarios**

The model combines:

- Commercial Activity — 40%
- Road Accessibility — 35%
- Existing Supply Gap — 25%

The resulting opportunity score identifies **where detailed site investigation should begin**, rather than automatically determining where a charger should be built.

---

## Overview

GridIQ addresses a practical infrastructure planning question:

**Where should an EV charging network investigate its next expansion opportunities?**

The project combines:

- Commercial activity
- Major-road accessibility
- Existing DC charging infrastructure
- Broader EV registration context

to create a transparent opportunity score for **81 spatial units across Pune and PCMC**.

The output is not intended to predict exact charging demand or automatically approve a charging station. Instead, GridIQ produces a **prioritized shortlist for detailed site investigation**.

---

## Business Problem

EV adoption creates a growing need for accessible and strategically located charging infrastructure.

However, deciding where to expand a charging network involves multiple factors:

- Where is commercial activity concentrated?
- Which areas have strong road accessibility?
- Where is existing DC charging supply limited?
- Which candidate areas remain strong when model assumptions change?

GridIQ brings these signals together into a structured analytical framework.

---

## Objective

The primary objective was to:

> **Identify and rank spatial areas where additional EV DC charging infrastructure should be investigated first.**

Secondary objectives:

1. Build a reproducible spatial-analysis pipeline.
2. Combine multiple public datasets into a common spatial framework.
3. Create a transparent opportunity-scoring model.
4. Test whether priority rankings are robust to changes in model weights.
5. Translate analytical results into business recommendations.
6. Present the results through an interactive decision-support dashboard.

---

# Study Area

The analysis covers the Pune metropolitan region represented through:

| Area      | Spatial Units |
| --------- | ------------: |
| Pune      |            15 |
| PCMC      |            66 |
| **Total** |        **81** |

All spatial data was standardized to:

**EPSG:4326**

---

# Data

## 1. Commercial POIs

Commercial activity was represented using OpenStreetMap points of interest.

| Category    |   Records |
| ----------- | --------: |
| Restaurants |     1,015 |
| Offices     |       590 |
| Hotels      |       172 |
| Malls       |        69 |
| **Total**   | **1,846** |

These categories were used as proxies for areas that can generate trip activity and potential charging demand.

---

## 2. Major Roads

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

## 3. Existing DC Charging Infrastructure

The final model contains:

The cleaned charging dataset contains 18 unique operational DC charging stations. Of these, 14 were spatially assigned to the 81 study units and incorporated into the opportunity scoring model.

Existing supply is incorporated into the opportunity model so that highly active areas with existing charging infrastructure are not automatically treated as expansion priorities.

---

## 4. EV Registration Context

### EV Registration Context

EV registration data is retained as broader demand context.

The available values are aggregated at the RTO level:

- MH12 — Pune: 4,512
- MH14 — PCMC: 2,317

Because these values are not available at the individual spatial-unit level, they are **not included as a weighted component of the final opportunity score**.

This prevents the same Pune/PCMC-level demand value from being incorrectly treated as differentiated ward-level demand.

### Important limitation

The available registration data is not available at individual ward level.

Therefore, GridIQ **does not claim to estimate ward-level EV demand**.

EV registrations are used as contextual evidence rather than a direct spatial demand variable.

---

# Analytical Methodology

GridIQ follows a reproducible geospatial analytics workflow that converts multiple datasets into a transparent spatial opportunity score and business-priority recommendations.

## 1. Define the Business Decision

The analysis begins with the decision question:

> **Where should an EV charging network investigate its next DC fast-charging expansion opportunities across Pune and PCMC?**

The objective is not to predict exact charging demand or automatically select construction sites.

Instead, GridIQ identifies **priority areas for further site-level investigation**.

---

## 2. Establish the Spatial Framework

The study area is divided into **81 administrative spatial units**:

| Area      | Spatial Units |
| --------- | ------------: |
| Pune      |            15 |
| PCMC      |            66 |
| **Total** |        **81** |

All datasets are standardized to a common spatial reference system before analysis.

This allows commercial activity, road accessibility and existing charging infrastructure to be compared at the same geographic level.

---

## 3. Prepare the Data

GridIQ integrates multiple datasets representing different aspects of charging-site opportunity.

### Commercial Activity

**1,846 commercial POIs** were processed across:

- Restaurants
- Offices
- Hotels
- Malls

These categories are used as a proxy for commercial activity and potential trip-generating locations.

### Road Accessibility

**6,531 major-road records** were processed across:

- Motorway
- Trunk
- Primary
- Secondary
- Tertiary

These are used as a proxy for relative road accessibility.

### Existing Charging Infrastructure

The cleaned charging dataset contains:

- **19 charging records**
- **18 unique operational DC stations**
- **14 stations spatially assigned to study units**

The opportunity model counts unique charging stations rather than individual connector records.

### EV Registration Context

EV registration data is retained as broader demand context.

The available values are aggregated at the RTO level:

| RTO         | EV registrations |
| ----------- | ---------------: |
| MH12 — Pune |            4,512 |
| MH14 — PCMC |            2,317 |

Because these values are not available at the individual spatial-unit level, they are **not included as a weighted component of the final opportunity score**.

This prevents a Pune/PCMC-level demand value from being incorrectly treated as differentiated ward-level demand.

---

## 4. Data Quality & Spatial Validation

Before scoring, the datasets undergo validation to reduce spatial and data-quality errors.

Key checks include:

- Coordinate reference system consistency
- Geometry validity
- Duplicate records
- Spatial-unit coverage
- POI-to-ward assignment
- Charging-station spatial assignment
- Boundary and outside-area diagnostics

POIs are spatially joined to the study units and duplicate POIs are removed using their OpenStreetMap type and ID.

Charging infrastructure is assigned spatially and counted using unique `station_id` values.

---

## 5. Commercial Activity Score

Commercial activity is constructed from four POI categories.

| Category    | Internal Weight |
| ----------- | --------------: |
| Offices     |             30% |
| Malls       |             30% |
| Hotels      |             20% |
| Restaurants |             20% |

The weighted commercial activity value is calculated for each spatial unit:

```text
Commercial Raw
=
Office Count × 0.30
+
Mall Count × 0.30
+
Hotel Count × 0.20
+
Restaurant Count × 0.20
```

---

## 6. Road Accessibility Score

Major roads are assigned weights according to road hierarchy:

| Road Type | Weight |
| --- | ---: |
| Motorway | 1.00 |
| Trunk | 1.00 |
| Primary | 0.85 |
| Secondary | 0.70 |
| Tertiary | 0.50 |

For each road segment, its midpoint is used to assign the segment to a spatial unit.

The weighted road contributions are then summed within each spatial unit:

```text
Accessibility Raw
=
Sum of weighted road contributions
```

The resulting accessibility value is min-max normalized to a 0–100 scale.

This represents a road-accessibility proxy, not actual traffic volume, travel time or vehicle flow.

---

## 7. Existing Supply & Supply Gap

Existing DC charging stations are counted by spatial unit using unique `station_id` values.

The station count is min-max normalized:

```text
Normalized Supply Score
=
(Station Count − Minimum Station Count)
/
(Maximum Station Count − Minimum Station Count)
× 100
```

Because higher existing supply reduces the need for additional capacity, the score is inverted:

```text
Supply Gap Score
=
100 − Normalized Supply Score
```

Therefore:

- Fewer existing stations → higher supply-gap score
- More existing stations → lower supply-gap score

---

## 8. Normalize the Model Components

Commercial activity, accessibility and supply gap are placed on the same 0–100 scale using min-max normalization.

The general normalization method is:

```text
Normalized Score
=
(Value − Minimum)
/
(Maximum − Minimum)
× 100
```

This allows the three components to be combined without one variable dominating solely because of its original numerical scale.

---

## 9. Calculate the Opportunity Score

The final GridIQ opportunity score combines three spatially differentiated components:

| Component | Final Weight |
| --- | ---: |
| Commercial Activity | 40% |
| Road Accessibility | 35% |
| Supply Gap | 25% |

The final formula is:

```text
Opportunity Score
=
Commercial Score × 0.40
+
Accessibility Score × 0.35
+
Supply Gap Score × 0.25
```

The resulting score represents relative opportunity across the study units.

A higher score means an area deserves greater consideration for further investigation.

It does not represent predicted charging demand, revenue, ROI or guaranteed site feasibility.

---

## 10. Rank the Spatial Units

The 81 spatial units are ranked from highest to lowest according to their opportunity score.

This produces the complete analytical ranking used for subsequent sensitivity analysis and business prioritization.

---

## 11. Sensitivity Analysis

A weighted scoring model can be sensitive to assumptions about the relative importance of its components.

GridIQ therefore tests 7 alternative weighting scenarios.

The purpose is to answer:

> Do the leading opportunities remain strong when the relative importance of the model components changes?

For each scenario, GridIQ evaluates:

- Scenario rank
- Average rank
- Best rank
- Worst rank
- Top-10 appearances
- Top-10 stability percentage

---

## 12. Identify Robust Opportunities

Sensitivity results are used to distinguish between:

- **Robust opportunities**: Areas that remain highly ranked across the tested scenarios.
- **Sensitive opportunities**: Areas whose rankings change substantially when model assumptions change.

Examples of highly stable candidates include:

| Spatial Unit | Top-10 Stability |
| --- | ---: |
| PUNE_02 — Ghole Road | 7/7 |
| PUNE_05 — Dhole Patil Road | 7/7 |
| PUNE_07 — Nagar Road | 7/7 |
| PUNE_03 — Kothrud Karveroad | 7/7 |

This provides additional confidence that the leading recommendations are not dependent on a single weighting configuration.

---

## 13. Translate Analysis into Business Recommendations

The final analytical results are converted into business-priority categories.

- **Primary Site Investigation**: High opportunity score combined with strong supporting signals and robust ranking.
- **Secondary Expansion Candidate**: Promising opportunity that warrants further investigation.
- **Existing High-Activity Zone**: Strong underlying activity but meaningful existing charging supply requires utilization assessment before additional capacity is considered.
- **PCMC Relative Priority**: The highest-ranked PCMC candidate within the current model, even if it does not qualify as a robust overall top-10 opportunity.

---

## 14. Final Decision Framework

GridIQ represents the screening stage of a larger infrastructure-planning process.

```text
Opportunity Score
        ↓
Priority Area
        ↓
Detailed Site Investigation
        ↓
Traffic Analysis
        ↓
Land / Parking Availability
        ↓
Electrical Grid Feasibility
        ↓
Utilization & Competition Analysis
        ↓
Financial Feasibility
        ↓
Final Site Selection
```

---

Therefore:

GridIQ identifies where investigation should begin; it does not replace site-level engineering, operational or financial feasibility analysis.