"""KPI engine. Definitions mirror sql/oracle/03_kpi_views.sql and powerbi/DAX_measures.dax exactly."""
import numpy as np
import pandas as pd
from . import config as C


def _pct(n, d):
    return round(float(n) / float(d) * 100, 2) if d else np.nan


def kpi_block(a: pd.DataFrame, census: pd.DataFrame, beds: int) -> dict:
    dis = a[a["is_discharged"] == 1]
    elig = a[a["is_readmit_eligible_index"] == 1]
    ndays = census["census_date"].nunique()
    occ_bd, avail_bd = census["occupied_beds"].sum(), census["bed_count"].sum()
    daily = census.groupby("census_date")[["occupied_beds", "bed_count"]].sum()
    daily_rate = daily["occupied_beds"] / daily["bed_count"]
    return {
        "total_admissions": int(len(a)),
        "total_discharges": int(len(dis)),
        "emergency_admission_pct": _pct(a["is_emergency"].sum(), len(a)),
        "alos_days": round(float(dis["los_days"].mean()), 2),
        "bed_occupancy_pct": _pct(occ_bd, avail_bd),
        "occupied_bed_days": int(occ_bd),
        "available_bed_days": int(avail_bd),
        "avg_daily_census": round(occ_bd / ndays, 2),
        "bed_turnover_rate": round(len(dis) / beds, 2),
        "readmission_30d_pct": _pct(elig["is_readmitted_30d"].sum(), len(elig)),
        "mortality_pct": _pct(dis["is_deceased"].sum(), len(dis)),
        "long_stay_pct": _pct(dis["is_long_stay"].sum(), len(dis)),
        "day_case_pct": _pct(dis["is_day_case"].sum(), len(dis)),
        "weekend_discharge_pct": _pct(dis["is_weekend_discharge"].sum(), len(dis)),
        "avg_er_wait_hours": round(float(a["er_wait_hours"].mean()), 2),
        "peak_occupancy_pct": round(float(daily_rate.max() * 100), 2),
        "overcapacity_days": int((daily_rate > C.OVERCAPACITY_THRESHOLD).sum()),
        "total_charges": round(float(a["total_charges"].sum()), 2),
        "avg_charge_per_admission": round(float(a["total_charges"].mean()), 2),
    }


def overall_kpis(a, census, wards) -> pd.DataFrame:
    k = kpi_block(a, census, int(wards["bed_count"].sum()))
    return pd.DataFrame({"kpi": list(k), "value": pd.Series(list(k.values()), dtype=object)})


def kpis_by_ward(a, census, wards) -> pd.DataFrame:
    rows = []
    for w in wards.itertuples():
        k = kpi_block(a[a["ward_id"] == w.ward_id], census[census["ward_id"] == w.ward_id], w.bed_count)
        rows.append({"ward_id": w.ward_id, "ward_name": w.ward_name, "department": w.department,
                     "bed_count": w.bed_count, **k})
    return pd.DataFrame(rows)


def monthly_kpis(a, census) -> pd.DataFrame:
    """Admissions/emergency by admission month; discharge-based KPIs by discharge month; occupancy by census month."""
    a = a.assign(adm_m=a["admission_date"].dt.strftime("%Y-%m"), dis_m=a["discharge_date"].dt.strftime("%Y-%m"))
    adm = a.groupby("adm_m").agg(admissions=("admission_id", "count"), emergency=("is_emergency", "sum"))
    d = a[a["is_discharged"] == 1].groupby("dis_m").agg(discharges=("admission_id", "count"), alos_days=("los_days", "mean"),
                                                         deaths=("is_deceased", "sum"))
    e = a[a["is_readmit_eligible_index"] == 1].groupby("dis_m").agg(eligible=("admission_id", "count"),
                                                                    readmitted=("is_readmitted_30d", "sum"))
    c = census.assign(m=census["census_date"].dt.strftime("%Y-%m")).groupby("m")[["occupied_beds", "bed_count"]].sum()
    m = adm.join(d, how="outer").join(e, how="outer").join(c, how="outer").fillna(0)
    m.index.name = "year_month"
    out = pd.DataFrame({
        "admissions": m["admissions"].astype(int),
        "emergency_admission_pct": (m["emergency"] / m["admissions"] * 100).round(2),
        "discharges": m["discharges"].astype(int),
        "alos_days": m["alos_days"].round(2),
        "mortality_pct": (m["deaths"] / m["discharges"] * 100).round(2),
        "readmission_30d_pct": (m["readmitted"] / m["eligible"].replace(0, np.nan) * 100).round(2),
        "bed_occupancy_pct": (m["occupied_beds"] / m["bed_count"] * 100).round(2),
    })
    return out.reset_index()
