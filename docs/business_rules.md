# Business Rules

Single source of truth: `src/hospital_analytics/config.py` (Python), mirrored in `sql/oracle/03_kpi_views.sql` and `powerbi/DAX_measures.dax`.

| ID | Rule | Implementation |
|---|---|---|
| BR-01 | `admission_id` is unique; exact duplicate IDs keep the first row | `drop_duplicates` |
| BR-02 | Timestamps accepted as ISO `YYYY-MM-DD HH:MM[:SS]` or `DD/MM/YYYY HH:MM`; unparseable admission time is dropped | `_parse_dt` |
| BR-03 | Admission type normalised to Emergency / Elective / Transfer (case, spacing, aliases like ER, EMER, Planned, XFER) | `ADMISSION_TYPE_MAP` |
| BR-04 | Valid age 0-110 at admission; otherwise age is unknown. Future dates of birth are nulled | `MIN_AGE/MAX_AGE` |
| BR-05 | Discharge before admission is invalid; the record is removed | `clean_admissions` |
| BR-06 | Admissions need a valid ward and a known patient (orphans removed) | referential checks |
| BR-07 | **30-day readmission**: an index stay is *eligible* if discharged, not deceased, and discharged on/before 2025-12-01 (30 days before period end). It counts as readmitted if the same patient's next admission is an **Emergency** admission 0-30 days after discharge | `is_readmit_eligible_index`, `is_readmitted_30d` |
| BR-08 | Negative charges are invalid (set to null); missing charges stay null and are ignored by sums/averages | |
| BR-09 | Long stay: LOS >= 21 days | `LONG_STAY_DAYS` |
| BR-10 | Over-capacity day: hospital-level midnight occupancy > 95% | `OVERCAPACITY_THRESHOLD` |
| BR-11 | Planning target occupancy: 85% | `TARGET_OCCUPANCY` |
| BR-12 | LOS = calendar-day difference `discharge_date - admission_date` (same-day = 0 = day case). Undischarged stays have no LOS | `los_days` |
| BR-13 | **Midnight census**: a bed is occupied on day D if `admission_date <= D < discharge_date` (discharge day not counted). Open stays run to period end | `build_daily_census` |
| BR-14 | ER wait = admission time - ER arrival, kept only for Emergency admissions and values 0-72 h | `er_wait_hours` |
| BR-15 | Rate KPIs: % values are 0-100, rounded to 2 dp | `kpis._pct` |

Denominators: mortality, long-stay, day-case, weekend-discharge and bed turnover use **discharged** stays; emergency % and ER wait use **all admissions**; occupancy uses **bed-days**.
Period: 2024-01-01 to 2025-12-31 (731 days, 298 beds across 12 wards).
