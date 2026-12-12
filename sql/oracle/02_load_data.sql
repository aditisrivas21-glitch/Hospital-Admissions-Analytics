-- =====================================================================
-- Load processed CSVs with Oracle external tables (server-side), then INSERT into the star schema.
-- Prerequisite (run once as DBA, path = folder containing data/processed/*.csv):
--   CREATE OR REPLACE DIRECTORY hosp_data_dir AS '/path/to/Hospital_Admissions_Analytics/data/processed';
--   GRANT READ ON DIRECTORY hosp_data_dir TO <your_schema>;
-- Alternative client-side load: sqlldr control files in sql/oracle/sqlldr/.
-- =====================================================================

CREATE TABLE ext_dim_date (
  calendar_date VARCHAR2(10), date_key VARCHAR2(8), year VARCHAR2(4), quarter VARCHAR2(2), month_num VARCHAR2(2),
  month_name VARCHAR2(3), year_month VARCHAR2(7), weekday_name VARCHAR2(3), is_weekend VARCHAR2(1))
ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY hosp_data_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' MISSING FIELD VALUES ARE NULL)
  LOCATION ('dim_date.csv')) REJECT LIMIT 0;

CREATE TABLE ext_dim_wards (
  ward_id VARCHAR2(5), ward_name VARCHAR2(60), department VARCHAR2(40), ward_type VARCHAR2(20), bed_count VARCHAR2(4))
ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY hosp_data_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' MISSING FIELD VALUES ARE NULL)
  LOCATION ('dim_wards.csv')) REJECT LIMIT 0;

CREATE TABLE ext_dim_patients (
  patient_id VARCHAR2(10), gender VARCHAR2(10), city VARCHAR2(40), insurance_type VARCHAR2(30), date_of_birth VARCHAR2(10))
ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY hosp_data_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' MISSING FIELD VALUES ARE NULL)
  LOCATION ('dim_patients.csv')) REJECT LIMIT 0;

CREATE TABLE ext_fact_admissions (
  admission_id VARCHAR2(10), patient_id VARCHAR2(10), ward_id VARCHAR2(5), admission_datetime VARCHAR2(19),
  discharge_datetime VARCHAR2(19), admission_type VARCHAR2(10), er_arrival_datetime VARCHAR2(19),
  diagnosis_code VARCHAR2(10), diagnosis_desc VARCHAR2(60), discharge_disposition VARCHAR2(40), total_charges VARCHAR2(20),
  admission_date VARCHAR2(10), discharge_date VARCHAR2(10), los_days VARCHAR2(6), is_discharged VARCHAR2(1),
  is_day_case VARCHAR2(1), is_emergency VARCHAR2(1), is_deceased VARCHAR2(1), is_long_stay VARCHAR2(1),
  is_weekend_discharge VARCHAR2(1), er_wait_hours VARCHAR2(10), age_at_admission VARCHAR2(4), age_band VARCHAR2(10),
  is_readmit_eligible_index VARCHAR2(1), is_readmitted_30d VARCHAR2(1), is_readmission VARCHAR2(1), department VARCHAR2(40))
ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY hosp_data_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' MISSING FIELD VALUES ARE NULL)
  LOCATION ('fact_admissions.csv')) REJECT LIMIT 0;

CREATE TABLE ext_fact_daily_ward_census (
  census_date VARCHAR2(10), ward_id VARCHAR2(5), bed_count VARCHAR2(4), occupied_beds VARCHAR2(4),
  admissions VARCHAR2(4), discharges VARCHAR2(4), occupancy_rate VARCHAR2(8))
ORGANIZATION EXTERNAL (TYPE ORACLE_LOADER DEFAULT DIRECTORY hosp_data_dir
  ACCESS PARAMETERS (RECORDS DELIMITED BY NEWLINE SKIP 1 FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' MISSING FIELD VALUES ARE NULL)
  LOCATION ('fact_daily_ward_census.csv')) REJECT LIMIT 0;

INSERT INTO dim_date
SELECT TO_DATE(calendar_date,'YYYY-MM-DD'), TO_NUMBER(date_key), TO_NUMBER(year), quarter, TO_NUMBER(month_num),
       month_name, year_month, weekday_name, TO_NUMBER(is_weekend) FROM ext_dim_date;

INSERT INTO dim_wards SELECT ward_id, ward_name, department, ward_type, TO_NUMBER(bed_count) FROM ext_dim_wards;

INSERT INTO dim_patients
SELECT patient_id, gender, city, insurance_type, TO_DATE(date_of_birth,'YYYY-MM-DD') FROM ext_dim_patients;

INSERT INTO fact_admissions
SELECT admission_id, patient_id, ward_id,
       TO_DATE(admission_datetime,'YYYY-MM-DD HH24:MI:SS'), TO_DATE(discharge_datetime,'YYYY-MM-DD HH24:MI:SS'),
       admission_type, TO_DATE(er_arrival_datetime,'YYYY-MM-DD HH24:MI:SS'), diagnosis_code, diagnosis_desc,
       discharge_disposition, TO_NUMBER(total_charges),
       TO_DATE(admission_date,'YYYY-MM-DD'), TO_DATE(discharge_date,'YYYY-MM-DD'), TO_NUMBER(los_days),
       TO_NUMBER(is_discharged), TO_NUMBER(is_day_case), TO_NUMBER(is_emergency), TO_NUMBER(is_deceased),
       TO_NUMBER(is_long_stay), TO_NUMBER(is_weekend_discharge), TO_NUMBER(er_wait_hours), TO_NUMBER(age_at_admission),
       age_band, TO_NUMBER(is_readmit_eligible_index), TO_NUMBER(is_readmitted_30d), TO_NUMBER(is_readmission), department
FROM ext_fact_admissions;

INSERT INTO fact_daily_ward_census
SELECT TO_DATE(census_date,'YYYY-MM-DD'), ward_id, TO_NUMBER(bed_count), TO_NUMBER(occupied_beds),
       TO_NUMBER(admissions), TO_NUMBER(discharges), TO_NUMBER(occupancy_rate) FROM ext_fact_daily_ward_census;

COMMIT;

-- Row-count verification (expected values in docs/test_report.md)
SELECT 'dim_date' tbl, COUNT(*) n FROM dim_date UNION ALL
SELECT 'dim_wards', COUNT(*) FROM dim_wards UNION ALL
SELECT 'dim_patients', COUNT(*) FROM dim_patients UNION ALL
SELECT 'fact_admissions', COUNT(*) FROM fact_admissions UNION ALL
SELECT 'fact_daily_ward_census', COUNT(*) FROM fact_daily_ward_census;
