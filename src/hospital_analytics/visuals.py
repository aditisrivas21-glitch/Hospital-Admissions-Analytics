"""Static charts (matplotlib) for the report, notebook and presentation."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from . import config as C

BLUE, ORANGE, GRID, TEXT, MUTED, RED = "#257de0", "#f47230", "#e6e6e6", "#1f1f1f", "#6b6b6b", "#c23b3c"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#bdbdbd", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
                     "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left",
                     "text.color": TEXT, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})


def _save(fig, name):
    C.FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(C.FIG_DIR / name, dpi=150)
    plt.close(fig)


def _ref(ax, y, label, color=MUTED):
    ax.axhline(y, color=color, lw=1, ls="--")
    ax.text(0.01, y, label, va="bottom", ha="left", fontsize=8, color=color,
            transform=ax.get_yaxis_transform())


def occupancy_trend(monthly, ax=None):
    own = ax is None
    if own: fig, ax = plt.subplots(figsize=(10, 4))
    x = pd.to_datetime(monthly["year_month"])
    ax.plot(x, monthly["bed_occupancy_pct"], color=BLUE, lw=2, marker="o", ms=4)
    ax.set_ylim(70, 100); ax.set_ylabel("Bed occupancy %")
    ax.set_title("Monthly bed occupancy vs target")
    _ref(ax, C.TARGET_OCCUPANCY * 100, "85% target"); _ref(ax, C.OVERCAPACITY_THRESHOLD * 100, "95% overcapacity", RED)
    if own: _save(fig, "01_monthly_occupancy.png")


def admissions_trend(monthly, ax=None):
    own = ax is None
    if own: fig, ax = plt.subplots(figsize=(10, 4))
    x = pd.to_datetime(monthly["year_month"])
    ax.bar(x, monthly["admissions"], width=22, color=BLUE)
    ax.set_ylabel("Admissions"); ax.set_title("Monthly admissions")
    ax.grid(axis="x", visible=False)
    if own: _save(fig, "02_monthly_admissions.png")


def occupancy_by_ward(by_ward, ax=None):
    own = ax is None
    if own: fig, ax = plt.subplots(figsize=(9, 5))
    d = by_ward.sort_values("bed_occupancy_pct")
    ax.barh(d["ward_name"], d["bed_occupancy_pct"], color=BLUE, height=0.65)
    for y, v in enumerate(d["bed_occupancy_pct"]):
        ax.text(v + 0.5, y, f"{v:.1f}%", va="center", fontsize=8, color=TEXT)
    ax.axvline(C.TARGET_OCCUPANCY * 100, color=MUTED, ls="--", lw=1)
    ax.set_xlim(0, 110); ax.set_xlabel("Bed occupancy %"); ax.set_title("Bed occupancy by ward (dashed = 85% target)")
    ax.grid(axis="y", visible=False)
    if own: _save(fig, "03_occupancy_by_ward.png")


def alos_by_department(a, ax=None):
    own = ax is None
    if own: fig, ax = plt.subplots(figsize=(9, 5))
    d = a[a["is_discharged"] == 1].groupby("department")["los_days"].mean().sort_values()
    ax.barh(d.index, d.values, color=BLUE, height=0.65)
    for y, v in enumerate(d.values):
        ax.text(v + 0.1, y, f"{v:.1f}", va="center", fontsize=8)
    ax.set_xlabel("Average length of stay (days)"); ax.set_title("ALOS by department")
    ax.grid(axis="y", visible=False)
    if own: _save(fig, "04_alos_by_department.png")


def weekday_flow(a, ax=None):
    own = ax is None
    if own: fig, ax = plt.subplots(figsize=(9, 4))
    order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    adm = a["admission_date"].dt.strftime("%a").value_counts().reindex(order)
    dis = a["discharge_date"].dropna().dt.strftime("%a").value_counts().reindex(order)
    import numpy as np
    x = np.arange(7)
    ax.bar(x - 0.21, adm.values, 0.4, color=BLUE, label="Admissions")
    ax.bar(x + 0.21, dis.values, 0.4, color=ORANGE, label="Discharges")
    ax.set_xticks(x, order); ax.legend(frameon=False); ax.grid(axis="x", visible=False)
    ax.set_title("Admissions vs discharges by weekday")
    if own: _save(fig, "05_weekday_flow.png")


def readmission_by_age(a, ax=None):
    own = ax is None
    if own: fig, ax = plt.subplots(figsize=(8, 4))
    e = a[a["is_readmit_eligible_index"] == 1]
    order = ["0-17", "18-39", "40-64", "65-79", "80+"]
    d = (e.groupby("age_band")["is_readmitted_30d"].mean() * 100).reindex(order)
    ax.bar(d.index, d.values, color=BLUE, width=0.6)
    for i, v in enumerate(d.values):
        ax.text(i, v + 0.2, f"{v:.1f}%", ha="center", fontsize=8)
    ax.set_ylabel("30-day readmission %"); ax.set_title("30-day emergency readmission rate by age band")
    ax.grid(axis="x", visible=False)
    if own: _save(fig, "06_readmission_by_age.png")


def daily_occupancy(census, ax=None):
    own = ax is None
    if own: fig, ax = plt.subplots(figsize=(11, 4))
    d = census.groupby("census_date")[["occupied_beds", "bed_count"]].sum()
    r = d["occupied_beds"] / d["bed_count"] * 100
    ax.plot(r.index, r.values, color=BLUE, lw=1.2)
    ax.set_ylabel("Hospital occupancy %"); ax.set_title("Daily midnight occupancy (hospital level)")
    _ref(ax, C.OVERCAPACITY_THRESHOLD * 100, "95%", RED)
    if own: _save(fig, "07_daily_occupancy.png")


def dashboard_preview(kpi: dict, monthly, by_ward, a):
    """Python-rendered mock of the Power BI 'Executive Overview' page (not a Power BI export)."""
    fig = plt.figure(figsize=(16, 9))
    gs = fig.add_gridspec(3, 6, height_ratios=[0.55, 1.6, 1.6], hspace=0.55, wspace=0.6)
    tiles = [("Admissions", f"{kpi['total_admissions']:,}"), ("Bed occupancy", f"{kpi['bed_occupancy_pct']:.1f}%"),
             ("ALOS (days)", f"{kpi['alos_days']:.2f}"), ("30-day readmission", f"{kpi['readmission_30d_pct']:.1f}%"),
             ("Mortality", f"{kpi['mortality_pct']:.2f}%"), ("Overcapacity days", f"{kpi['overcapacity_days']}")]
    for i, (t, v) in enumerate(tiles):
        ax = fig.add_subplot(gs[0, i]); ax.axis("off")
        ax.text(0, 0.75, t, fontsize=10, color=MUTED, transform=ax.transAxes)
        ax.text(0, 0.05, v, fontsize=22, fontweight="bold", transform=ax.transAxes)
    occupancy_trend(monthly, fig.add_subplot(gs[1, :3]))
    admissions_trend(monthly, fig.add_subplot(gs[1, 3:]))
    occupancy_by_ward(by_ward, fig.add_subplot(gs[2, :3]))
    alos_by_department(a, fig.add_subplot(gs[2, 3:]))
    fig.suptitle("Hospital Admissions & Bed Occupancy — Executive Overview (Python-rendered preview of Power BI page 1)",
                 x=0.01, ha="left", fontsize=14, fontweight="bold")
    C.FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(C.FIG_DIR / "00_dashboard_preview.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def make_all(a, census, monthly, by_ward, kpi):
    occupancy_trend(monthly); admissions_trend(monthly); occupancy_by_ward(by_ward)
    alos_by_department(a); weekday_flow(a); readmission_by_age(a); daily_occupancy(census)
    dashboard_preview(kpi, monthly, by_ward, a)
