-- Ad-hoc analytical queries (Oracle 19c+). Run after 03_kpi_views.sql.

-- Q1: Top 10 over-capacity days (hospital level)
SELECT census_date, occupied_beds, bed_count, ROUND(occupancy_ratio * 100, 2) AS occupancy_pct
FROM v_daily_hospital_occupancy
ORDER BY occupancy_ratio DESC FETCH FIRST 10 ROWS ONLY;

-- Q2: Wards ranked by average occupancy, with rank and gap to 85% target
SELECT ward_name, bed_occupancy_pct, bed_occupancy_pct - 85 AS gap_to_target,
       RANK() OVER (ORDER BY bed_occupancy_pct DESC) AS occupancy_rank
FROM v_kpi_by_ward ORDER BY occupancy_rank;

-- Q3: Month-over-month admissions change
SELECT year_month, admissions,
       admissions - LAG(admissions) OVER (ORDER BY year_month) AS mom_change,
       ROUND((admissions / NULLIF(LAG(admissions) OVER (ORDER BY year_month), 0) - 1) * 100, 2) AS mom_pct
FROM v_kpi_monthly ORDER BY year_month;

-- Q4: 7-day rolling average hospital occupancy
SELECT census_date, ROUND(AVG(occupancy_ratio) OVER (ORDER BY census_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) * 100, 2) AS occ_7d_avg_pct
FROM v_daily_hospital_occupancy ORDER BY census_date;

-- Q5: ALOS and long-stay share by department
SELECT department, COUNT(*) AS discharges, ROUND(AVG(los_days), 2) AS alos,
       ROUND(SUM(is_long_stay) / COUNT(*) * 100, 2) AS long_stay_pct
FROM fact_admissions WHERE is_discharged = 1 GROUP BY department ORDER BY alos DESC;

-- Q6: 30-day readmission rate by age band
SELECT age_band, SUM(is_readmit_eligible_index) AS eligible, SUM(is_readmitted_30d) AS readmitted,
       ROUND(SUM(is_readmitted_30d) / NULLIF(SUM(is_readmit_eligible_index), 0) * 100, 2) AS readmission_pct
FROM fact_admissions GROUP BY age_band ORDER BY age_band;

-- Q7: Admissions vs discharges by weekday
SELECT TO_CHAR(admission_date, 'DY') AS weekday, COUNT(*) AS admissions
FROM fact_admissions GROUP BY TO_CHAR(admission_date, 'DY'), TO_CHAR(admission_date, 'D') ORDER BY TO_CHAR(admission_date, 'D');

-- Q8: Frequent attenders (3+ emergency admissions)
SELECT patient_id, COUNT(*) AS emergency_admissions, ROUND(SUM(total_charges), 2) AS total_charges
FROM fact_admissions WHERE is_emergency = 1 GROUP BY patient_id HAVING COUNT(*) >= 3
ORDER BY emergency_admissions DESC FETCH FIRST 20 ROWS ONLY;

-- Q9: Reconciliation - SQL census view vs Python-built census table (expect zero rows)
SELECT v.census_date, v.ward_id, v.occupied_beds AS sql_occ, t.occupied_beds AS py_occ
FROM v_daily_ward_census v JOIN fact_daily_ward_census t ON t.census_date = v.census_date AND t.ward_id = v.ward_id
WHERE v.occupied_beds <> t.occupied_beds;
