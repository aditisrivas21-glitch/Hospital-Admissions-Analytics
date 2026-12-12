# Hospital Admissions & Bed Occupancy Analytics

End-to-end analytics project: Python cleaning and KPIs, Jupyter notebook, Oracle SQL, Power BI DAX/model/spec, documentation, a slide deck and interview prep. 2 years (2024-2025), 12 wards, 298 beds, ~39k admissions.

> **Honest status.** Data is **synthetic** (seeded, with deliberate quality defects). Python and the SQL KPI logic are tested (10 pytest tests, DuckDB parity). Oracle DDL/loader and the DAX are written but **not executed**; **no .pbix is included** - build it from `powerbi/`.

## Headline KPIs
Occupancy **84.93%** (target 85%) - ALOS **4.75 d** - 30-day readmission **8.92%** - mortality **1.86%** - **22** days >95% occupancy (peak 97.65%) - weekend discharges 16.4% of all.

![preview](reports/figures/00_dashboard_preview.png)
*Python-rendered preview, not a Power BI export.*

## Quick start
```bash
pip install -r requirements.txt
python run_all.py          # data -> pipeline -> tests -> notebook -> deck
```
Or step by step: `PYTHONPATH=src python -m hospital_analytics.pipeline`, `pytest tests`.

## Layout
| Path | Contents |
|---|---|
| `data/raw` | synthetic raw CSVs (defects included) |
| `data/processed` | star schema CSVs (used by SQL and Power BI) |
| `src/hospital_analytics` | config (rules), generate_data, cleaning, kpis, visuals, pipeline |
| `notebooks` | executed `Hospital_Admissions_Analysis.ipynb` (+ builder) |
| `sql/oracle` | DDL, load, KPI views, analysis queries |
| `powerbi` | DAX measures, Power Query, model, theme, dashboard spec |
| `docs` | business rules, KPI definitions, data dictionary, test report |
| `presentation` | 10-slide deck (.pptx) + builder |
| `interview_prep` | pitch, Q&A, resume bullets |
| `reports` | KPI CSV/JSON, DQ report, figures |
| `tests` | pytest suite |

## Using your own data
Replace the CSVs in `data/raw` with the same columns (`admissions_raw.csv`, `patients_raw.csv`, `wards.csv`), adjust `PERIOD_START/END` in `config.py`, and run `PYTHONPATH=src python -m hospital_analytics.pipeline`.

## Power BI / Oracle
See `powerbi/data_model.md`, `powerbi/dashboard_spec.md` (includes expected values to verify) and `sql/oracle/README.md`.

License: MIT

## Run the interactive dashboard locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy the dashboard (Streamlit Community Cloud)
1. Push this project folder to a GitHub repository.
2. Open Streamlit Community Cloud and sign in with GitHub.
3. Choose **Create app**, select your repository and branch, and set the main file path to `app.py`.
4. Deploy. Streamlit installs packages from `requirements.txt`.

The dashboard uses the included processed CSVs and report files. If you regenerate the project data, commit the updated outputs and redeploy. This project uses synthetic data; do not replace it with identifiable patient information.

## GitHub upload from your computer
From this project folder, run:
```bash
git init
git add .
git commit -m "Add hospital admissions analytics project"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```
Replace the remote URL with the repository you create on GitHub. If Git reports that a remote already exists, use `git remote set-url origin <your-repository-url>` instead.
