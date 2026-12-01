"""Single source of truth for every DAX measure in the Thamesbrook hospital-flow semantic model.

Each entry: (display_folder, name, DAX expression, format_string or None, description).
Used by build_semantic_model.py (TMDL _Measures table) and exported to powerbi/Model.dax.
KPI tiles use the 'latest month in view' convention of NHS board reports: the last month inside the current date
filter, compared with the same month a year earlier (helpers lm() / py() below).
SYNTHETIC DATA - fictional trust.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C  # noqa: E402
from palette import (NHS_GREEN, NHS_RED, NHS_WARM_YELLOW, NHS_MID_GREY, NHS_BLUE, GREY_BAR, NHS_DARK_BLUE, WHITE, TEXT,  # noqa: E402
                     NHS_DARK_GREY, TINT_BLUE)

PCT1 = "0.0%"
INT = "#,0"
DEC1 = "#,0.0"
DEC2 = "#,0.00"
M = []
T1 = 'dim_department[dept_type] = "Type 1 ED"'
DISCH = "USERELATIONSHIP ( fact_spell[discharge_date], dim_date[date] )"


def m(folder, name, dax, fmt=None, desc=""):
    M.append((folder, name, dax.strip("\n"), fmt, desc))


def lm(expr):
    return f"""
VAR e = EOMONTH ( MAX ( dim_date[date] ), 0 )
VAR s = EOMONTH ( e, -1 ) + 1
RETURN CALCULATE ( {expr}, REMOVEFILTERS ( dim_date ), dim_date[date] >= s, dim_date[date] <= e )"""


def py(expr):
    return f"""
VAR e = EOMONTH ( MAX ( dim_date[date] ), -12 )
VAR s = EOMONTH ( e, -1 ) + 1
RETURN CALCULATE ( {expr}, REMOVEFILTERS ( dim_date ), dim_date[date] >= s, dim_date[date] <= e )"""


def kpi(folder, name, base, fmt, kind, higher_is_better, unit=""):
    """Latest-month KPI + same month last year + delta label (arrow, pts/%/units) + RAG-free better/worse colour."""
    m(folder, f"{name} (LM)", lm(f"[{base}]"), fmt, f"{base} in the latest month in view")
    m(folder, f"{name} (PY)", py(f"[{base}]"), fmt, f"{base} in the same month a year earlier")
    if kind == "pts":
        dlt, dfmt, suf = f"( [{name} (LM)] - [{name} (PY)] ) * 100", "0.0", " pts"
    elif kind == "pct":
        dlt, dfmt, suf = f"DIVIDE ( [{name} (LM)] - [{name} (PY)], [{name} (PY)] )", "0.0%", ""
    else:
        dlt, dfmt, suf = f"[{name} (LM)] - [{name} (PY)]", "#,0.0", unit
    m(folder, f"{name} Delta", f"IF ( ISBLANK ( [{name} (PY)] ) || ISBLANK ( [{name} (LM)] ), BLANK (), {dlt} )", None)
    good = ">= 0" if higher_is_better else "<= 0"
    m(folder, f"{name} Delta Label", f"""
VAR x = [{name} Delta]
RETURN IF ( ISBLANK ( x ), "no comparison", IF ( x >= 0, "\u25b2 ", "\u25bc " ) & FORMAT ( ABS ( x ), "{dfmt}" ) & "{suf} vs " & [PY Month Label] )""")
    m(folder, f"{name} Delta Colour", f"""
