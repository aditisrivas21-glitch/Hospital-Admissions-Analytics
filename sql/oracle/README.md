# Oracle SQL scripts
Run in order: `01_create_tables.sql` -> `02_load_data.sql` (needs a `hosp_data_dir` DIRECTORY object pointing at `data/processed`) -> `03_kpi_views.sql` -> `04_analysis_queries.sql`.
Status: the logic of `03_kpi_views.sql` is tested against Python in DuckDB (`tests/test_sql_parity.py`). The DDL, external-table load and `04` queries use Oracle syntax and have **not** been executed on an Oracle database.
