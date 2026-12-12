-- =====================================================================
-- KPI views (Oracle 19c+). Definitions identical to src/hospital_analytics/kpis.py and powerbi/DAX_measures.dax
-- Business rules: occupied if admission_date <= day < discharge_date (open stays run to 2026-01-01 exclusive);
-- overcapacity day = hospital occupancy > 95%; readmission = emergency return <=30d, eligible index stays only.
-- =====================================================================

-- Midnight census per ward per day (BR-13)
CREATE OR REPLACE VIEW v_daily_ward_census AS
SELECT d.calendar_date AS census_date, w.ward_id, w.bed_count,
       COUNT(a.admission_id) AS occupied_beds,
       ROUND(COUNT(a.admission_id) / w.bed_count * 100, 2) AS occupancy_rate
FROM dim_date d
CROSS JOIN dim_wards w
LEFT JOIN fact_admissions a
       ON a.ward_id = w.ward_id
      AND a.admission_date <= d.calendar_date
      AND d.calendar_date < NVL(a.discharge_date, DATE '2026-01-01')
GROUP BY d.calendar_date, w.ward_id, w.bed_count;

-- Hospital-level daily occupancy
CREATE OR REPLACE VIEW v_daily_hospital_occupancy AS
SELECT census_date, SUM(occupied_beds) AS occupied_beds, SUM(bed_count) AS bed_count,
       SUM(occupied_beds) / SUM(bed_count) AS occupancy_ratio,
       CASE WHEN SUM(occupied_beds) / SUM(bed_count) > 0.95 THEN 1 ELSE 0 END AS is_overcapacity_day
FROM v_daily_ward_census
GROUP BY census_date;

-- Overall KPIs (one row)
CREATE OR REPLACE VIEW v_kpi_summary AS
SELECT f.total_admissions, f.total_discharges, f.emergency_admission_pct, f.alos_days,
       ROUND(c.occ / c.avail * 100, 2)            AS bed_occupancy_pct,
       c.occ                                      AS occupied_bed_days,
       c.avail                                    AS available_bed_days,
       ROUND(c.occ / c.ndays, 2)                  AS avg_daily_census,
       ROUND(f.total_discharges / b.beds, 2)      AS bed_turnover_rate,
       f.readmission_30d_pct, f.mortality_pct, f.long_stay_pct, f.day_case_pct, f.weekend_discharge_pct,
       f.avg_er_wait_hours,
       ROUND(h.peak * 100, 2)                     AS peak_occupancy_pct,
       h.overcap_days                             AS overcapacity_days,
       f.total_charges, f.avg_charge_per_admission
FROM (SELECT COUNT(*) AS total_admissions,
             SUM(is_discharged) AS total_discharges,
             ROUND(SUM(is_emergency) / COUNT(*) * 100, 2) AS emergency_admission_pct,
             ROUND(AVG(CASE WHEN is_discharged = 1 THEN los_days END), 2) AS alos_days,
             ROUND(SUM(is_readmitted_30d) / NULLIF(SUM(is_readmit_eligible_index), 0) * 100, 2) AS readmission_30d_pct,
             ROUND(SUM(CASE WHEN is_discharged = 1 THEN is_deceased END) / SUM(is_discharged) * 100, 2) AS mortality_pct,
             ROUND(SUM(CASE WHEN is_discharged = 1 THEN is_long_stay END) / SUM(is_discharged) * 100, 2) AS long_stay_pct,
             ROUND(SUM(CASE WHEN is_discharged = 1 THEN is_day_case END) / SUM(is_discharged) * 100, 2) AS day_case_pct,
             ROUND(SUM(is_weekend_discharge) / SUM(is_discharged) * 100, 2) AS weekend_discharge_pct,
             ROUND(AVG(er_wait_hours), 2) AS avg_er_wait_hours,
             ROUND(SUM(total_charges), 2) AS total_charges,
             ROUND(AVG(total_charges), 2) AS avg_charge_per_admission
      FROM fact_admissions) f,
     (SELECT SUM(occupied_beds) AS occ, SUM(bed_count) AS avail, COUNT(DISTINCT census_date) AS ndays
      FROM v_daily_ward_census) c,
     (SELECT SUM(bed_count) AS beds FROM dim_wards) b,
     (SELECT MAX(occupancy_ratio) AS peak, SUM(is_overcapacity_day) AS overcap_days
      FROM v_daily_hospital_occupancy) h;

