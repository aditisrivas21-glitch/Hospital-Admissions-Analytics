# Dashboard Specification (4 pages)

> **Status: specification and building blocks only.** No `.pbix` is included - Power BI Desktop is not available in the build environment. Build it in ~30 minutes from `data_model.md`, `DAX_measures.dax`, `theme.json`. `reports/figures/00_dashboard_preview.png` is a **Python-rendered mock** of page 1, not a Power BI export.

Global: slicers (synced) - Year, Quarter/Month (`dim_date`), Department, Ward (`dim_wards`), Admission Type. Theme: `theme.json`. Tooltip pages optional.

## Page 1 - Executive Overview
- KPI cards (6): Total Admissions, Bed Occupancy %, ALOS Days, Readmission 30d %, Mortality %, Overcapacity Days (conditional colour via `Occupancy Status`).
- Line: `year_month` x Bed Occupancy %, with constant lines at `Target Occupancy %` (85) and `Overcapacity Threshold %` (95).
- Column: `year_month` x Total Admissions.
- Bar: Ward x Bed Occupancy % (sorted desc). Bar: Department x ALOS Days.
## Page 2 - Capacity & Bed Management
- Matrix: Ward x (Beds, Occupied Bed Days, Bed Occupancy %, Occupancy Gap to Target (pp), Peak Occupancy %).
- Line: `calendar_date` x Occupancy 7d Avg %. Heatmap matrix: `weekday_name` x `month_name` x Bed Occupancy %.
- Cards: Avg Daily Census, Bed Turnover Rate, Overcapacity Days.
## Page 3 - Patient Flow & Length of Stay
- Clustered column: weekday x Total Admissions vs Total Discharges. Card: Weekend Discharge %, Long Stay %, Day Case %.
- Histogram-style column: `los_days` bins. Bar: Admission Type x ALOS Days. Line: Avg ER Wait Hours by month.
## Page 4 - Quality & Readmissions
- Column: Age band x Readmission 30d %. Bar: Ward x Readmission 30d %, Mortality %.
- Table: Diagnosis x Admissions, ALOS, Readmission 30d %. Decomposition tree: Readmission 30d % by Department > Ward > Age band.

## Expected values (no slicers) - verify after import
| Measure | Expected |
|---|---|
| Total Admissions | 38,971 |
| Total Discharges | 38,699 |
| Emergency Admission % | 73.09 |
| ALOS Days | 4.75 |
| Bed Occupancy % | 84.93 |
| Occupied Bed Days | 185,008 |
| Available Bed Days | 217,838 |
| Avg Daily Census | 253.09 |
| Bed Turnover Rate | 129.86 |
| Readmission 30d % | 8.92 |
| Mortality % | 1.86 |
| Long Stay % | 1.41 |
| Day Case % | 2.75 |
| Weekend Discharge % | 16.38 |
| Avg ER Wait Hours | 3.47 |
| Peak Occupancy % | 97.65 |
| Overcapacity Days | 22 |
| Total Charges | 2,636,176,615.03 |
| Avg Charge per Admission | 68,192.27 |
