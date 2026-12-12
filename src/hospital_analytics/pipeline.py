"""End-to-end pipeline: raw CSV -> clean CSV -> census -> KPIs -> figures."""
import json
import pandas as pd
from . import config as C, cleaning, kpis, visuals
from .generate_data import main as generate_raw


def run(regenerate: bool = False, figures: bool = True):
    if regenerate or not (C.RAW_DIR / "admissions_raw.csv").exists():
        generate_raw()
    wards = pd.read_csv(C.RAW_DIR / "wards.csv")
    patients, plog = cleaning.clean_patients(pd.read_csv(C.RAW_DIR / "patients_raw.csv"))
    adm, alog = cleaning.clean_admissions(pd.read_csv(C.RAW_DIR / "admissions_raw.csv"), patients, wards)
    adm = adm.merge(wards[["ward_id", "department"]], on="ward_id", how="left")
    census = cleaning.build_daily_census(adm, wards)
    dim_date = cleaning.build_dim_date()

    overall = kpis.overall_kpis(adm, census, wards)
    by_ward = kpis.kpis_by_ward(adm, census, wards)
    monthly = kpis.monthly_kpis(adm, census)
    dq = pd.DataFrame({"check": list({**plog, **alog}), "value": list({**plog, **alog}.values())})

    C.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    fmt = "%Y-%m-%d %H:%M:%S"
    out = adm.copy()
    for col in ["admission_datetime", "discharge_datetime", "er_arrival_datetime"]:
        out[col] = out[col].dt.strftime(fmt)
    for col in ["admission_date", "discharge_date"]:
        out[col] = out[col].dt.strftime("%Y-%m-%d")
    out.to_csv(C.PROCESSED_DIR / "fact_admissions.csv", index=False)
    p = patients.copy(); p["date_of_birth"] = p["date_of_birth"].dt.strftime("%Y-%m-%d")
    p.to_csv(C.PROCESSED_DIR / "dim_patients.csv", index=False)
    wards.to_csv(C.PROCESSED_DIR / "dim_wards.csv", index=False)
    c = census.copy(); c["census_date"] = c["census_date"].dt.strftime("%Y-%m-%d")
    c.to_csv(C.PROCESSED_DIR / "fact_daily_ward_census.csv", index=False)
    d = dim_date.copy(); d["calendar_date"] = d["calendar_date"].dt.strftime("%Y-%m-%d")
    d.to_csv(C.PROCESSED_DIR / "dim_date.csv", index=False)
    overall.to_csv(C.REPORT_DIR / "kpi_summary.csv", index=False)
    by_ward.to_csv(C.REPORT_DIR / "kpi_by_ward.csv", index=False)
    monthly.to_csv(C.REPORT_DIR / "kpi_monthly.csv", index=False)
    dq.to_csv(C.REPORT_DIR / "data_quality_report.csv", index=False)
    kdict = dict(zip(overall["kpi"], overall["value"]))
    (C.REPORT_DIR / "kpi_summary.json").write_text(json.dumps(kdict, indent=2, default=float))
    if figures:
        visuals.make_all(adm, census, monthly, by_ward, kdict)
    return {"admissions": adm, "patients": patients, "wards": wards, "census": census, "dim_date": dim_date,
            "overall": overall, "by_ward": by_ward, "monthly": monthly, "dq": dq}


if __name__ == "__main__":
    r = run()
    print(r["dq"].to_string(index=False)); print(r["overall"].to_string(index=False))
