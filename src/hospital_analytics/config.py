"""Central configuration and business rules (single source of truth for Python, SQL and Power BI)."""
from pathlib import Path
import datetime as dt

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "reports" / "figures"
REPORT_DIR = ROOT / "reports"

# Analysis period (inclusive). Census runs through PERIOD_END; patients still admitted are counted to PERIOD_END.
PERIOD_START = dt.date(2024, 1, 1)
PERIOD_END = dt.date(2025, 12, 31)
RANDOM_SEED = 42

# ---- Business rules -------------------------------------------------------
READMISSION_WINDOW_DAYS = 30          # BR-07: emergency readmission within 30 days of discharge
LONG_STAY_DAYS = 21                   # BR-09: LOS >= 21 days = long stay ("super-stranded")
OVERCAPACITY_THRESHOLD = 0.95         # BR-10: hospital-level midnight occupancy > 95% = overcapacity day
TARGET_OCCUPANCY = 0.85               # BR-11: planning target
MIN_AGE, MAX_AGE = 0, 110             # BR-04: valid age range
DECEASED_DISPOSITION = "Deceased"

ADMISSION_TYPE_MAP = {
    "emergency": "Emergency", "emer": "Emergency", "er": "Emergency", "emergency ": "Emergency",
    "elective": "Elective", "elec": "Elective", "planned": "Elective",
    "transfer": "Transfer", "xfer": "Transfer", "trans": "Transfer",
}
GENDER_MAP = {"m": "Male", "male": "Male", "f": "Female", "female": "Female",
              "u": "Unknown", "unknown": "Unknown", "": "Unknown"}
