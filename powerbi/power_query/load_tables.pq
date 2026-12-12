// Power Query (M) - paste each query into Home > Transform data > New Source > Blank Query > Advanced Editor.
// First create a text parameter  DataFolder  e.g.  C:\Projects\Hospital_Admissions_Analytics\data\processed\

// ---------- dim_date ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_date.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"calendar_date", type date}, {"date_key", Int64.Type}, {"year", Int64.Type},
        {"quarter", type text}, {"month_num", Int64.Type}, {"month_name", type text}, {"year_month", type text},
        {"weekday_name", type text}, {"is_weekend", Int64.Type}}, "en-US")
in Typed

// ---------- dim_wards ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_wards.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"bed_count", Int64.Type}}, "en-US")
in Typed

// ---------- dim_patients ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_patients.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"date_of_birth", type date}}, "en-US")
in Typed

// ---------- fact_admissions ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_admissions.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"admission_datetime", type datetime}, {"discharge_datetime", type datetime}, {"er_arrival_datetime", type datetime},
        {"admission_date", type date}, {"discharge_date", type date}, {"total_charges", type number}, {"los_days", Int64.Type},
        {"is_discharged", Int64.Type}, {"is_day_case", Int64.Type}, {"is_emergency", Int64.Type}, {"is_deceased", Int64.Type},
        {"is_long_stay", Int64.Type}, {"is_weekend_discharge", Int64.Type}, {"er_wait_hours", type number},
        {"age_at_admission", Int64.Type}, {"is_readmit_eligible_index", Int64.Type}, {"is_readmitted_30d", Int64.Type},
        {"is_readmission", Int64.Type}}, "en-US")
in Typed

// ---------- fact_daily_ward_census ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_daily_ward_census.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"census_date", type date}, {"bed_count", Int64.Type},
        {"occupied_beds", Int64.Type}, {"admissions", Int64.Type}, {"discharges", Int64.Type}, {"occupancy_rate", type number}}, "en-US")
in Typed