VAR x = [{name} Delta]
RETURN IF ( ISBLANK ( x ), "{NHS_MID_GREY}", IF ( x {good}, "{NHS_GREEN}", "{NHS_RED}" ) )""")


# ---------------------------------------------------------------- 0 Context
F = "0 Context"
m(F, "Latest Month Label", 'FORMAT ( EOMONTH ( MAX ( dim_date[date] ), 0 ), "mmm yyyy" )', None, "Last month inside the date filter")
m(F, "PY Month Label", 'FORMAT ( EOMONTH ( MAX ( dim_date[date] ), -12 ), "mmm yy" )')
m(F, "Days in View", "COUNTROWS ( dim_date )", INT)
m(F, "Months in View", "DISTINCTCOUNT ( dim_date[month_start] )", INT)
m(F, "Data As At", '"Data to " & FORMAT ( MAX ( dim_date[date] ), "d mmm yyyy" ) & "  |  latest month " & [Latest Month Label]')
m(F, "Banner Context", '"Kennet & Downs ICB  |  3 sites  |  " & FORMAT ( MIN ( dim_date[date] ), "mmm yyyy" ) & " to " & FORMAT ( MAX ( dim_date[date] ), "mmm yyyy" )')

# ---------------------------------------------------------------- 1 A&E performance
F = "1 A&E performance"
m(F, "Attendances", "COUNTROWS ( fact_ed_attendance )", INT, "ECDS attendances (all types)")
m(F, "Attendance Days", "DISTINCTCOUNT ( fact_ed_attendance[arrival_date] )", INT)
m(F, "Attendances per Day", "DIVIDE ( [Attendances], [Attendance Days] )", INT)
m(F, "Timed Attendances", "SUM ( fact_ed_attendance[time_valid] )", INT, "Attendances with a valid departure time")
m(F, "Within 4 Hours", "SUM ( fact_ed_attendance[within_4h] )", INT)
m(F, "Over 4 Hours", "[Timed Attendances] - [Within 4 Hours]", INT)
m(F, "4-Hour %", "DIVIDE ( [Within 4 Hours], [Timed Attendances] )", PCT1,
  "Admitted, transferred or discharged within 4 hours of arrival (all types unless filtered)")
m(F, "4-Hour % Type 1", f"CALCULATE ( [4-Hour %], {T1} )", PCT1)
m(F, "4-Hour % Type 3", 'CALCULATE ( [4-Hour %], dim_department[dept_type] = "Type 3 UTC" )', PCT1)
m(F, "12-Hour Waits", "SUM ( fact_ed_attendance[over_12h] )", INT, "More than 12 hours from arrival to departure")
m(F, "12-Hour Waits Type 1", f"CALCULATE ( [12-Hour Waits], {T1} )", INT)
m(F, "12-Hour % Type 1", f"CALCULATE ( DIVIDE ( [12-Hour Waits], [Timed Attendances] ), {T1} )", PCT1,
  "Share of Type 1 attendances spending more than 12 hours in the department (ECDS definition)")
m(F, "DTA 12-Hour Waits", "SUM ( fact_ed_attendance[dta_over_12h] )", INT, "Decision to admit to admission over 12 hours ('trolley waits')")
m(F, "Admitted 4-Hour % Type 1", f'CALCULATE ( [4-Hour %], {T1}, fact_ed_attendance[disposition] = "Admitted" )', PCT1)
m(F, "Non-admitted 4-Hour % Type 1", f'CALCULATE ( [4-Hour %], {T1}, fact_ed_attendance[disposition] <> "Admitted" )', PCT1)
m(F, "Admission Rate Type 1", f'CALCULATE ( DIVIDE ( CALCULATE ( [Attendances], fact_ed_attendance[disposition] = "Admitted" ), [Attendances] ), {T1} )', PCT1)
m(F, "Left Before Treatment % Type 1", f'CALCULATE ( DIVIDE ( CALCULATE ( [Attendances], fact_ed_attendance[disposition] = "Left before treatment" ), [Attendances] ), {T1} )', PCT1)
m(F, "Mean Hours in Department", "DIVIDE ( AVERAGE ( fact_ed_attendance[minutes_in_dept] ), 60 )", DEC1)
m(F, "Median Hours in Department", "DIVIDE ( MEDIAN ( fact_ed_attendance[minutes_in_dept] ), 60 )", DEC1)
m(F, "Type 1 Attendances per Day", f"CALCULATE ( [Attendances per Day], {T1} )", INT)
m(F, "4-Hour Trajectory", "AVERAGE ( ref_trajectory[four_hour_trajectory] )", PCT1, "Local plan: 78% by Mar-26, 82% by Mar-27")
m(F, "Constitutional Standard", "0.95", PCT1)
m(F, "4-Hour Gap to Trajectory (pts)", "( [4-Hour %] - [4-Hour Trajectory] ) * 100", "+0.0;-0.0")
m(F, "Attendances per 1,000 (annualised)", """
DIVIDE ( [Attendances], SUM ( dim_neighbourhood[population] ) ) * 1000 * DIVIDE ( 12, [Months in View] )""", DEC1,
  "Attendances per 1,000 residents per year (neighbourhood map)")
m(F, "Neighbourhood Latitude", "IF ( [Attendances] > 0, AVERAGE ( dim_neighbourhood[latitude] ) )", "0.0000")
m(F, "Neighbourhood Longitude", "IF ( [Attendances] > 0, AVERAGE ( dim_neighbourhood[longitude] ) )", "0.0000")
m(F, "Worst Site Bar Colour", f"""
VAR t = [4-Hour %]
VAR worst = MINX ( ALLSELECTED ( dim_site[site_short] ), [4-Hour %] )
RETURN IF ( t = worst, "{NHS_BLUE}", "{GREY_BAR}" )""", None, "Highlight the lowest-performing site in NHS Blue, others grey")
m(F, "Hour Bar Colour", f"""
VAR t = [4-Hour %]
VAR lo = MINX ( ALLSELECTED ( fact_ed_attendance[arrival_hour] ), [4-Hour %] )
RETURN IF ( t <= lo + 0.03, "{NHS_BLUE}", "{GREY_BAR}" )""", None, "Highlight the worst arrival hours (within 3 pts of the minimum)")
for nm, base, fmt, kind, hib in (("4h All", "4-Hour %", PCT1, "pts", True), ("4h T1", "4-Hour % Type 1", PCT1, "pts", True),
                                 ("12h T1", "12-Hour % Type 1", PCT1, "pts", False), ("Att per Day", "Attendances per Day", INT, "pct", True),
                                 ("Admitted 4h", "Admitted 4-Hour % Type 1", PCT1, "pts", True),
                                 ("Non-admitted 4h", "Non-admitted 4-Hour % Type 1", PCT1, "pts", True),
                                 ("12h Waits", "12-Hour Waits Type 1", INT, "pct", False), ("LWBS", "Left Before Treatment % Type 1", PCT1, "pts", False)):
    kpi(F, nm, base, fmt, kind, hib)

# ---------------------------------------------------------------- 2 Ambulance handovers
F = "2 Ambulance handovers"
AMB = 'fact_ed_attendance[handover_valid] = 1'
m(F, "Ambulance Arrivals", f'CALCULATE ( [Attendances], fact_ed_attendance[arrival_mode] = "Ambulance", {T1} )', INT)
m(F, "Ambulance Arrivals per Day", "DIVIDE ( [Ambulance Arrivals], [Attendance Days] )", INT)
m(F, "Handovers Recorded", "SUM ( fact_ed_attendance[handover_valid] )", INT)
m(F, "Mean Handover (min)", "AVERAGE ( fact_ed_attendance[handover_min] )", DEC1, "Arrival at hospital to clinical handover (HAS)")
m(F, "P90 Handover (min)", f"PERCENTILEX.INC ( FILTER ( fact_ed_attendance, {AMB} ), fact_ed_attendance[handover_min], 0.9 )", DEC1)
m(F, "Handovers within 15 min %", f"DIVIDE ( CALCULATE ( [Handovers Recorded], fact_ed_attendance[handover_min] <= 15 ), [Handovers Recorded] )", PCT1)
m(F, "Handovers over 30 min", "CALCULATE ( [Handovers Recorded], fact_ed_attendance[handover_min] > 30 )", INT)
m(F, "Handovers over 45 min", "CALCULATE ( [Handovers Recorded], fact_ed_attendance[handover_min] > 45 )", INT)
m(F, "Handovers over 60 min", "CALCULATE ( [Handovers Recorded], fact_ed_attendance[handover_min] > 60 )", INT)
m(F, "Handovers over 45 min %", "DIVIDE ( [Handovers over 45 min], [Handovers Recorded] )", PCT1)
m(F, "Handovers over 60 min %", "DIVIDE ( [Handovers over 60 min], [Handovers Recorded] )", PCT1)
m(F, "Handover Hours Lost", "DIVIDE ( SUM ( fact_ed_attendance[handover_lost_min] ), 60 )", INT, "Minutes beyond the 15-minute standard, in hours")
m(F, "Handover Hours Lost per Day", "DIVIDE ( [Handover Hours Lost], [Attendance Days] )", DEC1)
m(F, "Handover Share", "DIVIDE ( [Handovers Recorded], CALCULATE ( [Handovers Recorded], ALLSELECTED ( dim_handover_band ) ) )", PCT1)
m(F, "Handover Standard (15 min)", "15", INT)
m(F, "Handover Maximum (45 min)", "45", INT)
for nm, base, fmt, kind, hib, unit in (("Amb per Day", "Ambulance Arrivals per Day", INT, "pct", True, ""),
                                       ("Mean Handover", "Mean Handover (min)", DEC1, "abs", False, " min"),
                                       ("Within 15", "Handovers within 15 min %", PCT1, "pts", True, ""),
                                       ("Over 45 %", "Handovers over 45 min %", PCT1, "pts", False, ""),
                                       ("Over 60", "Handovers over 60 min", INT, "pct", False, ""),
                                       ("Hours Lost", "Handover Hours Lost", INT, "pct", False, "")):
    kpi(F, nm, base, fmt, kind, hib, unit)

# ---------------------------------------------------------------- 3 Beds & occupancy
F = "3 Beds & occupancy"
m(F, "Bed Days Available", "SUM ( fact_beds_daily[available_beds] )", INT)
m(F, "Bed Days Occupied", "SUM ( fact_beds_daily[occupied_beds] )", INT)
m(F, "Sitrep Days", "DISTINCTCOUNT ( fact_beds_daily[date] )", INT)
m(F, "G&A Occupancy %", "DIVIDE ( [Bed Days Occupied], [Bed Days Available] )", PCT1, "8am G&A beds occupied / available (core + escalation)")
m(F, "Beds Available (avg)", "DIVIDE ( [Bed Days Available], [Sitrep Days] )", INT)
m(F, "Beds Occupied (avg)", "DIVIDE ( [Bed Days Occupied], [Sitrep Days] )", INT)
m(F, "Escalation Beds (avg)", "DIVIDE ( SUM ( fact_beds_daily[escalation_beds] ), [Sitrep Days] )", DEC1)
m(F, "Long Stay 21+ (avg)", "DIVIDE ( SUM ( fact_beds_daily[los_21plus_patients] ), [Sitrep Days] )", INT, "Patients in hospital 21+ days ('super-stranded')")
m(F, "Long Stay 7+ (avg)", "DIVIDE ( SUM ( fact_beds_daily[los_7plus_patients] ), [Sitrep Days] )", INT)
m(F, "Electives Cancelled (bed pressure)", "SUM ( fact_beds_daily[electives_cancelled] )", INT, "Planned inpatient admissions stood down for beds")
m(F, "Occupancy Target", f"{C.TARGETS['occupancy']}", PCT1)
m(F, "Specialty Occupancy %", "DIVIDE ( SUM ( fact_beds_specialty_daily[occupied_beds] ), SUM ( fact_beds_specialty_daily[ward_beds] ) )", PCT1,
  "Occupied / ward bed base; above 100% = patients outlying on other wards")
m(F, "Specialty Beds Occupied (avg)", "DIVIDE ( SUM ( fact_beds_specialty_daily[occupied_beds] ), DISTINCTCOUNT ( fact_beds_specialty_daily[date] ) )", INT)
m(F, "Specialty Bar Colour", f"""
VAR o = [Specialty Occupancy %]
RETURN IF ( o > 1, "{NHS_RED}", IF ( o > {C.TARGETS['occupancy']}, "{NHS_BLUE}", "{GREY_BAR}" ) )""", None,
  "Red = over 100% (outlying), NHS Blue = above 92%, grey = at or below 92%")
m(F, "Admissions", "COUNTROWS ( fact_spell )", INT, "Spells by admission date")
m(F, "Emergency Admissions", 'CALCULATE ( [Admissions], fact_spell[admission_method] <> "Elective" )', INT)
m(F, "Emergency Admissions per Day", "DIVIDE ( [Emergency Admissions], [Days in View] )", INT)
for nm, base, fmt, kind, hib, unit in (("Beds Avail", "Beds Available (avg)", INT, "pct", True, ""),
                                       ("Occupancy", "G&A Occupancy %", PCT1, "pts", False, ""),
                                       ("Escalation", "Escalation Beds (avg)", DEC1, "abs", False, " beds"),
                                       ("Long Stay", "Long Stay 21+ (avg)", INT, "pct", False, ""),
                                       ("NEL per Day", "Emergency Admissions per Day", INT, "pct", False, ""),
                                       ("Cancelled", "Electives Cancelled (bed pressure)", INT, "abs", False, "")):
    kpi(F, nm, base, fmt, kind, hib, unit)

# ---------------------------------------------------------------- 4 Discharge & LOS
F = "4 Discharge & LOS"
m(F, "NCTR Patients (avg)", "DIVIDE ( SUM ( fact_beds_daily[nctr_patients] ), [Sitrep Days] )", INT,
  "Patients with no criteria to reside still in a G&A bed at the 8am board round")
m(F, "NCTR Share of Beds %", "DIVIDE ( SUM ( fact_beds_daily[nctr_patients] ), [Bed Days Occupied] )", PCT1)
m(F, "Specialty NCTR (avg)", "DIVIDE ( SUM ( fact_beds_specialty_daily[nctr_patients] ), DISTINCTCOUNT ( fact_beds_specialty_daily[date] ) )", DEC1)
m(F, "NCTR Target Share", f"{C.TARGETS['nctr_share_local']}", PCT1)
m(F, "Discharges", f"CALCULATE ( COUNTROWS ( fact_spell ), {DISCH}, fact_spell[is_discharged] = 1 )", INT, "Spells by discharge date")
m(F, "Overnight Discharges", f"CALCULATE ( [Discharges], fact_spell[los_days] > 0 )", INT)
m(F, "Discharges per Day", "DIVIDE ( [Discharges], [Days in View] )", INT)
m(F, "Discharges Before Noon %", f"CALCULATE ( DIVIDE ( SUM ( fact_spell[discharged_before_noon] ), COUNTROWS ( fact_spell ) ), {DISCH}, "
  "fact_spell[is_discharged] = 1, fact_spell[los_days] > 0 )", PCT1, "Overnight-stay discharges leaving before 12:00")
m(F, "Weekend Discharge Ratio", """
VAR we = DIVIDE ( CALCULATE ( [Overnight Discharges], dim_date[is_weekend] = 1 ), CALCULATE ( [Days in View], dim_date[is_weekend] = 1 ) )
VAR wd = DIVIDE ( CALCULATE ( [Overnight Discharges], dim_date[is_weekend] = 0 ), CALCULATE ( [Days in View], dim_date[is_weekend] = 0 ) )
RETURN DIVIDE ( we, wd )""", PCT1, "Weekend daily discharges as a share of weekday daily discharges")
m(F, "Delay Bed Days", f"CALCULATE ( SUM ( fact_spell[delay_days] ), {DISCH}, fact_spell[is_discharged] = 1 )", INT,
  "Days between the discharge-ready date and discharge")
m(F, "Delayed Discharges", f"CALCULATE ( SUM ( fact_spell[is_delayed] ), {DISCH}, fact_spell[is_discharged] = 1, fact_spell[drd_recorded] = 1 )", INT)
m(F, "Delayed Discharge %", f"DIVIDE ( [Delayed Discharges], CALCULATE ( [Discharges], fact_spell[drd_recorded] = 1, fact_spell[los_days] > 0 ) )", PCT1)
m(F, "Mean Delay (delayed patients)", "DIVIDE ( [Delay Bed Days], [Delayed Discharges] )", DEC1)
m(F, "NEL Mean LOS (days)", f'CALCULATE ( AVERAGE ( fact_spell[los_days] ), {DISCH}, fact_spell[is_discharged] = 1, fact_spell[admission_method] <> "Elective" )',
  DEC2, "Emergency spells, by discharge date (includes zero-day stays)")
m(F, "NEL Mean LOS excl. Zero-Day", f'CALCULATE ( AVERAGE ( fact_spell[los_days] ), {DISCH}, fact_spell[is_discharged] = 1, '
  'fact_spell[admission_method] <> "Elective", fact_spell[los_days] > 0 )', DEC2)
m(F, "DRD Completeness %", f'CALCULATE ( AVERAGE ( fact_spell[drd_recorded] ), {DISCH}, fact_spell[is_discharged] = 1, '
  'fact_spell[discharge_pathway] <> "Died in hospital" )', PCT1, "Discharges with a discharge-ready date recorded")
m(F, "Readmitted within 30 Days %", 'CALCULATE ( AVERAGE ( fact_spell[readmitted_30d] ), fact_spell[admission_method] <> "Elective" )', PCT1)
m(F, "Before Noon Target", f"{C.TARGETS['before_noon_local']}", PCT1)
m(F, "LOS Bar Colour", f"""
VAR t = [NEL Mean LOS (days)]
VAR mx = MAXX ( ALLSELECTED ( dim_specialty[specialty_short] ), [NEL Mean LOS (days)] )
RETURN IF ( t = mx, "{NHS_BLUE}", "{GREY_BAR}" )""")
for nm, base, fmt, kind, hib, unit in (("NCTR", "NCTR Patients (avg)", INT, "pct", False, ""),
                                       ("NCTR Share", "NCTR Share of Beds %", PCT1, "pts", False, ""),
                                       ("Delay Days", "Delay Bed Days", INT, "pct", False, ""),
                                       ("Before Noon", "Discharges Before Noon %", PCT1, "pts", True, ""),
                                       ("Weekend Ratio", "Weekend Discharge Ratio", PCT1, "pts", True, ""),
                                       ("NEL LOS", "NEL Mean LOS (days)", DEC2, "abs", False, " days")):
    kpi(F, nm, base, fmt, kind, hib, unit)

# ---------------------------------------------------------------- 5 RTT headline
F = "5 RTT & what-if"
m(F, "RTT Latest Month", "CALCULATE ( MAX ( fact_rtt_monthly[month_start] ) )", "mmm yyyy")
m(F, "RTT Waiting List", "VAR mth = [RTT Latest Month] RETURN CALCULATE ( SUM ( fact_rtt_monthly[incomplete_pathways] ), fact_rtt_monthly[month_start] = mth )",
  INT, "Incomplete RTT pathways at the end of the latest month in view")
m(F, "RTT Within 18 Weeks %", """
VAR mth = [RTT Latest Month]
RETURN DIVIDE ( CALCULATE ( SUM ( fact_rtt_monthly[within_18_weeks] ), fact_rtt_monthly[month_start] = mth ),
                CALCULATE ( SUM ( fact_rtt_monthly[incomplete_pathways] ), fact_rtt_monthly[month_start] = mth ) )""", PCT1)
m(F, "RTT Over 52 Weeks", "VAR mth = [RTT Latest Month] RETURN CALCULATE ( SUM ( fact_rtt_monthly[over_52_weeks] ), fact_rtt_monthly[month_start] = mth )", INT)
m(F, "RTT Over 65 Weeks", "VAR mth = [RTT Latest Month] RETURN CALCULATE ( SUM ( fact_rtt_monthly[over_65_weeks] ), fact_rtt_monthly[month_start] = mth )", INT)
m(F, "RTT 18 Week Target", f"{C.TARGETS['rtt_18w_fy2627_trust']}", PCT1)
for nm, base, fmt, kind, hib in (("RTT List", "RTT Waiting List", INT, "pct", False), ("RTT 18w", "RTT Within 18 Weeks %", PCT1, "pts", True),
                                 ("RTT 52w", "RTT Over 52 Weeks", INT, "pct", False)):
    kpi(F, nm, base, fmt, kind, hib)
m(F, "RTT 18w Bar Colour", f"""
VAR t = [RTT Within 18 Weeks %]
VAR lo = MINX ( ALLSELECTED ( fact_rtt_monthly[treatment_function] ), [RTT Within 18 Weeks %] )
RETURN IF ( t = lo, "{NHS_BLUE}", "{GREY_BAR}" )""")

# what-if (Power BI slicer on 'Beds Released'; Tableau uses fixed 0 / 40 / 80 / 120 scenarios)
m(F, "Beds Released Value", "SELECTEDVALUE ( 'Beds Released'[Beds Released], 40 )", INT,
  "What-if: NCTR patients discharged on time (beds released across the trust)")
WI = "fact_whatif[beds_released] = k"
m(F, "WI 4-Hour % Type 1 (scenario)", f"VAR k = [Beds Released Value] RETURN DIVIDE ( CALCULATE ( SUM ( fact_whatif[t1_within_pred] ), {WI} ), "
  f"CALCULATE ( SUM ( fact_whatif[t1_valid] ), {WI} ) )", PCT1)
m(F, "WI 4-Hour % Type 1 (actual)", "DIVIDE ( CALCULATE ( SUM ( fact_whatif[t1_within_actual] ), fact_whatif[beds_released] = 0 ), "
  "CALCULATE ( SUM ( fact_whatif[t1_valid] ), fact_whatif[beds_released] = 0 ) )", PCT1)
m(F, "WI 4-Hour % All (scenario)", f"""
VAR k = [Beds Released Value]
RETURN DIVIDE ( CALCULATE ( SUM ( fact_whatif[t1_within_pred] ) + SUM ( fact_whatif[t3w] ), {WI} ),
                CALCULATE ( SUM ( fact_whatif[t1_valid] ) + SUM ( fact_whatif[t3n] ), {WI} ) )""", PCT1)
m(F, "WI 4-Hour % All (actual)", """
DIVIDE ( CALCULATE ( SUM ( fact_whatif[t1_within_actual] ) + SUM ( fact_whatif[t3w] ), fact_whatif[beds_released] = 0 ),
         CALCULATE ( SUM ( fact_whatif[t1_valid] ) + SUM ( fact_whatif[t3n] ), fact_whatif[beds_released] = 0 ) )""", PCT1)
m(F, "WI Occupancy (scenario)", f"VAR k = [Beds Released Value] RETURN DIVIDE ( CALCULATE ( SUM ( fact_whatif[occupied_bed_days_pred] ), {WI} ), "
  f"CALCULATE ( SUM ( fact_whatif[available_bed_days] ), {WI} ) )", PCT1)
m(F, "WI Occupancy (actual)", "DIVIDE ( CALCULATE ( SUM ( fact_whatif[occupied_bed_days] ), fact_whatif[beds_released] = 0 ), "
  "CALCULATE ( SUM ( fact_whatif[available_bed_days] ), fact_whatif[beds_released] = 0 ) )", PCT1)
m(F, "WI 12-Hour % Type 1 (scenario)", f"VAR k = [Beds Released Value] RETURN DIVIDE ( CALCULATE ( SUM ( fact_whatif[t1_over12_pred] ), {WI} ), "
  f"CALCULATE ( SUM ( fact_whatif[t1_valid] ), {WI} ) )", PCT1)
m(F, "WI 12-Hour % Type 1 (actual)", "DIVIDE ( CALCULATE ( SUM ( fact_whatif[t1_over12_actual] ), fact_whatif[beds_released] = 0 ), "
  "CALCULATE ( SUM ( fact_whatif[t1_valid] ), fact_whatif[beds_released] = 0 ) )", PCT1)
m(F, "WI Handover Hours Lost (scenario)", f"VAR k = [Beds Released Value] RETURN CALCULATE ( SUM ( fact_whatif[handover_lost_hours_pred] ), {WI} )", INT)
m(F, "WI Handover Hours Lost (actual)", "CALCULATE ( SUM ( fact_whatif[handover_lost_hours_actual] ), fact_whatif[beds_released] = 0 )", INT)
for nm, a_, s_, kind in (("WI 4h All", "WI 4-Hour % All (actual)", "WI 4-Hour % All (scenario)", "pts"),
                         ("WI Occupancy", "WI Occupancy (actual)", "WI Occupancy (scenario)", "pts"),
                         ("WI 12h", "WI 12-Hour % Type 1 (actual)", "WI 12-Hour % Type 1 (scenario)", "pts"),
                         ("WI Hours Lost", "WI Handover Hours Lost (actual)", "WI Handover Hours Lost (scenario)", "pct")):
    d = f"( [{s_}] - [{a_}] ) * 100" if kind == "pts" else f"DIVIDE ( [{s_}] - [{a_}], [{a_}] )"
    fm = "0.0" if kind == "pts" else "0%"
    suf = " pts" if kind == "pts" else ""
    m(F, f"{nm} Change Label", f"""
