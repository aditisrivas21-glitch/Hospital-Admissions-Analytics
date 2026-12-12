# Power BI Data Model

Import the five CSVs in `data/processed` using `power_query/load_tables.pq` (set the `DataFolder` parameter first).

| From (many) | To (one) | Active | Notes |
|---|---|---|---|
| `fact_admissions[admission_date]` | `dim_date[calendar_date]` | Yes | admission-based measures |
| `fact_admissions[discharge_date]` | `dim_date[calendar_date]` | **No** | activated by `USERELATIONSHIP` in discharge-based measures |
| `fact_daily_ward_census[census_date]` | `dim_date[calendar_date]` | Yes | capacity measures |
| `fact_admissions[ward_id]` | `dim_wards[ward_id]` | Yes | |
| `fact_daily_ward_census[ward_id]` | `dim_wards[ward_id]` | Yes | |
| `fact_admissions[patient_id]` | `dim_patients[patient_id]` | Yes | |

Mark `dim_date` as the date table (`calendar_date`). Hide key/flag columns from report view. Sort `month_name` by `month_num`. Import `theme.json` via View > Themes > Browse for themes. Put measures from `DAX_measures.dax` in a `_Measures` table, one display folder per section header.
