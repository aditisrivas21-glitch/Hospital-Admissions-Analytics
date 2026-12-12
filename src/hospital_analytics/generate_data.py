"""Generate a realistic synthetic raw dataset (with deliberate data-quality issues) for the project."""
import numpy as np
import pandas as pd
from . import config as C

WARDS = [  # ward_id, ward_name, department, ward_type, beds, mean_los, emergency_share
    ("W01", "Acute Medical Unit", "General Medicine", "Acute", 32, 2.5, 0.92),
    ("W02", "Medical Ward A", "General Medicine", "General", 30, 6.5, 0.85),
    ("W03", "Medical Ward B", "General Medicine", "General", 28, 7.0, 0.85),
    ("W04", "Cardiology Ward", "Cardiology", "Specialty", 24, 4.5, 0.70),
    ("W05", "Coronary Care Unit", "Cardiology", "Critical Care", 10, 3.0, 0.90),
    ("W06", "Surgical Ward A", "General Surgery", "General", 30, 4.0, 0.45),
    ("W07", "Orthopaedic Ward", "Orthopaedics", "Specialty", 28, 5.5, 0.40),
    ("W08", "Intensive Care Unit", "Critical Care", "Critical Care", 14, 4.0, 0.80),
    ("W09", "Paediatric Ward", "Paediatrics", "Specialty", 22, 2.5, 0.75),
    ("W10", "Maternity Ward", "Obstetrics", "Specialty", 26, 2.2, 0.60),
    ("W11", "Respiratory Ward", "Respiratory", "Specialty", 24, 6.0, 0.88),
    ("W12", "Elderly Care Ward", "Geriatrics", "General", 30, 11.0, 0.90),
]
DIAG = {
    "General Medicine": [("I10", "Hypertension"), ("E11", "Type 2 Diabetes"), ("N39", "Urinary Tract Infection"), ("R55", "Syncope")],
    "Cardiology": [("I21", "Acute Myocardial Infarction"), ("I50", "Heart Failure"), ("I48", "Atrial Fibrillation")],
    "General Surgery": [("K35", "Appendicitis"), ("K80", "Cholelithiasis"), ("K40", "Inguinal Hernia")],
    "Orthopaedics": [("S72", "Hip Fracture"), ("M17", "Knee Osteoarthritis"), ("S82", "Lower Leg Fracture")],
    "Critical Care": [("A41", "Sepsis"), ("J96", "Respiratory Failure")],
    "Paediatrics": [("J21", "Bronchiolitis"), ("A09", "Gastroenteritis"), ("J45", "Asthma")],
    "Obstetrics": [("O80", "Normal Delivery"), ("O82", "Caesarean Delivery")],
    "Respiratory": [("J44", "COPD"), ("J18", "Pneumonia"), ("J45", "Asthma")],
    "Geriatrics": [("F03", "Dementia"), ("R26", "Falls / Gait Abnormality"), ("J18", "Pneumonia")],
}
AGE = {"Paediatrics": (0, 15), "Obstetrics": (18, 44), "Geriatrics": (70, 100)}
CITIES = ["Mumbai", "Pune", "Thane", "Nashik", "Nagpur", "Navi Mumbai"]
INSURANCE = ["Private", "Government Scheme", "Self-Pay", "Corporate"]


