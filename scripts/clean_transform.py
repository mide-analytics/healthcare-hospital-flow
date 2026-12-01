"""Clean the raw extracts (data/raw) into the star schema used by Power BI and Tableau (data/processed).

Every data-quality rule below is counted and written to docs/05_data_quality_report.md:
  ECDS  duplicate submissions | departure time missing | departure before arrival (midnight roll-over) |
        handover time missing | unmapped postcode | inconsistent disposition coding
  APC   discharge-ready date missing for a delayed discharge | open spells at extract date
  Sitrep missing NCTR line (filled from the previous day)
SYNTHETIC DATA - fictional trust.
"""
import os

import numpy as np
import pandas as pd

import config as C

os.makedirs(C.PROC, exist_ok=True)
R = lambda n: os.path.join(C.RAW, n + ".csv.gz")  # noqa: E731
DQ = []


def dq(source, rule, n, action):
    DQ.append((source, rule, int(n), action))


def out(df, name):
    df.to_csv(os.path.join(C.PROC, name + ".csv"), index=False)
    print(f"  {name}: {len(df):,} rows x {df.shape[1]}")


START, END = pd.Timestamp(C.START), pd.Timestamp(C.END)
HUB = pd.Timestamp(C.HUB_GO_LIVE)

# ------------------------------------------------------------------ dimensions
d = pd.DataFrame({"date": pd.date_range(START, END)})
d["fy_start_year"] = np.where(d.date.dt.month >= 4, d.date.dt.year, d.date.dt.year - 1)
d["financial_year"] = d.fy_start_year.astype(str) + "/" + ((d.fy_start_year + 1) % 100).astype(str).str.zfill(2)
d["fy_month_num"] = (d.date.dt.month - 4) % 12 + 1
d["fy_quarter"] = "Q" + ((d.fy_month_num - 1) // 3 + 1).astype(str)
d["fy_year_quarter"] = d.financial_year + " " + d.fy_quarter
d["month_start"] = d.date.dt.to_period("M").dt.start_time
d["year_month"] = d.date.dt.strftime("%Y-%m")
d["month_label"] = d.date.dt.strftime("%b-%y")
d["month_name"] = d.date.dt.strftime("%b")
d["year"] = d.date.dt.year
d["week_start"] = d.date - pd.to_timedelta(d.date.dt.dayofweek, unit="D")
d["day_of_week"] = d.date.dt.strftime("%a")
d["day_of_week_num"] = d.date.dt.dayofweek + 1
bh = pd.to_datetime(C.BANK_HOLIDAYS)
d["is_bank_holiday"] = d.date.isin(bh).astype(int)
d["is_weekend"] = (d.date.dt.dayofweek >= 5).astype(int)
d["is_working_day"] = ((d.is_weekend == 0) & (d.is_bank_holiday == 0)).astype(int)
d["season"] = np.select([d.date.dt.month.isin([12, 1, 2]), d.date.dt.month.isin([3, 4, 5]), d.date.dt.month.isin([6, 7, 8])],
                        ["Winter", "Spring", "Summer"], "Autumn")
d["hub_period"] = np.where(d.date >= HUB, "After Transfer of Care Hub", "Before Transfer of Care Hub")
d["hub_period_order"] = np.where(d.date >= HUB, 2, 1)
d["month_index"] = (d.date.dt.year - START.year) * 12 + d.date.dt.month - START.month + 1
for c in ("date", "month_start", "week_start"):
    d[c] = d[c].dt.date
out(d, "dim_date")

site = pd.DataFrame([s[:6] + (s[6],) for s in C.SITES], columns=["site_id", "site_name", "site_short", "site_role", "latitude",
                                                                   "longitude", "core_ga_beds"])
site["site_order"] = range(1, len(site) + 1)
out(site, "dim_site")
dept = pd.DataFrame([(x[0], x[2], x[1], x[3], f"{x[5][0]:02d}:00-{x[5][1]:02d}:00" if x[5] != (0, 24) else "24/7")
                     for x in C.DEPTS], columns=["dept_id", "dept_name", "site_id", "dept_type", "opening_hours"])
dept["dept_short"] = dept.dept_id.str.replace("-", " ")
dept["dept_type_order"] = np.where(dept.dept_type.str.startswith("Type 1"), 1, 2)
dept["dept_order"] = range(1, len(dept) + 1)
out(dept, "dim_department")
age = pd.DataFrame({"age_band": C.AGE_BANDS, "age_order": range(1, 6),
                    "age_group": ["Children (0-17)", "Adults (18-64)", "Adults (18-64)", "Older people (65+)", "Older people (65+)"]})
out(age, "dim_age_band")
spec = pd.DataFrame([(s[0], s[1], s[2]) for s in C.SPECIALTIES], columns=["specialty", "specialty_short", "division"])
spec["specialty_order"] = range(1, len(spec) + 1)
out(spec, "dim_specialty")
nb = pd.read_csv(R("ref_neighbourhoods"))
nb["imd_quintile"] = "Q" + ((nb.imd_decile + 1) // 2).astype(str) + np.where(nb.imd_decile <= 2, " (most deprived)",
                                                                                np.where(nb.imd_decile >= 9, " (least deprived)", ""))
nb["imd_quintile_order"] = (nb.imd_decile + 1) // 2
nb["core20"] = np.where(nb.imd_decile <= 2, "Core20 (IMD deciles 1-2)", "Other areas")
nb = pd.concat([nb, pd.DataFrame([{"nbh_code": "N00", "neighbourhood": "Not known", "home_site": "", "latitude": None,
                                   "longitude": None, "population": 0, "imd_decile": None, "settlement": "Not known",
                                   "imd_quintile": "Not known", "imd_quintile_order": 9, "core20": "Not known"}])], ignore_index=True)
nb["imd_decile"] = nb.imd_decile.astype("Int64")
out(nb, "dim_neighbourhood")

TB = [(1, "0-1 h", 0, 60), (2, "1-2 h", 60, 120), (3, "2-3 h", 120, 180), (4, "3-4 h", 180, 240), (5, "4-6 h", 240, 360),
      (6, "6-8 h", 360, 480), (7, "8-12 h", 480, 720), (8, "12-24 h", 720, 1440), (9, "24 h+", 1440, 1e9)]
out(pd.DataFrame([(a, b, "Within 4 hours" if a <= 4 else ("4-12 hours" if a <= 7 else "Over 12 hours")) for a, b, *_ in TB],
                 columns=["time_band_id", "time_band", "time_band_group"]), "dim_time_band")
HB = [(1, "0-15 min", 0, 15), (2, "15-30 min", 15, 30), (3, "30-45 min", 30, 45), (4, "45-60 min", 45, 60),
      (5, "60-120 min", 60, 120), (6, "120 min+", 120, 1e9)]
out(pd.DataFrame([(a, b) for a, b, *_ in HB], columns=["handover_band_id", "handover_band"]), "dim_handover_band")

# ------------------------------------------------------------------ ECDS attendances
a = pd.read_csv(R("ecds_attendances"), parse_dates=["arrival_dt", "departure_dt", "dta_dt", "handover_dt"])
n0 = len(a)
a = a.drop_duplicates("attendance_ref", keep="first")
dq("ECDS", "Duplicate attendance submissions (same attendance_ref)", n0 - len(a), "Removed; first submission kept")
mixed = (a.disposition != a.disposition.str.title().str.replace("Before", "before").str.replace("Treatment", "treatment")).sum()
a["disposition"] = a.disposition.str.capitalize()
dq("ECDS", "Disposition coded in upper case (inconsistent coding)", mixed, "Normalised to sentence case")
mins = (a.departure_dt - a.arrival_dt).dt.total_seconds() / 60
neg = mins < 0
a.loc[neg, "departure_dt"] = a.loc[neg, "departure_dt"] + pd.Timedelta(days=1)
dq("ECDS", "Departure before arrival (date keyed a day early at midnight)", neg.sum(), "Departure moved forward 1 day")
miss = a.departure_dt.isna()
dq("ECDS", "Departure time not recorded", miss.sum(),
   "Kept in attendance counts; excluded from 4-hour / 12-hour denominators (time_valid = 0)")
hm = (a.handover_dt - a.arrival_dt).dt.total_seconds() / 60
amb_t1 = a.arrival_mode.eq("Ambulance") & a.dept_code.str.endswith("ED")
dq("ECDS", "Ambulance arrival with no handover time (HAS screen not updated)", (amb_t1 & a.handover_dt.isna()).sum(),
   "Excluded from handover metrics (handover_valid = 0)")
unk = a.nbh_code.isna() | (a.nbh_code == "")
a.loc[unk, "nbh_code"] = "N00"
dq("ECDS", "Home postcode not mapped to a neighbourhood", unk.sum(), "Mapped to N00 'Not known'")
f = pd.DataFrame({
    "attendance_id": a.attendance_ref.str[3:].astype(int),
    "arrival_date": a.arrival_dt.dt.date,
    "arrival_hour": a.arrival_dt.dt.hour,
    "dept_id": a.dept_code,
    "age_band": a.age_band,
    "triage_category": a.triage_category,
    "arrival_mode": np.where(a.arrival_mode.eq("Ambulance"), "Ambulance", "Walk-in"),
    "disposition": a.disposition,
    "nbh_code": a.nbh_code,
})
m = ((a.departure_dt - a.arrival_dt).dt.total_seconds() / 60).round()
f["minutes_in_dept"] = m.astype("Int64")
f["time_valid"] = m.notna().astype(int)
f["within_4h"] = np.where(m.notna(), (m <= 240).astype(int), 0)
f["over_12h"] = np.where(m.notna(), (m > 720).astype(int), 0)
f["time_band_id"] = pd.cut(m, [-1] + [t[3] for t in TB], labels=[t[0] for t in TB]).astype("Int64")
dta = ((a.departure_dt - a.dta_dt).dt.total_seconds() / 60).round()
f["dta_wait_min"] = dta.astype("Int64")
f["dta_over_12h"] = (dta > 720).fillna(False).astype(int)
hm = ((a.handover_dt - a.arrival_dt).dt.total_seconds() / 60).round(1)
hm = hm.where(amb_t1)
f["handover_min"] = hm
f["handover_valid"] = hm.notna().astype(int)
f["handover_band_id"] = pd.cut(hm, [-1] + [t[3] for t in HB], labels=[t[0] for t in HB]).astype("Int64")
f["handover_lost_min"] = (hm - 15).clip(lower=0).round(1)
f = f.sort_values(["arrival_date", "arrival_hour", "attendance_id"])
out(f, "fact_ed_attendance")

# ------------------------------------------------------------------ APC spells
s = pd.read_csv(R("apc_spells"), parse_dates=["admit_dt", "discharge_dt", "discharge_ready_date"])
open_ = s.discharge_dt.isna()
dq("APC", "Spell still open at the extract date (31 Oct 2026)", open_.sum(), "Kept; LOS to date, excluded from discharge metrics")
s["admit_date"] = s.admit_dt.dt.normalize()
s["discharge_date"] = s.discharge_dt.dt.normalize()
s["los_days"] = np.where(open_, (END + pd.Timedelta(days=1) - s.admit_date).dt.days, (s.discharge_date - s.admit_date).dt.days)
s["delay_days"] = (s.discharge_date - s.discharge_ready_date).dt.days
missing_drd = s.discharge_ready_date.isna() & ~open_ & s.discharge_pathway.ne("Died in hospital")
dq("APC", "Discharge-ready date (DRD) not recorded", missing_drd.sum(),
   "Delay treated as unknown (drd_recorded = 0); excluded from delay metrics, counted in the DRD completeness KPI")
s["drd_recorded"] = (~missing_drd).astype(int)
s["delay_days"] = s.delay_days.where(~missing_drd & ~open_).clip(lower=0)
DB = [(0, "Discharged on DRD"), (1, "1-3 days"), (4, "4-6 days"), (7, "7-13 days"), (14, "14-20 days"), (21, "21 days+")]
s["delay_band"] = pd.cut(s.delay_days, [-1, 0, 3, 6, 13, 20, 1e9], labels=[b for _, b in DB]).astype(str).replace("nan", "")
s["delay_band_order"] = s.delay_band.map({b: i + 1 for i, (_, b) in enumerate(DB)}).fillna(0).astype(int)
s["nbh_code"] = s.nbh_code.fillna("N00")
sp = pd.DataFrame({
    "spell_id": s.spell_ref.str[3:].astype(int), "site_id": s.site_code, "admit_date": s.admit_date.dt.date,
    "admit_hour": s.admit_dt.dt.hour, "admission_method": s.admission_method, "age_band": s.age_band, "specialty": s.specialty,
    "nbh_code": s.nbh_code, "discharge_date": s.discharge_date.dt.date, "is_discharged": (~open_).astype(int),
    "los_days": s.los_days, "los_7plus": (s.los_days >= 7).astype(int), "los_21plus": (s.los_days >= 21).astype(int),
    "is_zero_los": (s.los_days == 0).astype(int),
    "discharge_ready_date": s.discharge_ready_date.dt.date, "drd_recorded": s.drd_recorded,
    "delay_days": s.delay_days.astype("Int64"), "is_delayed": (s.delay_days > 0).astype(int), "delay_band": s.delay_band,
    "delay_band_order": s.delay_band_order,
    "discharge_pathway": s.discharge_pathway.fillna(""),
    "discharged_before_noon": ((s.discharge_dt.dt.hour < 12) & ~open_ & (s.los_days > 0)).astype(int),
    "is_weekend_discharge": ((s.discharge_dt.dt.dayofweek >= 5) & ~open_).astype(int),
    "readmitted_30d": s.readmitted_30d,
})
out(sp, "fact_spell")

# ------------------------------------------------------------------ bed sitreps
b = pd.read_csv(R("sitrep_beds_daily"), parse_dates=["sitrep_date"]).sort_values(["site_code", "sitrep_date"])
gaps = b.nctr_patients.isna()
b["nctr_patients"] = b.groupby("site_code").nctr_patients.ffill()
dq("Sitrep", "Daily NCTR line not submitted", gaps.sum(), "Filled with the previous day's count (flagged nctr_imputed = 1)")
bd = pd.DataFrame({"date": b.sitrep_date.dt.date, "site_id": b.site_code, "core_beds": b.core_ga_beds,
                   "escalation_beds": b.escalation_beds_open, "available_beds": b.core_ga_beds + b.escalation_beds_open,
                   "occupied_beds": b.ga_beds_occupied, "nctr_patients": b.nctr_patients.astype(int),
                   "nctr_imputed": gaps.astype(int).values, "los_7plus_patients": b.los_7plus_patients,
                   "los_21plus_patients": b.los_21plus_patients, "electives_planned": b.electives_planned,
                   "electives_cancelled": b.electives_cancelled_bed_pressure})
out(bd, "fact_beds_daily")
bs = pd.read_csv(R("sitrep_beds_specialty_daily"), parse_dates=["sitrep_date"])
# ward bed base: core beds shared out in proportion to each specialty's average occupancy in 2024/25
fy1 = bs[bs.sitrep_date < "2025-04-01"].groupby(["site_code", "specialty"]).beds_occupied.mean()
share = fy1 / fy1.groupby(level=0).transform("sum")
bs = bs.merge(share.rename("share").reset_index(), on=["site_code", "specialty"], how="left")
bs = bs.merge(b[["sitrep_date", "site_code", "core_ga_beds"]], on=["sitrep_date", "site_code"])
bs["ward_beds"] = (bs.share * bs.core_ga_beds).round().astype(int)
out(pd.DataFrame({"date": bs.sitrep_date.dt.date, "site_id": bs.site_code, "specialty": bs.specialty,
                  "ward_beds": bs.ward_beds, "occupied_beds": bs.beds_occupied, "nctr_patients": bs.nctr_patients}),
    "fact_beds_specialty_daily")

# ------------------------------------------------------------------ RTT + references
rtt = pd.read_csv(R("rtt_incomplete_monthly"))
out(rtt, "fact_rtt_monthly")
T = C.TARGETS
months = pd.date_range(START, END, freq="MS")
traj = []
for mth in months:
    fy = mth.year if mth.month >= 4 else mth.year - 1
    k = (mth.month - 4) % 12          # 0..11 within the financial year
    start, end_ = {2024: (0.745, T["four_hour_fy2425"]), 2025: (0.755, T["four_hour_fy2526"]), 2026: (0.775, T["four_hour_fy2627"])}[fy]
    t12 = {2024: 0.105, 2025: 0.095, 2026: 0.085}[fy] - 0.0005 * k
    traj.append((mth.date(), round(start + (end_ - start) * k / 11, 4), round(t12, 4), T["occupancy"]))
out(pd.DataFrame(traj, columns=["month_start", "four_hour_trajectory", "twelve_hour_trajectory", "occupancy_target"]), "ref_trajectory")
ref = [
    (1, "4-hour (all types)", "Higher", 0.82, "82% by March 2027 (Medium Term Planning Framework 2026/27); 95% constitutional standard"),
    (2, "4-hour (Type 1 ED)", "Higher", 0.70, "Local 2026/27 ambition for major EDs"),
    (3, "12-hour waits from arrival (Type 1)", "Lower", T["twelve_hour_local"], "Year-on-year reduction; local ambition < 8%"),
    (4, "Mean ambulance handover (min)", "Lower", T["handover_standard_min"], "15-minute handover standard; 45-minute maximum"),
    (5, "Handovers over 45 min", "Lower", 0.0, "Zero over 45 minutes (release-to-respond)"),
    (6, "G&A bed occupancy", "Lower", T["occupancy"], "92% (2023/24 planning guidance; RCEM recommends 85%)"),
    (7, "NCTR share of occupied beds", "Lower", T["nctr_share_local"], "Local ambition (Kennet & Downs discharge plan)"),
    (8, "Discharges before noon", "Higher", T["before_noon_local"], "Local ambition: one in three before midday"),
    (9, "RTT within 18 weeks", "Higher", T["rtt_18w_fy2627_trust"], "65% by March 2026; national 70% for 2026/27; 92% standard"),
]
out(pd.DataFrame(ref, columns=["kpi_order", "kpi", "polarity", "target", "standard"]), "ref_targets")

# ------------------------------------------------------------------ data-quality report
L = ["# 05 Data quality report", "",
     "Generated by `scripts/clean_transform.py` from the raw extracts in `data/raw/`. The issues were injected on purpose by "
     "`scripts/generate_data.py` to mirror the recording problems seen in real ECDS, APC and sitrep feeds.", "",
     "| Source | Rule | Rows affected | Action |", "|---|---|---:|---|"]
L += [f"| {s_} | {r} | {n:,} | {a_} |" for s_, r, n, a_ in DQ]
L += ["", f"Attendances after cleaning: {len(f):,}. Spells: {len(sp):,}. Daily bed sitrep rows: {len(bd):,}.", "",
      "4-hour and 12-hour measures use `time_valid = 1` rows only, which mirrors how a trust would report an attendance "
      "with no departure time (it is chased with the department, not guessed)."]
with open(os.path.join(C.DOCS, "05_data_quality_report.md"), "w") as fh:
    fh.write("\n".join(L) + "\n")
print("DQ rules:", len(DQ))
