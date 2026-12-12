# KPI Definitions & Cross-Tool Parity

Values below are from the seeded run (`reports/kpi_summary.json`). Python, SQL (`v_kpi_summary`) and DAX use the same formulas.

| KPI | Formula | Value |
|---|---|---|
| Total admissions | count of admissions | 38,971 |
| Total discharges | admissions with a discharge date | 38,699 |
| Emergency admission % | emergency / admissions | 73.09 |
| ALOS (days) | mean `los_days` of discharged stays | 4.75 |
| Bed occupancy % | occupied bed-days / available bed-days | 84.93 |
| Occupied / available bed-days | sum of census occupied / sum of bed_count | 185,008 / 217,838 |
| Avg daily census | occupied bed-days / days | 253.09 |
| Bed turnover rate | discharges / total beds | 129.86 |
| 30-day readmission % | readmitted / eligible index stays (BR-07) | 8.92 |
| Mortality % | deceased / discharged | 1.86 |
| Long stay % | LOS >= 21 / discharged | 1.41 |
| Day case % | LOS = 0 / discharged | 2.75 |
| Weekend discharge % | Sat/Sun discharges / discharged | 16.38 |
| Avg ER wait (h) | mean over emergency admissions | 3.47 |
| Peak occupancy % | max daily hospital occupancy | 97.65 |
| Over-capacity days | days with occupancy > 95% | 22 |
| Total charges / avg per admission | sum / mean (nulls ignored) | 2,636,176,615.03 / 68,192.27 |

Time grain: admissions & emergency % by admission month; discharge-based KPIs by **discharge** month (DAX uses `USERELATIONSHIP` on `discharge_date`); occupancy by census month.
Parity status: Python = SQL is **tested** (DuckDB, `tests/test_sql_parity.py`). DAX parity is **designed but not executed** (no Power BI Desktop here) - verify with the Expected-values table in `powerbi/dashboard_spec.md`.