def generate(seed: int = C.RANDOM_SEED):
    rng = np.random.default_rng(seed)
    wards = pd.DataFrame(WARDS, columns=["ward_id", "ward_name", "department", "ward_type",
                                          "bed_count", "mean_los", "emergency_share"])
    dates = pd.date_range(C.PERIOD_START, C.PERIOD_END, freq="D")
    n_pat = 16000
    patients = pd.DataFrame({
        "patient_id": [f"P{i:06d}" for i in range(1, n_pat + 1)],
        "gender": rng.choice(["M", "F", "Male", "female", "F", "M", "U"], n_pat, p=[.30, .30, .1, .1, .08, .1, .02]),
        "city": rng.choice(CITIES, n_pat, p=[.35, .2, .15, .1, .1, .1]),
        "insurance_type": rng.choice(INSURANCE, n_pat, p=[.35, .3, .2, .15]),
    })
    frail = rng.random(n_pat) < 0.12  # frequent attenders drive readmissions
    rows, aid = [], 1
    for w in wards.itertuples():
        occ = np.zeros(len(dates) + 400, dtype=int)  # nightly census, capacity-constrained
        rate = 0.98 * w.bed_count / (w.mean_los * 1.2)  # lognormal mean ~1.2x median
        for di, d in enumerate(dates):
            season = 1 + 0.12 * np.cos(2 * np.pi * (d.dayofyear - 15) / 365.25)
            wkday = 0.8 if d.dayofweek >= 5 else 1.07
            for _ in range(rng.poisson(rate * season * wkday * 1.0)):
                emerg = rng.random() < w.emergency_share
                atype = "Emergency" if emerg else ("Transfer" if rng.random() < 0.15 else "Elective")
                hour = rng.integers(0, 24) if emerg else rng.integers(7, 14)
                adm = d + pd.Timedelta(hours=int(hour), minutes=int(rng.integers(0, 60)))
                los = max(0.0, rng.lognormal(np.log(w.mean_los), 0.65) - 0.4)
                dis_day = (adm.normalize() + pd.Timedelta(days=int(round(los))))
                if dis_day.dayofweek >= 5 and rng.random() < 0.45:   # fewer weekend discharges
                    dis_day += pd.Timedelta(days=7 - dis_day.dayofweek)
                dis = dis_day + pd.Timedelta(hours=int(rng.integers(10, 19)), minutes=int(rng.integers(0, 60)))
                if dis <= adm:
                    dis = adm + pd.Timedelta(hours=int(rng.integers(4, 10)))
                nights = (dis.normalize() - adm.normalize()).days
                if nights and occ[di:di + nights].max() >= w.bed_count:
                    continue                                    # ward full -> patient diverted
                occ[di:di + nights] += 1
                pid = rng.integers(0, n_pat) if rng.random() > 0.20 else rng.choice(np.flatnonzero(frail))
                code, desc = DIAG[w.department][rng.integers(0, len(DIAG[w.department]))]
                mort = {"Critical Care": .12, "Geriatrics": .05, "Respiratory": .04, "Cardiology": .03}.get(w.department, .008)
                disp = rng.choice(["Deceased", "Home", "Transfer to Other Facility", "Rehabilitation", "Left Against Medical Advice"],
                                  p=[mort, (1 - mort) * .82, (1 - mort) * .07, (1 - mort) * .08, (1 - mort) * .03])
                er = adm - pd.Timedelta(minutes=int(rng.gamma(2.2, 95))) if emerg else pd.NaT
                charges = round(float(rng.lognormal(np.log(18000 + 9000 * los * (3 if w.ward_type == "Critical Care" else 1)), 0.3)), 2)
                rows.append([f"A{aid:07d}", f"P{pid + 1:06d}", w.ward_id, adm, dis, atype, er, code, desc, disp, charges])
                aid += 1
    adm = pd.DataFrame(rows, columns=["admission_id", "patient_id", "ward_id", "admission_datetime", "discharge_datetime",
                                      "admission_type", "er_arrival_datetime", "diagnosis_code", "diagnosis_desc",
                                      "discharge_disposition", "total_charges"])
    # Patients still in hospital at period end -> discharge unknown
    still_in = adm["discharge_datetime"] > pd.Timestamp(C.PERIOD_END) + pd.Timedelta(days=1)
    adm.loc[still_in, ["discharge_datetime", "discharge_disposition"]] = [pd.NaT, None]

    # Patient demographics with age by most common department
    first_dept = adm.merge(wards[["ward_id", "department"]]).groupby("patient_id")["department"].first()
    def dob(pid):
        lo, hi = AGE.get(first_dept.get(pid, ""), (18, 90))
        return pd.Timestamp(C.PERIOD_START) - pd.Timedelta(days=int(rng.uniform(lo, hi + 1) * 365.25))
    patients["date_of_birth"] = patients["patient_id"].map(dob)
    obs = adm["ward_id"] == "W10"
    patients.loc[patients["patient_id"].isin(adm.loc[obs, "patient_id"]), "gender"] = "F"

    # ---- Inject realistic data-quality issues ----
    adm["admission_type"] = adm["admission_type"].map(
        lambda t: rng.choice({"Emergency": ["Emergency", "emergency", "EMER", "ER", "Emergency "],
                               "Elective": ["Elective", "elective", "ELEC", "Planned"],
                               "Transfer": ["Transfer", "XFER", "transfer"]}[t], p=None) if rng.random() < .08 else t)
    n = len(adm)
    idx = rng.choice(n, int(n * .004), replace=False); adm.loc[idx, "ward_id"] = None
    idx = rng.choice(n, int(n * .002), replace=False)
    adm.loc[idx, "discharge_datetime"] = adm.loc[idx, "admission_datetime"] - pd.Timedelta(days=2)
    idx = rng.choice(n, int(n * .003), replace=False); adm.loc[idx, "total_charges"] *= -1
    idx = rng.choice(n, int(n * .005), replace=False); adm.loc[idx, "total_charges"] = np.nan
    idx = rng.choice(n, int(n * .001), replace=False); adm.loc[idx, "patient_id"] = "P999999"   # orphan patient
    adm["admission_datetime"] = adm["admission_datetime"].dt.strftime("%Y-%m-%d %H:%M")
    idx = rng.choice(n, int(n * .01), replace=False)    # mixed date format
    adm.loc[idx, "admission_datetime"] = pd.to_datetime(adm.loc[idx, "admission_datetime"]).dt.strftime("%d/%m/%Y %H:%M")
    adm = pd.concat([adm, adm.sample(frac=.01, random_state=seed)]).sort_values("admission_id").reset_index(drop=True)

    patients["date_of_birth"] = patients["date_of_birth"].dt.strftime("%Y-%m-%d")
    idx = rng.choice(n_pat, 12, replace=False); patients.loc[idx, "date_of_birth"] = "2030-01-01"
    patients = pd.concat([patients, patients.sample(40, random_state=seed)]).reset_index(drop=True)
    patients.loc[rng.choice(len(patients), 25, replace=False), "city"] = None

    wards_out = wards[["ward_id", "ward_name", "department", "ward_type", "bed_count"]]
    return wards_out, patients, adm


def main():
    C.RAW_DIR.mkdir(parents=True, exist_ok=True)
    w, p, a = generate()
    w.to_csv(C.RAW_DIR / "wards.csv", index=False)
    p.to_csv(C.RAW_DIR / "patients_raw.csv", index=False)
    a.to_csv(C.RAW_DIR / "admissions_raw.csv", index=False)
    print(f"raw: wards={len(w)} patients={len(p)} admissions={len(a)}")


if __name__ == "__main__":
    main()
