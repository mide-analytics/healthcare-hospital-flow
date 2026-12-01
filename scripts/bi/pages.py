"""Shared page catalogue for both tools: page names, banner text, KPI tiles, card titles/positions and narratives.

design.py draws the backgrounds from this, build_report.py (Power BI) and build_tableau.py (Tableau) place the live visuals
on top using the same rectangles, so the two dashboards read the same.  Card grid = 12 columns x 2 rows.
SYNTHETIC DATA - Thamesbrook University Hospitals NHS FT is fictional.
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
F = json.load(open(os.path.join(ROOT, "reports", "findings.json")))
Y = F["fy"]


def pc(x, d=1):
    return f"{x * 100:.{d}f}%"


TRUST = "Thamesbrook University Hospitals NHS Foundation Trust"
EYEBROW = "THAMESBROOK UNIVERSITY HOSPITALS NHS FOUNDATION TRUST  \u00b7  URGENT & EMERGENCY CARE"
FOOTER = ("Synthetic data calibrated to NHS England published statistics (A&E, ambulance handover, G&A beds, discharge sitrep, RTT). "
          "Thamesbrook UH NHS FT, Kennet & Downs ICB and Downland Ambulance Service are fictional.")

# key, nav label, icon, banner title, banner subtitle
PAGES = [
    ("overview", "Overview", "home", "Trust overview",
     "Urgent and emergency care flow across Thamesbrook General, Lindenford and Fernmoor  \u00b7  latest month vs same month last year"),
    ("ae", "A&E", "hospital", "A&E performance",
     "4-hour and 12-hour performance by site, department and hour of arrival (ECDS)"),
    ("handover", "Handovers", "ambulance", "Ambulance handovers",
     "Arrival-to-handover times for Downland Ambulance Service conveyances to the two Type 1 EDs"),
    ("beds", "Beds", "bed", "Beds & occupancy",
     "General & acute bed base, 8am occupancy and emergency demand (daily sitrep)"),
    ("discharge", "Discharge", "discharge", "Discharge & length of stay",
     "No criteria to reside, discharge timing and length of stay  \u00b7  Transfer of Care Hub live October 2025"),
    ("whatif", "What-if", "sliders", "What-if & planned care",
     "Scenario: discharge NCTR patients on time and release beds  \u00b7  referral to treatment (RTT) headline"),
]
PAGE_NAMES = {"overview": "Overview", "ae": "A&E Performance", "handover": "Ambulance Handovers", "beds": "Beds & Occupancy",
              "discharge": "Discharge & Length of Stay", "whatif": "What-if & Planned Care"}

# KPI tiles: key, label (upper-case pill), icon, footnote
TILES = {
    "overview": [("ov_4h", "4-HOUR \u00b7 ALL TYPES", "clock", "Target 78% Mar-26 \u00b7 82% Mar-27"),
                 ("ov_12h", "12-HOUR WAITS \u00b7 TYPE 1", "hourglass", "Share of attendances \u00b7 lower is better"),
                 ("ov_ho", "AMBULANCE HANDOVER", "ambulance", "Mean minutes \u00b7 standard 15"),
                 ("ov_occ", "G&A BED OCCUPANCY", "bed", "Planning ambition 92%"),
                 ("ov_nctr", "NO CRITERIA TO RESIDE", "discharge", "Patients per day \u00b7 lower is better"),
                 ("ov_rtt", "RTT WITHIN 18 WEEKS", "calendar", "Target 65% Mar-26 \u00b7 70% Mar-27")],
    "ae": [("ae_4h", "4-HOUR \u00b7 ALL TYPES", "clock", "Target 82% by March 2027"),
           ("ae_t1", "4-HOUR \u00b7 TYPE 1 ED", "hospital", "Major EDs \u00b7 local ambition 70%"),
           ("ae_att", "ATTENDANCES PER DAY", "people", "All types \u00b7 demand vs last year"),
           ("ae_12h", "12-HOUR WAITS \u00b7 TYPE 1", "hourglass", "From arrival \u00b7 lower is better"),
           ("ae_adm", "ADMITTED IN 4 HOURS", "clipboard", "Type 1 admitted patients"),
           ("ae_lwbs", "LEFT BEFORE TREATMENT", "exit", "Type 1 \u00b7 lower is better")],
    "handover": [("ho_amb", "AMBULANCE ARRIVALS", "ambulance", "Per day \u00b7 Type 1 EDs"),
                 ("ho_mean", "MEAN HANDOVER", "stopwatch", "Minutes \u00b7 standard 15"),
                 ("ho_15", "HANDED OVER IN 15 MIN", "check", "Higher is better"),
                 ("ho_45", "OVER 45 MINUTES", "warning", "Release-to-respond maximum"),
                 ("ho_60", "OVER 60 MINUTES", "hourglass", "Count \u00b7 lower is better"),
                 ("ho_lost", "HOURS LOST", "clock", "Beyond 15 min \u00b7 lower is better")],
    "beds": [("bd_avail", "G&A BEDS AVAILABLE", "bed", "Core + escalation \u00b7 avg per day"),
             ("bd_occ", "G&A BED OCCUPANCY", "gauge", "Planning ambition 92%"),
             ("bd_esc", "ESCALATION BEDS", "plus", "Open per day \u00b7 lower is better"),
             ("bd_long", "LONG STAY 21+ DAYS", "userclock", "Patients \u00b7 lower is better"),
             ("bd_nel", "EMERGENCY ADMISSIONS", "arrowin", "Per day \u00b7 non-elective"),
             ("bd_canc", "ELECTIVES CANCELLED", "clipboardx", "For bed pressure \u00b7 lower is better")],
    "discharge": [("dc_nctr", "NO CRITERIA TO RESIDE", "discharge", "Patients per day \u00b7 lower is better"),
                  ("dc_share", "NCTR SHARE OF BEDS", "percent", "Local ambition below 9%"),
                  ("dc_delay", "DELAY BED DAYS", "calendar", "After discharge-ready date"),
                  ("dc_noon", "DISCHARGED BEFORE NOON", "sun", "Ambition 33% \u00b7 higher is better"),
                  ("dc_wkend", "WEEKEND DISCHARGES", "week", "vs weekday rate \u00b7 ambition 80%"),
                  ("dc_los", "EMERGENCY MEAN LOS", "bed", "Days \u00b7 lower is better")],
    "whatif": [("wi_list", "RTT WAITING LIST", "list", "Incomplete pathways \u00b7 lower is better"),
               ("wi_18w", "RTT WITHIN 18 WEEKS", "calendar", "Target 65% Mar-26 \u00b7 70% Mar-27"),
               ("wi_52w", "WAITING 52+ WEEKS", "hourglass", "Lower is better"),
               ("wi_4h", "4-HOUR \u00b7 SCENARIO", "sliders", "Beds released vs actual"),
               ("wi_occ", "OCCUPANCY \u00b7 SCENARIO", "gauge", "Beds released vs actual"),
               ("wi_ho", "HOURS LOST \u00b7 SCENARIO", "ambulance", "Beds released vs actual")],
}
TILE_FOOT_TABLEAU = {"wi_4h": "With 40 beds released vs actual", "wi_occ": "With 40 beds released vs actual",
                     "wi_ho": "With 40 beds released vs actual"}

# cards: key, title, subtitle, (col, colspan, row, rowspan)
CARDS = {
    "overview": [("ov_trend", "4-hour performance against trajectory", "All types and Type 1 ED, monthly  \u00b7  local trajectory 78% Mar-26, 82% Mar-27", (0, 7, 0, 1)),
                 ("ov_score", "Constitutional & planning scorecard", "Latest month in view vs 2026/27 targets", (7, 5, 0, 1)),
                 ("ov_att", "Attendances per day", "All types, monthly  \u00b7  latest month highlighted", (0, 4, 1, 1)),
                 ("ov_occ", "G&A bed occupancy", "Monthly, core + escalation beds  \u00b7  92% planning ambition", (4, 4, 1, 1)),
                 ("ov_story", "What the data says", "", (8, 4, 1, 1))],
    "ae": [("ae_dept", "Performance by department", "Selected period  \u00b7  4-hour % (bars), 12-hour waits and hours in department", (0, 6, 0, 1)),
           ("ae_hour", "4-hour performance by hour of arrival", "Type 1 ED  \u00b7  worst hours highlighted", (6, 6, 0, 1)),
           ("ae_12h", "12-hour waits from arrival", "Type 1 ED, monthly  \u00b7  latest month highlighted", (0, 3, 1, 1)),
           ("ae_band", "Time in department", "Type 1 ED, share of attendances by time band", (3, 5, 1, 1)),
           ("ae_story", "What the data says", "", (8, 4, 1, 1))],
    "handover": [("ho_trend", "Mean handover time by hospital", "Monthly, minutes  \u00b7  national standard 15 minutes", (0, 7, 0, 1)),
                 ("ho_band", "Handover delay distribution", "Share of handovers by delay band, selected period", (7, 5, 0, 1)),
                 ("ho_hour", "Mean handover by hour of arrival", "Type 1 EDs  \u00b7  worst hours highlighted", (0, 5, 1, 1)),
                 ("ho_lost", "Hours lost to handover delays", "Per day, monthly  \u00b7  latest month", (5, 3, 1, 1)),
                 ("ho_story", "What the data says", "", (8, 4, 1, 1))],
    "beds": [("bd_trend", "G&A bed occupancy by hospital", "Monthly  \u00b7  92% planning ambition", (0, 7, 0, 1)),
             ("bd_spec", "Occupancy by specialty", "Selected period  \u00b7  red = over 100% (patients outlying)", (7, 5, 0, 1)),
             ("bd_nel", "Emergency admissions per day", "Monthly  \u00b7  latest month highlighted", (0, 4, 1, 1)),
             ("bd_long", "Long-stay patients (21+ days)", "Patients in a G&A bed, average per day, monthly", (4, 4, 1, 1)),
             ("bd_story", "What the data says", "", (8, 4, 1, 1))],
    "discharge": [("dc_trend", "Patients with no criteria to reside", "Average per day, monthly  \u00b7  Transfer of Care Hub live Oct-25", (0, 7, 0, 1)),
                  ("dc_path", "Discharge delay by pathway", "Mean days from discharge-ready to discharge (delayed patients)", (7, 5, 0, 1)),
                  ("dc_los", "Length of stay by specialty", "Emergency spells, mean days  \u00b7  longest highlighted", (0, 4, 1, 1)),
                  ("dc_dow", "Discharges by day of week", "Selected period  \u00b7  weekends highlighted", (4, 4, 1, 1)),
                  ("dc_story", "What the data says", "", (8, 4, 1, 1))],
    "whatif": [("wi_curve", "4-hour performance by beds released", "2026/27 year to date  \u00b7  modelled from site occupancy elasticities", (0, 5, 0, 1)),
               ("wi_table", "Scenario summary", "2026/27 YTD  \u00b7  beds released = NCTR patients discharged on time", (5, 4, 0, 1)),
               ("wi_rtt", "RTT within 18 weeks", "Trust, monthly  \u00b7  65% by March 2026", (0, 5, 1, 1)),
               ("wi_spec", "18-week performance by specialty", "Latest month  \u00b7  lowest highlighted", (9, 3, 0, 2)),
               ("wi_story", "What the data says", "", (5, 4, 1, 1))],
}

H, A, Hb = F["hub"]["before"], F["hub"]["after"], F["fy"]["2026/27 YTD"]
W40 = F["whatif"]["40"]
STORY = {
    "overview": [
        ("Where we are", f"4-hour performance was {pc(F['oct26_four_hour_all'])} in {F['latest_month']} (England 74.0%). "
                         f"March 2026 reached {pc(F['mar26_four_hour_all'])}, just short of the 78% interim target."),
        ("What is driving it", f"Beds: G&A occupancy was above 92% in {F['months_over_92']} of {F['months_total']} months and "
                               f"{Hb['nctr_per_day']:.0f} patients a day had no criteria to reside."),
        ("Next step", f"Releasing ~40 NCTR beds models 4-hour at {pc(W40['four_hour_all'])}, close to the 82% March 2027 goal."),
    ],
    "ae": [
        ("Type 1 is the gap", f"UTCs see {pc(F['four_hour_by_dept_fy2627']['TGH-UTC'], 0)}+ within 4 hours; the two EDs run at "
                              f"{pc(F['t1_4h_by_site_fy2627']['TGH'], 0)} (TGH) and {pc(F['t1_4h_by_site_fy2627']['LFH'], 0)} (LFH) in 2026/27."),
        ("Admitted patients wait", f"Only {pc(Hb['admitted_4h_t1'], 0)} of admitted Type 1 patients leave within 4 hours; "
                                   f"{pc(F['t1_12h_admitted_share_of_breaches'], 0)} of 12-hour waits are admissions."),
        ("Evening and older people", f"Arrivals at {F['worst_arrival_hour']}:00 fare worst ({pc(F['worst_arrival_hour_value'], 0)}); "
                                     f"patients 80+ achieve {pc(F['t1_4h_by_age_fy2627']['80+'], 0)}."),
    ],
    "handover": [
        ("Improving", f"Mean handover fell from {Y['2024/25']['handover_mean']:.0f} to {Hb['handover_mean']:.0f} minutes "
                      f"(2024/25 to 2026/27 YTD); still double the 15-minute standard."),
        ("Release to respond", f"Since the 45-minute release-to-respond rule (Nov-24) the share over 60 minutes fell to "
                               f"{pc(Hb['handover_over60'])}."),
        ("Lindenford lags", f"LFH averages {F['handover_mean_by_site_fy2627']['LFH']:.0f} min vs "
                            f"{F['handover_mean_by_site_fy2627']['TGH']:.0f} at TGH; delays peak late morning when beds are full."),
    ],
    "beds": [
        ("Running hot", f"Occupancy averaged {pc(Hb['occupancy'])} in 2026/27 YTD and peaked at {pc(F['peak_occupancy_value'])} "
                        f"in Feb-25; escalation beds fell from {H['escalation_beds_per_day']:.0f} to {A['escalation_beds_per_day']:.0f} a day after the hub."),
        ("Smaller bed base", "18 TGH and 8 LFH beds closed in April 2026 (ward refurbishment), so gains in flow are partly absorbed."),
        ("Electives at risk", f"{F['electives_cancelled_bed_pressure']:,} planned admissions were stood down for bed pressure since April 2024."),
    ],
    "discharge": [
        ("Hub effect", f"Since the Transfer of Care Hub (Oct-25) NCTR fell from {H['nctr_per_day']:.0f} to {A['nctr_per_day']:.0f} "
                       f"patients a day and before-noon discharges rose from {pc(H['before_noon'], 0)} to {pc(A['before_noon'], 0)}."),
        ("Weekends", f"Weekend discharging improved from {pc(H['weekend_ratio'], 0)} to {pc(A['weekend_ratio'], 0)} of the weekday rate "
                     "(ambition 80%)."),
        ("Pathways 2-3", f"Care-home (P3) discharges wait {F['path_delay_mean_fy2627']['P3 care home']:.0f} days on average after being "
                         f"ready; {F['longest_los_specialty']} has the longest stays ({F['longest_los_value']:.1f} days)."),
    ],
    "whatif": [
        ("The scenario", f"Each bed released = one NCTR patient discharged on time. At 40 beds, occupancy falls to "
                         f"{pc(W40['occupancy'])} and modelled 4-hour reaches {pc(W40['four_hour_all'])}."),
        ("Read with care", "Effects come from daily site models of 4-hour and 12-hour performance against occupancy; "
                           "gains above ~60 beds flatten as non-bed causes dominate."),
        ("Planned care", f"RTT: {pc(F['rtt']['latest_18w'])} within 18 weeks and {F['rtt']['latest_52w']:,} waiting 52+ weeks; "
                         f"{F['rtt_worst_specialty']} is lowest at {pc(F['rtt_worst_value'], 0)}."),
    ],
}

# ---------------------------------------------------------------------------- layout (pixels)
LAYOUT = {
    "pbi": dict(W=1920, H=1080, rail=104, x0=124, x1=1896, banner=(16, 140), filters=(152, 214), tiles=(226, 376), grid=(392, 1042),
                gap=16, footer=1050, nav_y0=124, nav_h=100, emblem=56, title_px=36, sub_px=17, eyebrow_px=13,
                pill_px=12, tile_foot_px=12, card_title_px=17, card_sub_px=12.5, card_head=56, radius=14),
    "tab": dict(W=1600, H=1000, rail=96, x0=112, x1=1588, banner=(12, 108), filters=(118, 172), tiles=(182, 314), grid=(326, 966),
                gap=12, footer=972, nav_y0=104, nav_h=90, emblem=48, title_px=28, sub_px=14, eyebrow_px=11,
                pill_px=10.5, tile_foot_px=10.5, card_title_px=14.5, card_sub_px=11, card_head=46, radius=12),
}


def tile_rects(tool, n=6):
    L = LAYOUT[tool]
    w = (L["x1"] - L["x0"] - (n - 1) * L["gap"]) / n
    y0, y1 = L["tiles"]
    return [(round(L["x0"] + i * (w + L["gap"])), y0, round(L["x0"] + i * (w + L["gap"]) + w), y1) for i in range(n)]


def card_rect(tool, pos):
    L = LAYOUT[tool]
    c, cs, r, rs = pos
    gx, gy = L["gap"], L["gap"]
    cw = (L["x1"] - L["x0"] - 11 * gx) / 12
    y0, y1 = L["grid"]
    rh = (y1 - y0 - gy) / 2
    x = L["x0"] + c * (cw + gx)
    w = cs * cw + (cs - 1) * gx
    y = y0 + r * (rh + gy)
    h = rs * rh + (rs - 1) * gy
    return round(x), round(y), round(x + w), round(y + h)


def card_body(tool, pos, pad=10):
    """Area inside a card below its baked title/subtitle, for the live visual."""
    L = LAYOUT[tool]
    x0, y0, x1, y1 = card_rect(tool, pos)
    return x0 + pad, y0 + L["card_head"], x1 - pad, y1 - pad // 2 - 4


def tile_slots(tool, rect):
    """value box and delta box inside a KPI tile (pill + icon + footnote are baked into the background)."""
    x0, y0, x1, y1 = rect
    if tool == "pbi":
        return (x0 + 12, y0 + 46, x1 - 70, y0 + 100), (x0 + 12, y0 + 100, x1 - 8, y0 + 124)
    return (x0 + 8, y0 + 34, x1 - 52, y0 + 106), None


def nav_rects(tool):
    L = LAYOUT[tool]
    return [(0, L["nav_y0"] + i * L["nav_h"], L["rail"], L["nav_y0"] + (i + 1) * L["nav_h"]) for i in range(len(PAGES))]


def filter_rect(tool):
    L = LAYOUT[tool]
    return L["x0"], L["filters"][0], L["x1"], L["filters"][1]


# Tableau-specific card subtitles (Tableau highlights are static; what-if rows every 20 beds)
TAB_SUBTITLE = {
    "ae_dept": "Selected period  \u00b7  4-hour % by department (Type 1 EDs blue, UTCs light blue)",
    "dc_dow": "Selected period, total discharges  \u00b7  weekends highlighted",
    "wi_table": "2026/27 year to date  \u00b7  every 20 beds released",
    "ae_hour": "Type 1 ED  \u00b7  worst hours of 2026/27 highlighted",
    "ho_hour": "Type 1 EDs  \u00b7  worst hours of 2026/27 highlighted",
    "dc_path": "Mean days from discharge-ready to discharge  \u00b7  longest (2026/27) highlighted",
    "dc_los": "Emergency spells, mean days  \u00b7  longest (2026/27) highlighted",
    "wi_spec": "Latest month  \u00b7  lowest highlighted",
}