VAR x = {d}
RETURN IF ( ISBLANK ( x ), BLANK (), IF ( x >= 0, "\u25b2 ", "\u25bc " ) & FORMAT ( ABS ( x ), "{fm}" ) & "{suf} vs actual at " & [Beds Released Value] & " beds" )""")
    good = ">=" if nm == "WI 4h All" else "<="
    m(F, f"{nm} Change Colour", f'IF ( {d} {good} 0, "{NHS_GREEN}", "{NHS_RED}" )')
m(F, "WI Gap to 82% (pts)", "( [WI 4-Hour % All (scenario)] - 0.82 ) * 100", "+0.0;-0.0")

# ---------------------------------------------------------------- 6 Scorecard (rows of ref_targets)
F = "6 Scorecard"
m(F, "Scorecard Actual Value", """
SWITCH ( SELECTEDVALUE ( ref_targets[kpi_order] ),
    1, [4h All (LM)], 2, [4h T1 (LM)], 3, [12h T1 (LM)], 4, [Mean Handover (LM)], 5, [Over 45 % (LM)],
    6, [Occupancy (LM)], 7, [NCTR Share (LM)], 8, [Before Noon (LM)], 9, [RTT 18w (LM)] )""", None)
m(F, "Scorecard Actual", """
VAR k = SELECTEDVALUE ( ref_targets[kpi_order] )
VAR x = [Scorecard Actual Value]
RETURN IF ( ISBLANK ( x ), BLANK (), IF ( k = 4, FORMAT ( x, "0.0" ) & " min", FORMAT ( x, "0.0%" ) ) )""")
m(F, "Scorecard Target", """
VAR k = SELECTEDVALUE ( ref_targets[kpi_order] )
VAR t = SELECTEDVALUE ( ref_targets[target] )
RETURN IF ( k = 4, FORMAT ( t, "0" ) & " min", IF ( k = 5, "0%", FORMAT ( t, "0%" ) ) )""")
m(F, "Scorecard Gap", """
VAR k = SELECTEDVALUE ( ref_targets[kpi_order] )
VAR x = [Scorecard Actual Value]
VAR t = SELECTEDVALUE ( ref_targets[target] )
VAR hib = SELECTEDVALUE ( ref_targets[polarity] ) = "Higher"
VAR g = IF ( hib, x - t, t - x )
RETURN IF ( ISBLANK ( x ), BLANK (), IF ( k = 4, g, g * 100 ) )""", "+0.0;-0.0", "Better (+) or worse (-) than target, pts (minutes for handover)")
m(F, "Scorecard Status", """
VAR k = SELECTEDVALUE ( ref_targets[kpi_order] )
VAR g = [Scorecard Gap]
VAR tol = IF ( k = 4, 10, 3 )
RETURN IF ( ISBLANK ( g ), BLANK (), IF ( g >= 0, "On target", IF ( g >= -tol, "Close", "Off target" ) ) )""")
m(F, "Scorecard Colour", f"""
SWITCH ( [Scorecard Status], "On target", "{NHS_GREEN}", "Close", "{NHS_WARM_YELLOW}", "Off target", "{NHS_RED}", "{WHITE}" )""")
m(F, "Scorecard Font Colour", f'IF ( [Scorecard Status] = "Close", "{TEXT}", "{WHITE}" )')

# ---------------------------------------------------------------- 7 Highlight colours & what-if curve (report formatting helpers)
F = "7 Formatting"
m(F, "Latest Month Colour", f"""
VAR mth = MAX ( dim_date[month_start] )
VAR lm = CALCULATE ( MAX ( dim_date[month_start] ), ALLSELECTED ( dim_date ) )
RETURN IF ( mth = lm, "{NHS_BLUE}", "{GREY_BAR}" )""", None, "Latest month in view NHS Blue, other months grey")
m(F, "Handover Hour Colour", f"""
VAR t = [Mean Handover (min)]
VAR hi = MAXX ( ALLSELECTED ( fact_ed_attendance[arrival_hour] ), [Mean Handover (min)] )
RETURN IF ( t >= hi - 3, "{NHS_BLUE}", "{GREY_BAR}" )""", None, "Worst arrival hours (within 3 minutes of the maximum)")
m(F, "Weekend Colour", f'IF ( MIN ( dim_date[is_weekend] ) = 1, "{NHS_BLUE}", "{GREY_BAR}" )')
m(F, "Pathway Colour", f"""
VAR t = [Mean Delay (delayed patients)]
VAR hi = MAXX ( ALLSELECTED ( fact_spell[discharge_pathway] ), [Mean Delay (delayed patients)] )
RETURN IF ( t = hi, "{NHS_BLUE}", "{GREY_BAR}" )""")
m(F, "Time Band Colour", f"""
VAR b = MIN ( dim_time_band[time_band_id] )
RETURN IF ( b <= 4, "{NHS_BLUE}", IF ( b >= 8, "{NHS_RED}", "{GREY_BAR}" ) )""", None, "Within 4 h NHS Blue, 12 h+ red (breach), between grey")
m(F, "Handover Band Colour", f"""
VAR b = MIN ( dim_handover_band[handover_band_id] )
RETURN IF ( b = 1, "{NHS_BLUE}", IF ( b >= 4, "{NHS_RED}", "{GREY_BAR}" ) )""", None, "Within 15 min NHS Blue, over 45 min red (breach)")
m(F, "Time Band Share", "DIVIDE ( [Timed Attendances], CALCULATE ( [Timed Attendances], ALLSELECTED ( dim_time_band ) ) )", PCT1)
WC = "fact_whatif"
m(F, "WI Curve 4-Hour %", f"DIVIDE ( SUM ( {WC}[t1_within_pred] ) + SUM ( {WC}[t3w] ), SUM ( {WC}[t1_valid] ) + SUM ( {WC}[t3n] ) )", PCT1,
  "Modelled 4-hour % (all types) at each beds-released scenario")
m(F, "WI Curve Type 1 %", f"DIVIDE ( SUM ( {WC}[t1_within_pred] ), SUM ( {WC}[t1_valid] ) )", PCT1)
m(F, "WI Curve 12-Hour %", f"DIVIDE ( SUM ( {WC}[t1_over12_pred] ), SUM ( {WC}[t1_valid] ) )", PCT1)
m(F, "WI Curve Occupancy", f"DIVIDE ( SUM ( {WC}[occupied_bed_days_pred] ), SUM ( {WC}[available_bed_days] ) )", PCT1)
m(F, "WI Curve Hours Lost", f"SUM ( {WC}[handover_lost_hours_pred] )", INT)
m(F, "WI Curve Colour", f"""
VAR k = MAX ( {WC}[beds_released] )
RETURN IF ( k = [Beds Released Value], "{NHS_BLUE}", IF ( k = 0, "{NHS_DARK_GREY}", "{GREY_BAR}" ) )""", None,
  "Selected scenario NHS Blue, actual (0 beds) dark grey, other scenarios grey")
m(F, "WI Row Colour", f'IF ( MAX ( {WC}[beds_released] ) = [Beds Released Value], "{TINT_BLUE}", "{WHITE}" )')
m(F, "Scorecard Gap Colour", f'IF ( [Scorecard Gap] >= 0, "{NHS_GREEN}", "{NHS_RED}" )')
m(F, "Hour T1 Colour", f"""
VAR t = [4-Hour % Type 1]
VAR lo = MINX ( ALLSELECTED ( fact_ed_attendance[arrival_hour] ), [4-Hour % Type 1] )
RETURN IF ( t <= lo + 0.03, "{NHS_BLUE}", "{GREY_BAR}" )""", None, "Worst arrival hours for Type 1 4-hour (within 3 pts of the minimum)")
m(F, "Time Band Share Type 1", f"CALCULATE ( [Time Band Share], {T1} )", PCT1)
m(F, "Hub Period Colour", f'IF ( MIN ( dim_date[month_start] ) >= DATE ( 2025, 10, 1 ), "{NHS_BLUE}", "{GREY_BAR}" )', None,
  "Months after the Transfer of Care Hub went live (Oct-25) in NHS Blue")
