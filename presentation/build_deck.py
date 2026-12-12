"""Builds presentation/Hospital_Admissions_Analytics.pptx from reports/ outputs (python build_deck.py)."""
import json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

R = Path(__file__).resolve().parents[1] / "reports"
K = json.loads((R / "kpi_summary.json").read_text())
BLUE, INK, MUTED = RGBColor(0x25, 0x7D, 0xE0), RGBColor(0x1F, 0x1F, 0x1F), RGBColor(0x6B, 0x6B, 0x6B)
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


def slide(title, bullets=None, img=None, notes=""):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb = s.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12.1), Inches(1.0)).text_frame
    tb.word_wrap = True; tb.text = title
    tb.paragraphs[0].font.size, tb.paragraphs[0].font.bold, tb.paragraphs[0].font.color.rgb = Pt(28), True, INK
    if bullets:
        w = Inches(5.2) if img else Inches(12.1)
        t = s.shapes.add_textbox(Inches(0.6), Inches(1.6), w, Inches(5.2)).text_frame; t.word_wrap = True
        for i, b in enumerate(bullets):
            p = t.paragraphs[0] if i == 0 else t.add_paragraph()
            p.text, p.font.size, p.space_after, p.font.color.rgb = "• " + b, Pt(17), Pt(10), INK
    if img:
        left, width = (Inches(6.0), Inches(7.0)) if bullets else (Inches(2.0), Inches(9.3))
        s.shapes.add_picture(str(R / "figures" / img), left, Inches(1.6), width=width)
    s.notes_slide.notes_text_frame.text = notes
    return s


def kpi_tiles(s):
    items = [("Admissions", f"{K['total_admissions']:,}"), ("Bed occupancy", f"{K['bed_occupancy_pct']}%"), ("ALOS", f"{K['alos_days']} d"),
             ("30-day readmit", f"{K['readmission_30d_pct']}%"), ("Mortality", f"{K['mortality_pct']}%"), ("Overcapacity days", f"{K['overcapacity_days']}")]
    for i, (lab, val) in enumerate(items):
        x = Inches(0.6 + i * 2.05)
        t = s.shapes.add_textbox(x, Inches(5.3), Inches(1.95), Inches(1.4)).text_frame
        t.text = val; t.paragraphs[0].font.size, t.paragraphs[0].font.bold, t.paragraphs[0].font.color.rgb = Pt(30), True, BLUE
        p = t.add_paragraph(); p.text = lab; p.font.size, p.font.color.rgb = Pt(13), MUTED


s = slide("Hospital Admissions & Bed Occupancy Analytics",
          ["Python • Oracle SQL • Power BI  |  Jan 2024 - Dec 2025  |  12 wards, 298 beds",
           "Synthetic dataset with seeded data-quality defects - patterns are illustrative, not clinical evidence"],
          notes="Opening: scope and the caveat that data is synthetic.")
kpi_tiles(s)
slide("Business problem & approach",
      ["Questions: Are beds used efficiently? Where are capacity pinch points? Who is readmitted?",
       "Pipeline: raw CSV -> 14 documented business rules -> star schema + midnight census -> KPIs",
       "One KPI definition, three implementations: Python (source), Oracle SQL views, DAX measures",
       "Python = SQL parity automated in tests; DAX verified against an expected-values table"])
slide("Data quality: what cleaning fixed",
      ["39.6k raw admission rows -> 39.0k clean rows after rules (see reports/data_quality_report.csv)",
       "Removed: duplicate IDs, discharge-before-admit, missing ward, orphan patients",
       "Normalised: 12 admission-type spellings, mixed date formats, gender codes",
       "Nulled: negative charges, future dates of birth - every action is logged and reproducible"])
slide("Capacity: on target on average, tight at the edges",
      [f"Average occupancy {K['bed_occupancy_pct']}% vs 85% target",
       "Above target on ~50% of days; 22 days above the 95% over-capacity line",
       f"Peak day {K['peak_occupancy_pct']}% - little surge headroom",
       "Seasonal: winter months peak near 90%, July trough ~79%"], "01_monthly_occupancy.png",
      "Winter pressure is predictable - plan elective schedules and staffing around it.")
slide("Ward view: pressure is uneven", ["Medical Ward B 87.8%, Elderly Care 86.5%, Surgical A 85.9%",
       "Coronary Care 78.7% and ICU 79.7% have the most slack (critical care buffers are deliberate)",
       "Rebalancing overflow medical patients is a ward-level lever"], "03_occupancy_by_ward.png")
slide("Length of stay drives bed demand", [f"Overall ALOS {K['alos_days']} days",
       "Geriatrics 13.1 days - nearly 3x the average; Respiratory 7.2, Orthopaedics 6.5",
       "Long stays (>=21 days) are only 1.4% of discharges but disproportionate bed-days",
       "Earlier discharge planning in elderly care frees the most capacity"], "04_alos_by_department.png")
slide("Flow: weekend discharge gap", [f"Weekend discharges are {K['weekend_discharge_pct']}% of all discharges vs 28.6% of calendar days",
       "Weekend discharges are pushed to Monday, which has the highest discharge volume of the week",
       "Seven-day discharge services is the practical fix"], "05_weekday_flow.png")
slide("Readmissions", [f"30-day emergency readmission {K['readmission_30d_pct']}%",
       "Patients with 3+ emergency admissions: ~14% readmitted vs ~3% for others",
       "Target a frequent-attender follow-up programme rather than whole-population measures",
       "Note: frequent-attender effect is partly built into the synthetic data"], "06_readmission_by_age.png")
slide("Recommendations & next steps",
      ["1. Winter capacity plan: protect Nov-Mar with surge beds and staggered elective lists",
       "2. Discharge-before-noon and weekend discharge pilots, starting with Elderly Care and medical wards",
       "3. Frequent-attender case management to cut avoidable readmissions",
       "4. Operationalise: schedule the pipeline, refresh Power BI, alert when occupancy > 95%",
       "Next: connect real EHR extracts, add forecasting of daily census"])
slide("Dashboard preview (Python-rendered mock of Power BI page 1)", None, "00_dashboard_preview.png",
      "Not a Power BI export - the .pbix must be built from powerbi/ files.")
prs.save(Path(__file__).with_name("Hospital_Admissions_Analytics.pptx")); print("deck saved")
