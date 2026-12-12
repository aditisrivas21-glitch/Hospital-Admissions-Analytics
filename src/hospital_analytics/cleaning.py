"""Data cleaning, business-rule enforcement and feature engineering."""
import numpy as np
import pandas as pd
from . import config as C


def _parse_dt(s: pd.Series) -> pd.Series:
    """BR-02: accept ISO (YYYY-MM-DD HH:MM[:SS]) and DD/MM/YYYY HH:MM formats."""
    iso = pd.to_datetime(s, format="ISO8601", errors="coerce")
    dmy = pd.to_datetime(s, format="%d/%m/%Y %H:%M", errors="coerce")
    return iso.fillna(dmy)


def clean_patients(p: pd.DataFrame):
    log = {"patients_raw_rows": len(p)}
    p = p.drop_duplicates("patient_id", keep="first").copy()
    log["patients_duplicates_removed"] = log["patients_raw_rows"] - len(p)
    p["gender"] = p["gender"].fillna("").str.strip().str.lower().map(C.GENDER_MAP).fillna("Unknown")
    p["date_of_birth"] = pd.to_datetime(p["date_of_birth"], errors="coerce")
    bad = p["date_of_birth"] > pd.Timestamp(C.PERIOD_END)
    log["patients_invalid_dob_nulled"] = int(bad.sum())
    p.loc[bad, "date_of_birth"] = pd.NaT
    log["patients_missing_city_filled"] = int(p["city"].isna().sum())
    p["city"] = p["city"].fillna("Unknown")
    return p.reset_index(drop=True), log


def clean_admissions(a: pd.DataFrame, patients: pd.DataFrame, wards: pd.DataFrame):
    log = {"admissions_raw_rows": len(a)}
    a = a.drop_duplicates("admission_id", keep="first").copy()                         # BR-01
    log["admissions_duplicates_removed"] = log["admissions_raw_rows"] - len(a)
    for col in ["admission_datetime", "discharge_datetime", "er_arrival_datetime"]:   # BR-02
        a[col] = _parse_dt(a[col])
    log["admissions_unparseable_admit_dt_removed"] = int(a["admission_datetime"].isna().sum())
    a = a[a["admission_datetime"].notna()]
    a["admission_type"] = a["admission_type"].str.strip().str.lower().map(C.ADMISSION_TYPE_MAP)  # BR-03
    log["admissions_unmapped_type_removed"] = int(a["admission_type"].isna().sum())
    a = a[a["admission_type"].notna()]

    bad_dates = a["discharge_datetime"].notna() & (a["discharge_datetime"] < a["admission_datetime"])  # BR-05
    log["admissions_discharge_before_admit_removed"] = int(bad_dates.sum())
    a = a[~bad_dates]
    no_ward = a["ward_id"].isna() | ~a["ward_id"].isin(wards["ward_id"])               # BR-06
    log["admissions_missing_ward_removed"] = int(no_ward.sum())
    a = a[~no_ward]
    orphan = ~a["patient_id"].isin(patients["patient_id"])                              # BR-06
    log["admissions_orphan_patient_removed"] = int(orphan.sum())
    a = a[~orphan].copy()

    neg = a["total_charges"] < 0                                                        # BR-08
    log["admissions_negative_charges_nulled"] = int(neg.sum())
    log["admissions_missing_charges"] = int(a["total_charges"].isna().sum())
    a.loc[neg, "total_charges"] = np.nan

    # ---- Derived fields -------------------------------------------------------
    a["admission_date"] = a["admission_datetime"].dt.normalize()
    a["discharge_date"] = a["discharge_datetime"].dt.normalize()
    a["los_days"] = (a["discharge_date"] - a["admission_date"]).dt.days                 # BR-12 (NaN if still admitted)
    a["is_discharged"] = a["discharge_date"].notna().astype(int)
    a["is_day_case"] = (a["los_days"] == 0).astype(int)
    a["is_emergency"] = (a["admission_type"] == "Emergency").astype(int)
    a["is_deceased"] = (a["discharge_disposition"] == C.DECEASED_DISPOSITION).astype(int)
    a["is_long_stay"] = (a["los_days"] >= C.LONG_STAY_DAYS).astype(int)
    a["is_weekend_discharge"] = (a["discharge_date"].dt.dayofweek >= 5).astype(int) * a["is_discharged"]
    wait = (a["admission_datetime"] - a["er_arrival_datetime"]).dt.total_seconds() / 3600
    a["er_wait_hours"] = wait.where((wait >= 0) & (wait <= 72)).round(2)
    a.loc[a["is_emergency"] == 0, "er_wait_hours"] = np.nan

    a = a.merge(patients[["patient_id", "date_of_birth"]], on="patient_id", how="left")
    age = ((a["admission_date"] - a["date_of_birth"]).dt.days / 365.25).apply(np.floor)
    a["age_at_admission"] = age.where(age.between(C.MIN_AGE, C.MAX_AGE)).astype("Int64")   # BR-04
    a["age_band"] = pd.cut(a["age_at_admission"].astype(float), [-1, 17, 39, 64, 79, 200],
                           labels=["0-17", "18-39", "40-64", "65-79", "80+"]).astype(str).replace("nan", "Unknown")
    a = a.drop(columns="date_of_birth")

    # BR-07: 30-day emergency readmission (next admission of same patient)
    a = a.sort_values(["patient_id", "admission_datetime", "admission_id"]).reset_index(drop=True)
    nxt = a.groupby("patient_id")
    a["next_admission_date"] = nxt["admission_date"].shift(-1)
    a["next_admission_type"] = nxt["admission_type"].shift(-1)
    gap = (a["next_admission_date"] - a["discharge_date"]).dt.days
    a["is_readmit_eligible_index"] = ((a["is_discharged"] == 1) & (a["is_deceased"] == 0) &
                                      (a["discharge_date"] <= pd.Timestamp(C.PERIOD_END) - pd.Timedelta(days=C.READMISSION_WINDOW_DAYS))).astype(int)
    a["is_readmitted_30d"] = (gap.between(0, C.READMISSION_WINDOW_DAYS) & (a["next_admission_type"] == "Emergency")
                              & (a["is_readmit_eligible_index"] == 1)).astype(int)
    prev_dis = nxt["discharge_date"].shift(1)
    pgap = (a["admission_date"] - prev_dis).dt.days
    a["is_readmission"] = (pgap.between(0, C.READMISSION_WINDOW_DAYS) & (a["is_emergency"] == 1)).astype(int)
    log["admissions_overlapping_stays_flagged"] = int((gap < 0).sum())
    a = a.drop(columns=["next_admission_date", "next_admission_type"])
    a = a.sort_values("admission_id").reset_index(drop=True)
    log["admissions_clean_rows"] = len(a)
    return a, log


