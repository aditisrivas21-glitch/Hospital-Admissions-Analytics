# Interview Preparation - Hospital Admissions & Bed Occupancy Analytics

## 60-second pitch
I built an end-to-end analytics project on two years of hospital admissions (12 wards, 298 beds). Python cleans messy raw data under 14 documented business rules and builds a star schema plus a daily midnight bed census. KPIs - occupancy 84.9%, ALOS 4.75 days, 30-day readmission 8.9% - are defined once and implemented identically in Python, Oracle SQL views and Power BI DAX; an automated test proves Python and SQL agree. Findings: winter occupancy near 90% with 22 over-capacity days, a 3x-longer stay in geriatrics, discharges skewed away from weekends, and frequent attenders driving readmissions.

## Honest scope (say this proactively)
Data is synthetic. SQL parity is tested in DuckDB, not on a live Oracle instance. DAX/Power Query are written but not run in Power BI Desktop; no .pbix is shipped.

## Technical questions
| Question | Answer |
|---|---|
| How do you compute bed occupancy? | Midnight census: occupied on day D if admit_date <= D < discharge_date. Occupancy = occupied bed-days / available bed-days. Discharge day is not counted, so same-day cases use no bed-night. |
| Why average occupancy can mislead | 84.9% average hides 22 days >95% and a 97.7% peak; I also report peak, over-capacity days and a 7-day average. |
| Define 30-day readmission | Index stay discharged alive, with 30 days of follow-up inside the data window; numerator = same patient's next admission is Emergency within 0-30 days. Excluding censored index stays avoids understating the rate. |
| Why USERELATIONSHIP in DAX? | One date table, two roles (admission, discharge). Discharge-based KPIs must be sliced by discharge month, so the inactive relationship is activated per measure. |
| How did you keep KPIs consistent? | One rule set (config.py); SQL views and DAX mirror it; pytest runs the SQL views in DuckDB and asserts equality with Python for overall, ward and monthly KPIs. |
| How did you build the census in SQL vs pandas? | SQL: date x ward cross join with range join to admissions. pandas: +1/-1 delta per day with cumulative sum (much faster). Both reconciled to zero differences. |
| What data-quality problems did you handle? | Duplicate IDs, mixed date formats, 12 spellings of admission type, discharge before admission, missing ward, orphan patients, negative charges, future DOBs - each counted in data_quality_report.csv. |
| Why remove vs null a bad record? | Structural defects that break the grain (dup IDs, impossible timeline, no ward) are removed; attribute defects (charges, DOB) are nulled so the stay still counts for volume and occupancy. |
| Oracle-specific features used | External tables / SQL*Loader, window functions (LAG, RANK, rolling AVG), FETCH FIRST, NVL, TO_CHAR, CHECK/FK constraints, composite indexes. |
| Performance considerations | Indexes on (ward_id, admission_date, discharge_date) for the census range join; census also materialised as a table for Power BI Import mode. |
| Limitations | Synthetic data; midnight census ignores intra-day peaks; readmission ignores planned readmissions flagged clinically; no case-mix adjustment. |
| What next? | Forecast daily census (Prophet/ARIMA), real EHR feeds, scheduled refresh, alerting above 95%. |

## Business questions
1. *Do we need more beds?* Not on average (85% vs target), but winter and Medical Ward B are tight - first fix flow (weekend discharge, geriatric LOS) before capex.
2. *Biggest lever?* Elderly Care ALOS 13 days; a 1-day reduction frees roughly 1,400 bed-days over the two years (1,435 geriatric discharges x 1 day), about 0.65% of all available bed-days.
3. *Why is 85% the target?* Above ~85% queues and cancellations rise; I treat 95% as the hard over-capacity line.
4. *How would you present to executives?* Page 1 of the dashboard: six KPI cards, occupancy vs target trend, ward ranking.

## Numbers to remember
38,971 admissions - 38,699 discharges - 84.93% occupancy - ALOS 4.75 - readmission 8.92% - mortality 1.86% - 22 over-capacity days - peak 97.65% - weekend discharges 16.4% vs 28.6% of days.

## Resume bullets
- Built Python/Oracle SQL/Power BI analytics for 39k admissions across 12 wards; defined 19 KPIs once and verified Python-SQL parity with automated tests.
- Engineered a daily bed census and 30-day readmission logic, surfacing 22 over-capacity days and a 3x geriatric length-of-stay gap.
