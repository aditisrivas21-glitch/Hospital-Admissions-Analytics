-- =====================================================================
-- Hospital Admissions & Bed Occupancy Analytics | Oracle 19c+ DDL
-- Star schema loaded from data/processed/*.csv (output of the Python pipeline)
-- =====================================================================

BEGIN
  FOR t IN (SELECT table_name FROM user_tables
            WHERE table_name IN ('FACT_DAILY_WARD_CENSUS','FACT_ADMISSIONS','DIM_PATIENTS','DIM_WARDS','DIM_DATE')) LOOP
    EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
  END LOOP;
END;
/

CREATE TABLE dim_date (
  calendar_date   DATE          PRIMARY KEY,
  date_key        NUMBER(8)     NOT NULL UNIQUE,
  year            NUMBER(4)     NOT NULL,
  quarter         VARCHAR2(2)   NOT NULL,
  month_num       NUMBER(2)     NOT NULL,
  month_name      VARCHAR2(3)   NOT NULL,
  year_month      VARCHAR2(7)   NOT NULL,
  weekday_name    VARCHAR2(3)   NOT NULL,
  is_weekend      NUMBER(1)     NOT NULL CHECK (is_weekend IN (0,1))
);

CREATE TABLE dim_wards (
  ward_id     VARCHAR2(5)   PRIMARY KEY,
  ward_name   VARCHAR2(60)  NOT NULL,
  department  VARCHAR2(40)  NOT NULL,
  ward_type   VARCHAR2(20)  NOT NULL,
  bed_count   NUMBER(4)     NOT NULL CHECK (bed_count > 0)
);

CREATE TABLE dim_patients (
  patient_id      VARCHAR2(10)  PRIMARY KEY,
  gender          VARCHAR2(10)  NOT NULL CHECK (gender IN ('Male','Female','Unknown')),
  city            VARCHAR2(40)  NOT NULL,
  insurance_type  VARCHAR2(30)  NOT NULL,
  date_of_birth   DATE
);

CREATE TABLE fact_admissions (
  admission_id               VARCHAR2(10)  PRIMARY KEY,
  patient_id                 VARCHAR2(10)  NOT NULL REFERENCES dim_patients(patient_id),
  ward_id                    VARCHAR2(5)   NOT NULL REFERENCES dim_wards(ward_id),
  admission_datetime         DATE          NOT NULL,
  discharge_datetime         DATE,
  admission_type             VARCHAR2(10)  NOT NULL CHECK (admission_type IN ('Emergency','Elective','Transfer')),
  er_arrival_datetime        DATE,
  diagnosis_code             VARCHAR2(10),
  diagnosis_desc             VARCHAR2(60),
  discharge_disposition      VARCHAR2(40),
  total_charges              NUMBER(12,2)  CHECK (total_charges >= 0),
  admission_date             DATE          NOT NULL,
  discharge_date             DATE,
  los_days                   NUMBER(5),
  is_discharged              NUMBER(1),
  is_day_case                NUMBER(1),
  is_emergency               NUMBER(1),
  is_deceased                NUMBER(1),
  is_long_stay               NUMBER(1),
  is_weekend_discharge       NUMBER(1),
  er_wait_hours              NUMBER(6,2),
  age_at_admission           NUMBER(3),
  age_band                   VARCHAR2(10),
  is_readmit_eligible_index  NUMBER(1),
  is_readmitted_30d          NUMBER(1),
  is_readmission             NUMBER(1),
  department                 VARCHAR2(40),
  CONSTRAINT chk_dates CHECK (discharge_datetime IS NULL OR discharge_datetime >= admission_datetime)
);

-- Python-built census (kept for reconciliation against v_daily_ward_census)
CREATE TABLE fact_daily_ward_census (
  census_date     DATE         NOT NULL REFERENCES dim_date(calendar_date),
  ward_id         VARCHAR2(5)  NOT NULL REFERENCES dim_wards(ward_id),
  bed_count       NUMBER(4)    NOT NULL,
  occupied_beds   NUMBER(4)    NOT NULL,
  admissions      NUMBER(4)    NOT NULL,
  discharges      NUMBER(4)    NOT NULL,
  occupancy_rate  NUMBER(6,2),
  CONSTRAINT pk_census PRIMARY KEY (census_date, ward_id)
);

CREATE INDEX ix_adm_patient   ON fact_admissions (patient_id, admission_datetime);
CREATE INDEX ix_adm_ward_dates ON fact_admissions (ward_id, admission_date, discharge_date);
CREATE INDEX ix_adm_discharge ON fact_admissions (discharge_date);
