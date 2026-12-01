"""Shared configuration for the Thamesbrook hospital flow & A&E portfolio project (healthcare dashboard A).

SYNTHETIC DATA - Thamesbrook University Hospitals NHS Foundation Trust, its sites, Kennet & Downs ICB and Downland
Ambulance Service are fictional. Volumes and performance are calibrated to published NHS England statistics
(see docs/10_data_sources_and_calibration.md). Not NHS data; no real patients.
"""
import os
import sys

SEED = 20260401
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

START, END = "2024-04-01", "2026-10-31"          # FY2024/25, FY2025/26 and FY2026/27 months 1-7
WARMUP_DAYS = 300                                  # bed model warm-up before START (discarded)
HUB_GO_LIVE = "2025-10-01"                         # Transfer of Care Hub + discharge-to-assess expansion
R2R_GO_LIVE = "2024-11-01"                         # 45-minute ambulance 'release to respond' protocol
SDEC_EXPANSION = "2025-10-01"                      # SDEC extended to 7 days / 12 hours at Thamesbrook General

P = {
    "trust": "Thamesbrook University Hospitals NHS Foundation Trust",
    "trust_short": "Thamesbrook UH",
    "icb": "Kennet & Downs Integrated Care Board",
    "ambulance": "Downland Ambulance Service NHS Trust",
    "project_slug": "healthcare-hospital-flow",
    "file_stem": "ThamesbrookHospitalFlow",
    "model_title": "Thamesbrook UH - Hospital Flow & A&E Performance",
    "theme_file": "NHSThamesbrook.json",
    "pbi_footer": "SYNTHETIC DATA - Thamesbrook University Hospitals NHS FT is fictional. Calibrated to NHS England "
                  "published statistics (A&E, ECDS, AQI, sitrep, RTT; see docs). Not NHS data.",
    "tableau_footer": "SYNTHETIC DATA - fictional trust, calibrated to NHS England published statistics. Not NHS data. "
                      "Built by mide-analytics.",
    "data_to": "31 Oct 2026",
}

SITES = [  # site_id, name, short, role, lat, lon, core G&A beds (adult + paediatric)
    ("TGH", "Thamesbrook General Hospital", "Thamesbrook General", "Major acute (MTC unit)", 51.4560, -0.9710, 562),
    ("LFH", "Lindenford Hospital", "Lindenford", "Acute", 51.4010, -1.3230, 348),
    ("FCH", "Fernmoor Community Hospital", "Fernmoor Community", "Community (UTC only)", 51.5420, -1.1450, 0),
]
DEPTS = [  # dept_id, site, name, type, base attendances/day (FY24/25), opening hours (start, end)
    ("TGH-ED", "TGH", "Thamesbrook General ED", "Type 1 ED", 290, (0, 24)),
    ("TGH-UTC", "TGH", "Thamesbrook General UTC", "Type 3 UTC", 126, (8, 24)),
    ("LFH-ED", "LFH", "Lindenford ED", "Type 1 ED", 176, (0, 24)),
    ("LFH-UTC", "LFH", "Lindenford UTC", "Type 3 UTC", 84, (8, 22)),
    ("FCH-UTC", "FCH", "Fernmoor UTC", "Type 3 UTC", 72, (8, 20)),
]
AGE_BANDS = ["0-17", "18-39", "40-64", "65-79", "80+"]
SPECIALTIES = [  # specialty, short, division, NEL weight by age band (0-17,18-39,40-64,65-79,80+), median medical LOS days
    ("Acute & General Medicine", "Acute Med", "Medicine", (0, .34, .30, .22, .12), 3.2),
    ("Care of Older People", "Older People", "Medicine", (0, 0, 0, .14, .46), 7.5),
    ("Respiratory", "Respiratory", "Medicine", (0, .08, .14, .17, .13), 5.0),
    ("Cardiology", "Cardiology", "Medicine", (0, .04, .13, .14, .08), 3.6),
    ("Gastroenterology", "Gastro", "Medicine", (0, .09, .10, .07, .04), 4.0),
    ("Stroke", "Stroke", "Medicine", (0, .01, .04, .06, .06), 8.0),
    ("General Surgery", "Gen Surgery", "Surgery", (0, .26, .16, .09, .05), 3.4),
    ("Trauma & Orthopaedics", "T&O", "Surgery", (0, .14, .09, .08, .14), 6.0),
    ("Urology", "Urology", "Surgery", (0, .04, .04, .03, .02), 2.6),
    ("Paediatrics", "Paediatrics", "Women & Children", (1, 0, 0, 0, 0), 1.4),
]
ELECTIVE_SPECS = {"General Surgery": .32, "Trauma & Orthopaedics": .30, "Urology": .18, "Cardiology": .10, "Gastroenterology": .10}
RTT_SPECS = [  # treatment function, waiting list share, 18-week % offset vs trust, long-wait propensity
    ("Trauma & Orthopaedics", .125, -.08, 1.8), ("Ophthalmology", .105, .02, .7), ("ENT", .08, -.06, 1.5),
    ("General Surgery", .085, -.02, 1.2), ("Gynaecology", .085, -.05, 1.4), ("Gastroenterology", .075, -.03, 1.1),
    ("Dermatology", .07, -.04, 1.3), ("Urology", .065, .00, 1.0), ("Cardiology", .06, .04, .6),
    ("Respiratory", .045, .05, .5), ("Oral Surgery", .04, -.07, 1.6), ("Other", .165, .03, .8),
]
TARGETS = {
    "four_hour_constitutional": 0.95, "four_hour_fy2425": 0.76, "four_hour_fy2526": 0.78, "four_hour_fy2627": 0.82,
    "occupancy": 0.92, "handover_standard_min": 15, "handover_max_min": 45, "twelve_hour_local": 0.08,
    "nctr_share_local": 0.09, "before_noon_local": 0.33, "weekend_ratio_local": 0.80,
    "rtt_18w_fy2526": 0.65, "rtt_18w_fy2627_trust": 0.70, "rtt_52w_share_mar27": 0.01,
}
BANK_HOLIDAYS = ["2024-05-06", "2024-05-27", "2024-08-26", "2024-12-25", "2024-12-26", "2025-01-01", "2025-04-18",
                 "2025-04-21", "2025-05-05", "2025-05-26", "2025-08-25", "2025-12-25", "2025-12-26", "2026-01-01",
                 "2026-04-03", "2026-04-06", "2026-05-04", "2026-05-25", "2026-08-31"]

RAW = os.path.join(ROOT, "data", "raw")
PROC = os.path.join(ROOT, "data", "processed")
SAMPLE = os.path.join(ROOT, "data", "sample")
DOCS = os.path.join(ROOT, "docs")
REPORTS = os.path.join(ROOT, "reports")