-- KPIs by ward
CREATE OR REPLACE VIEW v_kpi_by_ward AS
SELECT w.ward_id, w.ward_name, w.department, w.bed_count,
       f.total_admissions, f.total_discharges, f.alos_days, f.emergency_admission_pct,
       ROUND(c.occ / c.avail * 100, 2) AS bed_occupancy_pct,
       c.occ AS occupied_bed_days,
       ROUND(f.total_discharges / w.bed_count, 2) AS bed_turnover_rate,
       f.readmission_30d_pct, f.mortality_pct
FROM dim_wards w
JOIN (SELECT ward_id, COUNT(*) AS total_admissions, SUM(is_discharged) AS total_discharges,
             ROUND(AVG(CASE WHEN is_discharged = 1 THEN los_days END), 2) AS alos_days,
             ROUND(SUM(is_emergency) / COUNT(*) * 100, 2) AS emergency_admission_pct,
             ROUND(SUM(is_readmitted_30d) / NULLIF(SUM(is_readmit_eligible_index), 0) * 100, 2) AS readmission_30d_pct,
             ROUND(SUM(CASE WHEN is_discharged = 1 THEN is_deceased END) / SUM(is_discharged) * 100, 2) AS mortality_pct
      FROM fact_admissions GROUP BY ward_id) f ON f.ward_id = w.ward_id
JOIN (SELECT ward_id, SUM(occupied_beds) AS occ, SUM(bed_count) AS avail
      FROM v_daily_ward_census GROUP BY ward_id) c ON c.ward_id = w.ward_id;

-- Monthly KPIs: admissions by admission month; discharge KPIs by discharge month; occupancy by census month
CREATE OR REPLACE VIEW v_kpi_monthly AS
SELECT m.year_month,
       NVL(a.admissions, 0) AS admissions,
       ROUND(a.emergency / a.admissions * 100, 2) AS emergency_admission_pct,
       NVL(d.discharges, 0) AS discharges,
       ROUND(d.alos, 2) AS alos_days,
       ROUND(d.deaths / d.discharges * 100, 2) AS mortality_pct,
       ROUND(d.readmitted / NULLIF(d.eligible, 0) * 100, 2) AS readmission_30d_pct,
       ROUND(c.occ / c.avail * 100, 2) AS bed_occupancy_pct
FROM (SELECT DISTINCT year_month FROM dim_date) m
LEFT JOIN (SELECT TO_CHAR(admission_date, 'YYYY-MM') AS ym, COUNT(*) AS admissions, SUM(is_emergency) AS emergency
           FROM fact_admissions GROUP BY TO_CHAR(admission_date, 'YYYY-MM')) a ON a.ym = m.year_month
LEFT JOIN (SELECT TO_CHAR(discharge_date, 'YYYY-MM') AS ym, COUNT(*) AS discharges, AVG(los_days) AS alos,
                  SUM(is_deceased) AS deaths, SUM(is_readmit_eligible_index) AS eligible, SUM(is_readmitted_30d) AS readmitted
           FROM fact_admissions WHERE is_discharged = 1 GROUP BY TO_CHAR(discharge_date, 'YYYY-MM')) d ON d.ym = m.year_month
LEFT JOIN (SELECT TO_CHAR(census_date, 'YYYY-MM') AS ym, SUM(occupied_beds) AS occ, SUM(bed_count) AS avail
           FROM v_daily_ward_census GROUP BY TO_CHAR(census_date, 'YYYY-MM')) c ON c.ym = m.year_month;
