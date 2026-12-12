"""Runs sql/oracle/03_kpi_views.sql in DuckDB (mechanical Oracle->DuckDB translation of NVL/TO_CHAR)
and asserts parity with the Python KPI outputs. NOTE: this validates SQL logic, not Oracle-specific DDL/loader syntax."""
import json, re
from pathlib import Path
import duckdb, pandas as pd, pytest

ROOT = Path(__file__).resolve().parents[1]
P, R = ROOT / "data" / "processed", ROOT / "reports"


def translate(sql: str) -> str:
    sql = re.sub(r"\bNVL\(", "COALESCE(", sql)
    sql = re.sub(r"TO_CHAR\((\w+),\s*'YYYY-MM'\)", r"strftime(\1, '%Y-%m')", sql)
    return sql


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect()
    for t in ["dim_date", "dim_wards", "fact_admissions", "fact_daily_ward_census"]:
        c.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('{P / (t + '.csv')}')")
    c.execute("ALTER TABLE dim_date ALTER calendar_date TYPE DATE")
    c.execute(translate((ROOT / "sql/oracle/03_kpi_views.sql").read_text()))
    return c


def test_overall_kpis_match(con):
    sql = con.execute("SELECT * FROM v_kpi_summary").df().iloc[0].to_dict()
    py = json.loads((R / "kpi_summary.json").read_text())
    assert set(sql) == set(py)
    for k, v in py.items():
        assert float(sql[k]) == pytest.approx(v, abs=0.011), k


def test_ward_kpis_match(con):
    s = con.execute("SELECT * FROM v_kpi_by_ward ORDER BY ward_id").df()
    p = pd.read_csv(R / "kpi_by_ward.csv").sort_values("ward_id")
    for col in ["alos_days", "bed_occupancy_pct", "readmission_30d_pct", "mortality_pct", "total_admissions", "bed_turnover_rate"]:
        assert s[col].astype(float).values == pytest.approx(p[col].values, abs=0.011), col


def test_monthly_kpis_match(con):
    s = con.execute("SELECT * FROM v_kpi_monthly ORDER BY year_month").df()
    p = pd.read_csv(R / "kpi_monthly.csv").sort_values("year_month")
    for col in ["admissions", "alos_days", "bed_occupancy_pct", "readmission_30d_pct", "mortality_pct"]:
        assert s[col].astype(float).fillna(0).values == pytest.approx(p[col].fillna(0).values, abs=0.011), col


def test_census_view_matches_python_census(con):
    d = con.execute("""SELECT COUNT(*) FROM v_daily_ward_census v JOIN fact_daily_ward_census t
        ON t.census_date = v.census_date AND t.ward_id = v.ward_id WHERE v.occupied_beds <> t.occupied_beds""").fetchone()[0]
    assert d == 0