def build_daily_census(a: pd.DataFrame, wards: pd.DataFrame) -> pd.DataFrame:
    """Midnight census per ward per day: occupied if admission_date <= day < discharge_date (BR-13)."""
    days = pd.date_range(C.PERIOD_START, C.PERIOD_END, freq="D")
    end_excl = days[-1] + pd.Timedelta(days=1)
    out = []
    for w in wards.itertuples():
        sub = a[a["ward_id"] == w.ward_id]
        start = sub["admission_date"].values
        stop = sub["discharge_date"].fillna(end_excl).values
        delta = pd.Series(0, index=days.append(pd.DatetimeIndex([end_excl])))
        delta = delta.add(pd.Series(1, index=start).groupby(level=0).sum(), fill_value=0)
        delta = delta.add(-pd.Series(1, index=stop).groupby(level=0).sum(), fill_value=0)
        occ = delta.sort_index().cumsum().reindex(days)
        adm = sub.groupby("admission_date").size().reindex(days, fill_value=0)
        dis = sub.groupby("discharge_date").size().reindex(days, fill_value=0)
        out.append(pd.DataFrame({"census_date": days, "ward_id": w.ward_id, "bed_count": w.bed_count,
                                 "occupied_beds": occ.values.astype(int), "admissions": adm.values,
                                 "discharges": dis.values}))
    c = pd.concat(out, ignore_index=True)
    c["occupancy_rate"] = (c["occupied_beds"] / c["bed_count"] * 100).round(2)
    return c


def build_dim_date() -> pd.DataFrame:
    d = pd.DataFrame({"calendar_date": pd.date_range(C.PERIOD_START, C.PERIOD_END, freq="D")})
    d["date_key"] = d["calendar_date"].dt.strftime("%Y%m%d").astype(int)
    d["year"] = d["calendar_date"].dt.year
    d["quarter"] = "Q" + d["calendar_date"].dt.quarter.astype(str)
    d["month_num"] = d["calendar_date"].dt.month
    d["month_name"] = d["calendar_date"].dt.strftime("%b")
    d["year_month"] = d["calendar_date"].dt.strftime("%Y-%m")
    d["weekday_name"] = d["calendar_date"].dt.strftime("%a")
    d["is_weekend"] = (d["calendar_date"].dt.dayofweek >= 5).astype(int)
    return d
