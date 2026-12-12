# Test & Verification Report

Run: `python run_all.py` (regenerates data with seed 42, runs pipeline, tests, notebook, deck). Result: **10 pytest tests passed**, notebook executed without errors, deck built.

| Component | Verified how | Status |
|---|---|---|
| Python cleaning rules BR-01..BR-08, BR-12..BR-14, readmission, census | `tests/test_cleaning.py` (unit tests on hand-built rows + processed-data integrity) | Tested |
| Python KPI engine | Notebook cross-check against `kpi_summary.json`; used by SQL parity tests | Tested |
| SQL KPI views vs Python (overall, by ward, monthly, census) | `tests/test_sql_parity.py` - views run in **DuckDB** after mechanical NVL/TO_CHAR translation; abs tolerance 0.011 | Tested (logic only) |
| Oracle DDL, external-table load, analysis queries (`01`, `02`, `04`) | Not executed - no Oracle instance available | **Not tested** |
| DAX measures, Power Query, theme | Written to mirror SQL; not opened in Power BI Desktop | **Not tested** |
| Power BI dashboard (.pbix) | Not generated; spec in `powerbi/dashboard_spec.md`, Python mock in `reports/figures/00_dashboard_preview.png` | **Does not exist** |
| Notebook | Executed with nbclient; outputs saved | Tested |
| Presentation | Built with python-pptx and visually checked via PDF render | Checked |

Known limits: data is synthetic; ~570 overlapping stays (same patient admitted before prior discharge) are flagged in the DQ log but kept.
