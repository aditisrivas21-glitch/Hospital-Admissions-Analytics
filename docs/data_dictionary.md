# Data Dictionary

**Raw (`data/raw`, synthetic, includes seeded defects):** `wards.csv`, `patients_raw.csv`, `admissions_raw.csv`.
**Processed (`data/processed`, star schema used by SQL and Power BI):**

| Table | Grain | Key columns |
|---|---|---|
| `dim_date` | 1 row/day | `calendar_date` (PK), `date_key`, `year`, `quarter`, `month_num`, `month_name`, `year_month`, `weekday_name`, `is_weekend` |
| `dim_wards` | 1 row/ward | `ward_id` (PK), `ward_name`, `department`, `ward_type`, `bed_count` |
| `dim_patients` | 1 row/patient | `patient_id` (PK), `gender`, `city`, `insurance_type`, `date_of_birth` |
| `fact_admissions` | 1 row/admission | `admission_id` (PK), `patient_id`, `ward_id`, dates/times, `admission_type`, `diagnosis_*`, `discharge_disposition`, `total_charges` + derived fields below |
| `fact_daily_ward_census` | ward x day | `census_date`, `ward_id`, `bed_count`, `occupied_beds`, `admissions`, `discharges`, `occupancy_rate` |

**Derived columns in `fact_admissions`:** `admission_date`, `discharge_date`, `los_days`, `is_discharged`, `is_day_case`, `is_emergency`, `is_deceased`, `is_long_stay`, `is_weekend_discharge`, `er_wait_hours`, `age_at_admission`, `age_band` (0-17, 18-39, 40-64, 65-79, 80+, Unknown), `is_readmit_eligible_index`, `is_readmitted_30d` (index-stay flag), `is_readmission` (return-stay flag), `department`.

**Reports (`reports/`):** `kpi_summary.csv/json`, `kpi_by_ward.csv`, `kpi_monthly.csv`, `data_quality_report.csv`, `figures/*.png`.
