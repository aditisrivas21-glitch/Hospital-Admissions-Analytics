"""Interactive Streamlit dashboard for the synthetic hospital analytics project."""
from pathlib import Path
import json
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
DATA = ROOT / "data" / "processed"

st.set_page_config(page_title="Hospital Admissions Analytics", page_icon="🏥", layout="wide")
st.title("Hospital Admissions & Bed Occupancy Dashboard")
st.caption("Portfolio demonstration using synthetic hospital data (2024–2025). Not for clinical or operational decisions.")

required = [REPORTS / "kpi_summary.json", REPORTS / "kpi_monthly.csv", REPORTS / "kpi_by_ward.csv"]
if not all(p.exists() for p in required):
    st.error("Dashboard data files are missing. Run `python run_all.py` from the project root, then redeploy.")
    st.stop()

kpis = json.loads((REPORTS / "kpi_summary.json").read_text())
monthly = pd.read_csv(REPORTS / "kpi_monthly.csv")
wards = pd.read_csv(REPORTS / "kpi_by_ward.csv")

st.sidebar.header("Filters")
departments = ["All"] + sorted(wards["department"].dropna().unique().tolist())
department = st.sidebar.selectbox("Department", departments)
ward_names = ["All"] + sorted(wards.loc[wards.department == department, "ward_name"].tolist()) if department != "All" else ["All"] + sorted(wards["ward_name"].tolist())
ward = st.sidebar.selectbox("Ward", ward_names)

filtered_wards = wards.copy()
if department != "All":
    filtered_wards = filtered_wards[filtered_wards.department == department]
if ward != "All":
    filtered_wards = filtered_wards[filtered_wards.ward_name == ward]

# Project-wide headline metrics are intentionally not recomputed for ward filters.
a, b, c, d, e, f = st.columns(6)
a.metric("Admissions", f"{int(kpis['total_admissions']):,}")
b.metric("Bed occupancy", f"{kpis['bed_occupancy_pct']:.2f}%", "Target: 85%")
c.metric("ALOS", f"{kpis['alos_days']:.2f} days")
d.metric("30-day readmission", f"{kpis['readmission_30d_pct']:.2f}%")
e.metric("Mortality", f"{kpis['mortality_pct']:.2f}%")
f.metric("Overcapacity days", f"{int(kpis['overcapacity_days'])}")

st.subheader("Monthly trends")
metric = st.selectbox("Trend", ["bed_occupancy_pct", "admissions", "alos_days", "readmission_30d_pct", "mortality_pct"], format_func=lambda x: {
    "bed_occupancy_pct": "Bed occupancy (%)", "admissions": "Admissions", "alos_days": "Average length of stay (days)",
    "readmission_30d_pct": "30-day readmission (%)", "mortality_pct": "Mortality (%)"}[x])
chart_data = monthly.set_index("year_month")[[metric]]
st.line_chart(chart_data)

left, right = st.columns(2)
with left:
    st.subheader("Ward occupancy")
    st.bar_chart(filtered_wards.set_index("ward_name")[["bed_occupancy_pct"]].sort_values("bed_occupancy_pct", ascending=False))
with right:
    st.subheader("Average length of stay by ward")
    st.bar_chart(filtered_wards.set_index("ward_name")[["alos_days"]].sort_values("alos_days", ascending=False))

st.subheader("Ward-level KPI details")
st.dataframe(filtered_wards, use_container_width=True, hide_index=True)

st.subheader("Data quality & project notes")
st.info("The source records are synthetic and include deliberate data-quality defects for demonstration. Oracle SQL and Power BI assets are provided as implementation materials; they have not been executed in Oracle or Power BI Desktop. The repository does not contain a Power BI .pbix file.")
if (REPORTS / "data_quality_report.csv").exists():
    with st.expander("View data quality report"):
        st.dataframe(pd.read_csv(REPORTS / "data_quality_report.csv"), use_container_width=True, hide_index=True)
