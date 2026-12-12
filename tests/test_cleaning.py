import sys
from pathlib import Path
import pandas as pd, pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from hospital_analytics import cleaning, config as C

WARDS = pd.DataFrame({"ward_id": ["W01"], "ward_name": ["A"], "department": ["Med"], "ward_type": ["G"], "bed_count": [2]})
PAT = pd.DataFrame({"patient_id": ["P1", "P2"], "gender": ["m", "F"], "city": ["X", None],
                    "insurance_type": ["Private"] * 2, "date_of_birth": ["1980-01-01", "2030-01-01"]})


def adm(rows):
    cols = ["admission_id", "patient_id", "ward_id", "admission_datetime", "discharge_datetime", "admission_type",
            "er_arrival_datetime", "diagnosis_code", "diagnosis_desc", "discharge_disposition", "total_charges"]
    return pd.DataFrame(rows, columns=cols)


def run(rows):
    p, _ = cleaning.clean_patients(PAT)
    a, log = cleaning.clean_admissions(adm(rows), p, WARDS)
    return p, a, log


def test_patient_cleaning():
    p, log = cleaning.clean_patients(PAT)
    assert p.loc[p.patient_id == "P1", "gender"].iloc[0] == "Male"
    assert pd.isna(p.loc[p.patient_id == "P2", "date_of_birth"].iloc[0]) and log["patients_invalid_dob_nulled"] == 1
    assert (p["city"] == "Unknown").sum() == 1


def test_rules_dedupe_dates_types_and_orphans():
    rows = [["A1", "P1", "W01", "2024-01-01 08:00", "2024-01-04 10:00:00", "emer", None, "x", "x", "Home", 100.0],
            ["A1", "P1", "W01", "2024-01-01 08:00", "2024-01-04 10:00:00", "emer", None, "x", "x", "Home", 100.0],   # dup
            ["A2", "P1", "W01", "05/01/2024 09:00", "2024-01-06 10:00:00", "Planned", None, "x", "x", "Home", -5.0],  # DMY, neg charge
            ["A3", "P1", "W01", "2024-02-01 08:00", "2024-01-01 10:00:00", "Elective", None, "x", "x", "Home", 1.0],  # dis<adm
            ["A4", "P1", None, "2024-02-01 08:00", None, "Elective", None, "x", "x", None, 1.0],                       # no ward
            ["A5", "P9", "W01", "2024-02-01 08:00", None, "Elective", None, "x", "x", None, 1.0]]                      # orphan
    _, a, log = run(rows)
    assert list(a.admission_id) == ["A1", "A2"]
    assert a.set_index("admission_id").loc["A1", "admission_type"] == "Emergency"
    assert a.set_index("admission_id").loc["A2", "admission_datetime"] == pd.Timestamp("2024-01-05 09:00")
    assert pd.isna(a.set_index("admission_id").loc["A2", "total_charges"])
    assert (log["admissions_duplicates_removed"], log["admissions_discharge_before_admit_removed"],
            log["admissions_missing_ward_removed"], log["admissions_orphan_patient_removed"]) == (1, 1, 1, 1)


def test_los_and_flags():
    rows = [["A1", "P1", "W01", "2024-01-01 23:00", "2024-01-04 01:00:00", "Emergency", "2024-01-01 20:00", "x", "x", "Deceased", 1.0],
            ["A2", "P1", "W01", "2024-03-01 08:00", "2024-03-01 15:00:00", "Elective", None, "x", "x", "Home", 1.0],
            ["A3", "P1", "W01", "2024-04-01 08:00", None, "Elective", None, "x", "x", None, 1.0]]
    _, a, _ = run(rows)
    a = a.set_index("admission_id")
    assert a.loc["A1", "los_days"] == 3 and a.loc["A1", "er_wait_hours"] == 3.0 and a.loc["A1", "is_deceased"] == 1  # LOS = calendar-day difference
    assert a.loc["A2", "is_day_case"] == 1
    assert pd.isna(a.loc["A3", "los_days"]) and a.loc["A3", "is_discharged"] == 0


def test_readmission_rule():
    rows = [["A1", "P1", "W01", "2024-01-01 08:00", "2024-01-05 10:00:00", "Elective", None, "x", "x", "Home", 1.0],
            ["A2", "P1", "W01", "2024-01-20 08:00", "2024-01-22 10:00:00", "Emergency", None, "x", "x", "Home", 1.0],   # 15d, emergency -> readmit
            ["A3", "P1", "W01", "2024-03-01 08:00", "2024-03-03 10:00:00", "Emergency", None, "x", "x", "Home", 1.0],   # 39d gap -> no
            ["A4", "P1", "W01", "2024-03-10 08:00", "2024-03-12 10:00:00", "Elective", None, "x", "x", "Home", 1.0]]    # elective return -> no
    _, a, _ = run(rows)
    a = a.set_index("admission_id")
    assert a.loc["A1", "is_readmitted_30d"] == 1 and a.loc["A2", "is_readmitted_30d"] == 0 and a.loc["A3", "is_readmitted_30d"] == 0
    assert a.loc["A2", "is_readmission"] == 1 and a.loc["A4", "is_readmission"] == 0


def test_census_midnight_rule_and_open_stays():
    rows = [["A1", "P1", "W01", "2024-01-01 08:00", "2024-01-03 10:00:00", "Elective", None, "x", "x", "Home", 1.0],
            ["A2", "P1", "W01", "2025-12-30 08:00", None, "Elective", None, "x", "x", None, 1.0]]
    p, a, _ = run(rows)
    c = cleaning.build_daily_census(a, WARDS).set_index("census_date")["occupied_beds"]
    assert [c[pd.Timestamp(d)] for d in ["2024-01-01", "2024-01-02", "2024-01-03"]] == [1, 1, 0]   # discharge day not counted
    assert c[pd.Timestamp("2025-12-31")] == 1                                                      # still admitted


def test_processed_data_integrity():
    f = C.PROCESSED_DIR / "fact_admissions.csv"
    if not f.exists():
        pytest.skip("run the pipeline first")
    a = pd.read_csv(f)
    assert a["admission_id"].is_unique
    assert set(a["admission_type"]) <= {"Emergency", "Elective", "Transfer"}
    assert (a["los_days"].dropna() >= 0).all() and (a["total_charges"].dropna() >= 0).all()
    census = pd.read_csv(C.PROCESSED_DIR / "fact_daily_ward_census.csv")
    assert (census["occupied_beds"] <= census["bed_count"]).all()
