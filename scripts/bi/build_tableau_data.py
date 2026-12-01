"""Build the Tableau extract tables (tableau/data/tb_*.csv) from data/processed.

Every table is monthly (or a small snapshot) so the packaged workbook stays light. Monthly tables carry 'Py ...'
columns = the same row's value twelve months earlier, so the KPI tiles can compare the latest month in view with the
same month last year even when the Month range filter excludes last year.
SYNTHETIC DATA - Thamesbrook University Hospitals NHS FT is fictional.
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import config as C  # noqa: E402

P = os.path.join(ROOT, "data", "processed")
OUT = os.path.join(ROOT, "tableau", "data")
os.makedirs(OUT, exist_ok=True)


def rd(name, **kw):
    return pd.read_csv(os.path.join(P, name + ".csv"), **kw)


dd = rd("dim_date", parse_dates=["date", "month_start"])
site = rd("dim_site")
dept = rd("dim_department")
spec = rd("dim_specialty")
SITE_NAME = dict(zip(site.site_id, site.site_short))
MONTHS = sorted(dd.month_start.unique())
mdays = dd.groupby("month_start").size()
mwe = dd.groupby("month_start").is_weekend.sum()
FY = dict(zip(dd.month_start, dd.financial_year))


def add_py(df, keys, cols):
    """Append 'Py <col>' = value of the same key 12 months earlier (complete grids, so missing = no data)."""
    prev = df[keys + ["Month"] + cols].copy()
    prev["Month"] = prev["Month"] + pd.DateOffset(months=12)
    prev = prev.rename(columns={c: "Py " + c for c in cols})
    out = df.merge(prev, on=keys + ["Month"], how="left")
    first = MONTHS[0] + pd.DateOffset(months=12)
    for c in cols:   # first 12 months: no comparison (blank), later months: 0 where the grid had no activity
        out.loc[out.Month >= first, "Py " + c] = out.loc[out.Month >= first, "Py " + c].fillna(0)
    return out


def grid(**dims):
    idx = pd.MultiIndex.from_product(list(dims.values()), names=list(dims.keys()))
    return idx.to_frame(index=False)


def finish(df, name):
    df = df.copy()
    df["Financial Year"] = df.Month.map(FY)
    df["Month"] = df.Month.dt.strftime("%Y-%m-%d")
    for c in df.columns:
        if df[c].dtype.kind == "f":
            df[c] = df[c].round(4)
            if np.allclose(df[c].dropna() % 1, 0):
                df[c] = df[c].astype("Int64")
    df.to_csv(os.path.join(OUT, name + ".csv"), index=False)
    print(f"{name:22s} {len(df):7,d} rows  {len(df.columns):3d} cols")
    return df


# ------------------------------------------------------------------ A&E (month x department x arrival hour)
ed = rd("fact_ed_attendance", parse_dates=["arrival_date"])
ed["Month"] = ed.arrival_date.values.astype("datetime64[M]")
ed["adm"] = (ed.disposition == "Admitted").astype(int)
ed["lwbs"] = (ed.disposition == "Left before treatment").astype(int)
ed["amb"] = (ed.arrival_mode == "Ambulance").astype(int)
ed["hv"] = ed.handover_valid.fillna(0)
ed["hmin"] = ed.handover_min.where(ed.hv == 1, 0).fillna(0)
ed["h15"] = ((ed.hv == 1) & (ed.handover_min <= 15)).astype(int)
ed["h45"] = ((ed.hv == 1) & (ed.handover_min > 45)).astype(int)
ed["h60"] = ((ed.hv == 1) & (ed.handover_min > 60)).astype(int)
ed["adm_t"] = ed.time_valid * ed.adm
ed["adm_w"] = ed.within_4h * ed.adm
ed["mins"] = ed.minutes_in_dept.where(ed.time_valid == 1, 0).fillna(0)
agg = ed.groupby(["Month", "dept_id", "arrival_hour"]).agg(
    Attendances=("attendance_id", "size"), Timed=("time_valid", "sum"), Within4=("within_4h", "sum"), Over12=("over_12h", "sum"),
    DTA12=("dta_over_12h", "sum"), Admitted=("adm", "sum"), AdmTimed=("adm_t", "sum"), AdmWithin=("adm_w", "sum"),
    LWBS=("lwbs", "sum"), Amb=("amb", "sum"), Handovers=("hv", "sum"), HMin=("hmin", "sum"), H15=("h15", "sum"),
    H45=("h45", "sum"), H60=("h60", "sum"), HLost=("handover_lost_min", "sum"), Minutes=("mins", "sum")).reset_index()
REN = {"Within4": "Within 4h", "Over12": "Over 12h", "DTA12": "DTA Over 12h", "AdmTimed": "Admitted Timed",
       "AdmWithin": "Admitted Within 4h", "Amb": "Ambulance Arrivals", "HMin": "Handover Minutes", "H15": "Handover Within 15",
       "H45": "Handover Over 45", "H60": "Handover Over 60", "HLost": "Handover Lost Minutes", "Minutes": "Minutes in Dept"}
agg = agg.rename(columns=REN)
g = grid(Month=MONTHS, dept_id=dept.dept_id.tolist(), arrival_hour=list(range(24)))
ae = g.merge(agg, on=["Month", "dept_id", "arrival_hour"], how="left")
num = [c for c in ae.columns if c not in ("Month", "dept_id", "arrival_hour")]
ae[num] = ae[num].fillna(0)
ae["Days"] = ae.Month.map(mdays)
ae = add_py(ae, ["dept_id", "arrival_hour"], ["Attendances", "Timed", "Within 4h", "Over 12h", "Admitted Timed", "Admitted Within 4h",
                                              "LWBS", "Ambulance Arrivals", "Handovers", "Handover Minutes", "Handover Within 15",
                                              "Handover Over 45", "Handover Over 60", "Handover Lost Minutes", "Days"])
ae = ae.merge(dept[["dept_id", "dept_short", "dept_type", "site_id"]], on="dept_id")
ae["Site"] = ae.site_id.map(SITE_NAME)
ae["Hour"] = ae.arrival_hour.map(lambda h: f"{h:02d}")
ae = ae.rename(columns={"dept_short": "Department", "dept_type": "Dept Type"}).drop(columns=["dept_id", "site_id", "arrival_hour"])
FY_LAST = FY[MONTHS[-1]]
t1y = ae[(ae["Dept Type"] == "Type 1 ED") & (ae.Month.map(FY) == FY_LAST)].groupby("Hour")[["Within 4h", "Timed", "Handover Minutes", "Handovers"]].sum()
p4 = t1y["Within 4h"] / t1y.Timed
mh = t1y["Handover Minutes"] / t1y.Handovers
ae["Hour Highlight"] = np.where(ae.Hour.isin(p4[p4 <= p4.min() + 0.03].index), "Worst hours", "Other hours")
ae["Handover Hour Highlight"] = np.where(ae.Hour.isin(mh[mh >= mh.max() - 3].index), "Worst hours", "Other hours")
lead = ["Month", "Site", "Department", "Dept Type", "Hour", "Hour Highlight", "Handover Hour Highlight"]
ae = ae[lead + [c for c in ae.columns if c not in lead]]
finish(ae, "tb_ae")

# ------------------------------------------------------------------ 4-hour trend vs trajectory (long, month x site x series)
tr = rd("ref_trajectory", parse_dates=["month_start"]).rename(columns={"month_start": "Month"})
m1 = ae.groupby(["Month", "Site"])[["Timed", "Within 4h"]].sum().reset_index()
t1 = ae[ae["Dept Type"] == "Type 1 ED"].groupby(["Month", "Site"])[["Timed", "Within 4h"]].sum().reset_index()
parts = [m1.assign(Series="All types").rename(columns={"Within 4h": "Num", "Timed": "Den"}),
         t1.assign(Series="Type 1 ED").rename(columns={"Within 4h": "Num", "Timed": "Den"})]
trj = m1[["Month", "Site"]].merge(tr, on="Month")
parts.append(pd.DataFrame({"Month": trj.Month, "Site": trj.Site, "Series": "Trajectory (78% Mar-26, 82% Mar-27)",
                           "Num": trj.four_hour_trajectory, "Den": 1.0}))
trend = pd.concat(parts, ignore_index=True)
trend["Series Order"] = trend.Series.map({"All types": 1, "Type 1 ED": 2}).fillna(3).astype(int)
finish(trend[["Month", "Site", "Series", "Series Order", "Num", "Den"]], "tb_trend")

# ------------------------------------------------------------------ handover delay bands (month x site x band)
hb = rd("dim_handover_band")
e2 = ed[ed.hv == 1].merge(dept[["dept_id", "site_id"]], on="dept_id")
hbc = e2.groupby(["Month", "site_id", "handover_band_id"]).size().rename("Handovers").reset_index()
g = grid(Month=MONTHS, site_id=["TGH", "LFH"], handover_band_id=hb.handover_band_id.tolist())
hbc = g.merge(hbc, how="left").fillna({"Handovers": 0})
hbc = hbc.merge(hb, on="handover_band_id")
hbc["Site"] = hbc.site_id.map(SITE_NAME)
hbc = hbc.rename(columns={"handover_band": "Delay Band", "handover_band_id": "Band Order"})
finish(hbc[["Month", "Site", "Delay Band", "Band Order", "Handovers"]], "tb_handover_bands")

# ------------------------------------------------------------------ time in department bands (month x department x band)
tb = rd("dim_time_band")
tbc = ed[ed.time_valid == 1].groupby(["Month", "dept_id", "time_band_id"]).size().rename("Attendances").reset_index()
g = grid(Month=MONTHS, dept_id=dept.dept_id.tolist(), time_band_id=tb.time_band_id.tolist())
tbc = g.merge(tbc, how="left").fillna({"Attendances": 0}).merge(tb, on="time_band_id")
tbc = tbc.merge(dept[["dept_id", "dept_short", "dept_type", "site_id"]], on="dept_id")
tbc["Site"] = tbc.site_id.map(SITE_NAME)
tbc = tbc.rename(columns={"dept_short": "Department", "dept_type": "Dept Type", "time_band": "Time Band", "time_band_id": "Band Order",
                          "Attendances": "Timed Attendances"})
finish(tbc[["Month", "Site", "Department", "Dept Type", "Time Band", "Band Order", "Timed Attendances"]], "tb_time_bands")

# ------------------------------------------------------------------ beds (month x site) + emergency admissions
bd = rd("fact_beds_daily", parse_dates=["date"])
bd["Month"] = bd.date.values.astype("datetime64[M]")
beds = bd.groupby(["Month", "site_id"]).agg(**{
    "Bed Days Available": ("available_beds", "sum"), "Bed Days Occupied": ("occupied_beds", "sum"),
    "Escalation Bed Days": ("escalation_beds", "sum"), "NCTR Patient Days": ("nctr_patients", "sum"),
    "LOS 7 Patient Days": ("los_7plus_patients", "sum"), "LOS 21 Patient Days": ("los_21plus_patients", "sum"),
    "Sitrep Days": ("date", "nunique"), "Electives Cancelled": ("electives_cancelled", "sum")}).reset_index()
sp = rd("fact_spell", parse_dates=["admit_date", "discharge_date"])
sp["Month"] = sp.admit_date.values.astype("datetime64[M]")
nel = sp[sp.admission_method != "Elective"].groupby(["Month", "site_id"]).size().rename("Emergency Admissions").reset_index()
beds = beds.merge(nel, on=["Month", "site_id"], how="left").fillna({"Emergency Admissions": 0})
beds["Days"] = beds.Month.map(mdays)
bcols = [c for c in beds.columns if c not in ("Month", "site_id")]
beds = add_py(beds, ["site_id"], bcols)
beds["Site"] = beds.site_id.map(SITE_NAME)
beds = beds.drop(columns="site_id")
beds = beds[["Month", "Site"] + [c for c in beds.columns if c not in ("Month", "Site")]]
finish(beds, "tb_beds")

bs = rd("fact_beds_specialty_daily", parse_dates=["date"])
bs["Month"] = bs.date.values.astype("datetime64[M]")
bsp = bs.groupby(["Month", "site_id", "specialty"]).agg(**{"Ward Bed Days": ("ward_beds", "sum"), "Occupied Bed Days": ("occupied_beds", "sum"),
                                                           "NCTR Days": ("nctr_patients", "sum")}).reset_index()
bsp = bsp.merge(spec[["specialty", "specialty_short"]], on="specialty")
bsp["Site"] = bsp.site_id.map(SITE_NAME)
bsp = bsp.rename(columns={"specialty_short": "Specialty"})
finish(bsp[["Month", "Site", "Specialty", "Ward Bed Days", "Occupied Bed Days", "NCTR Days"]], "tb_beds_specialty")

# ------------------------------------------------------------------ discharges (month x site x specialty x pathway x weekday), by discharge date
ds = sp[sp.is_discharged == 1].copy()
ds["Month"] = ds.discharge_date.values.astype("datetime64[M]")
ds["dow"] = ds.discharge_date.dt.dayofweek
ds["on"] = (ds.los_days > 0).astype(int)
ds["nel"] = (ds.admission_method != "Elective").astype(int)
ds["noon"] = ds.discharged_before_noon.fillna(0) * ds.on
ds["drd_on"] = ds.drd_recorded * ds.on
ds["dly"] = ds.is_delayed.fillna(0) * ds.drd_recorded
ds["dd"] = ds.delay_days.fillna(0)
ds["nel_los"] = ds.los_days * ds.nel
PATHS = sorted(ds.discharge_pathway.unique())
dg = ds.groupby(["Month", "site_id", "specialty", "discharge_pathway", "dow"]).agg(**{
    "Discharges": ("spell_id", "size"), "Overnight Discharges": ("on", "sum"), "Before Noon": ("noon", "sum"),
    "DRD Overnight": ("drd_on", "sum"), "Delayed": ("dly", "sum"), "Delay Days": ("dd", "sum"),
    "NEL Discharges": ("nel", "sum"), "NEL LOS Days": ("nel_los", "sum")}).reset_index()
g = grid(Month=MONTHS, site_id=["TGH", "LFH"], specialty=spec.specialty.tolist(), discharge_pathway=PATHS, dow=list(range(7)))
dg = g.merge(dg, how="left")
dc = [c for c in dg.columns if c not in ("Month", "site_id", "specialty", "discharge_pathway", "dow")]
dg[dc] = dg[dc].fillna(0)
dg["Weekend Days"] = dg.Month.map(mwe)
dg["Weekday Days"] = dg.Month.map(mdays) - dg["Weekend Days"]
dg = add_py(dg, ["site_id", "specialty", "discharge_pathway", "dow"], dc + ["Weekend Days", "Weekday Days"])
dg["Site"] = dg.site_id.map(SITE_NAME)
dg = dg.merge(spec[["specialty", "specialty_short"]], on="specialty")
DOW = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
dg["Weekday"] = dg.dow.map(lambda i: f"{i + 1} {DOW[i]}")
dg["Day Type"] = np.where(dg.dow >= 5, "Weekend", "Weekday")
dg = dg.rename(columns={"specialty_short": "Specialty", "discharge_pathway": "Pathway"}).drop(columns=["site_id", "specialty", "dow"])
fy = dg[dg.Month.map(FY) == FY_LAST]
los = fy.groupby("Specialty")[["NEL LOS Days", "NEL Discharges"]].sum()
los = los["NEL LOS Days"] / los["NEL Discharges"]
dly = fy.groupby("Pathway")[["Delay Days", "Delayed"]].sum()
dly = (dly["Delay Days"] / dly.Delayed.replace(0, np.nan)).dropna()
dg["Specialty Highlight"] = np.where(dg.Specialty == los.idxmax(), "Longest stays", "Other specialties")
dg["Pathway Highlight"] = np.where(dg.Pathway == dly.idxmax(), "Longest delay", "Other pathways")
lead = ["Month", "Site", "Specialty", "Pathway", "Weekday", "Day Type", "Specialty Highlight", "Pathway Highlight"]
dg = dg[lead + [c for c in dg.columns if c not in lead]]
finish(dg, "tb_discharge")

# ------------------------------------------------------------------ RTT (month x treatment function)
rtt = rd("fact_rtt_monthly", parse_dates=["month_start"]).rename(columns={
    "month_start": "Month", "treatment_function": "Treatment Function", "incomplete_pathways": "Incomplete Pathways",
    "within_18_weeks": "Within 18 Weeks", "over_52_weeks": "Over 52 Weeks", "over_65_weeks": "Over 65 Weeks"})
rtt = rtt[["Month", "Treatment Function", "Incomplete Pathways", "Within 18 Weeks", "Over 52 Weeks", "Over 65 Weeks"]]
rtt = add_py(rtt, ["Treatment Function"], ["Incomplete Pathways", "Within 18 Weeks", "Over 52 Weeks"])
lr = rtt[rtt.Month == MONTHS[-1]].set_index("Treatment Function")
lr = lr["Within 18 Weeks"] / lr["Incomplete Pathways"]
rtt["Function Highlight"] = np.where(rtt["Treatment Function"] == lr.idxmin(), "Lowest", "Other specialties")
finish(rtt, "tb_rtt")

# ------------------------------------------------------------------ what-if (beds released x site, latest financial year to date)
wi = rd("fact_whatif", parse_dates=["month_start"]).rename(columns={"month_start": "Month"})
fy_last = FY[MONTHS[-1]]
wi = wi[wi.Month.map(FY) == fy_last]
w = wi.groupby("beds_released")[["t1_valid", "t1_within_pred", "t1_over12_pred", "occupied_bed_days_pred", "available_bed_days",
                                 "handover_lost_hours_pred", "t3n", "t3w"]].sum().reset_index()
base = w.iloc[0]
w = pd.DataFrame({
    "Beds Released": w.beds_released, "Scenario": w.beds_released.map(lambda k: f"+{k} beds" if k else "Actual"),
    "Scenario Type": np.where(w.beds_released == 0, "Actual", np.where(w.beds_released.isin([40, 80, 120]), "Key scenario", "Other")),
    "Four Hour All": (w.t1_within_pred + w.t3w) / (w.t1_valid + w.t3n), "Four Hour Type 1": w.t1_within_pred / w.t1_valid,
    "Twelve Hour Type 1": w.t1_over12_pred / w.t1_valid, "Occupancy": w.occupied_bed_days_pred / w.available_bed_days,
    "Handover Hours Lost": w.handover_lost_hours_pred})
w["Four Hour Change Pts"] = (w["Four Hour All"] - w["Four Hour All"].iloc[0]) * 100
w["Hours Lost Saved"] = w["Handover Hours Lost"].iloc[0] - w["Handover Hours Lost"]
w["Period"] = fy_last + " year to date"
w["Month"] = MONTHS[-1]
finish(w, "tb_whatif")
ML = [("4-hour", "Four Hour All", "p"), ("Type 1", "Four Hour Type 1", "p"), ("12-hour", "Twelve Hour Type 1", "p"),
      ("Occupancy", "Occupancy", "p"), ("Hours lost", "Handover Hours Lost", "n")]
rows = []
for _, r in w[w["Beds Released"] % 20 == 0].iterrows():   # 7 rows (0, 20 ... 120) so each row keeps >= 20 px in Tableau
    for i, (lab, col, kind) in enumerate(ML):
        v = r[col]
        rows.append({"Beds Released": r["Beds Released"], "Scenario": r.Scenario, "Scenario Type": r["Scenario Type"], "Metric": lab,
                     "Metric Order": i + 1, "Value Label": f"{v * 100:.1f}%" if kind == "p" else f"{v:,.0f}", "Month": r.Month})
finish(pd.DataFrame(rows), "tb_whatif_long")

# ------------------------------------------------------------------ scorecard snapshot (latest month, trust) - from Python so both tools agree
tg = rd("ref_targets")
lmth = MONTHS[-1]
L = ae[ae.Month == lmth]
T1 = L[L["Dept Type"] == "Type 1 ED"]
B = beds[beds.Month == lmth]
D = dg[dg.Month == lmth]
R = rtt[rtt.Month == lmth]
act = {1: L["Within 4h"].sum() / L.Timed.sum(), 2: T1["Within 4h"].sum() / T1.Timed.sum(), 3: T1["Over 12h"].sum() / T1.Timed.sum(),
       4: L["Handover Minutes"].sum() / L.Handovers.sum(), 5: L["Handover Over 45"].sum() / L.Handovers.sum(),
       6: B["Bed Days Occupied"].sum() / B["Bed Days Available"].sum(), 7: B["NCTR Patient Days"].sum() / B["Bed Days Occupied"].sum(),
       8: D["Before Noon"].sum() / D["Overnight Discharges"].sum(), 9: R["Within 18 Weeks"].sum() / R["Incomplete Pathways"].sum()}
rows = []
for _, r in tg.iterrows():
    k = int(r.kpi_order)
    a, t = act[k], r.target
    gap = (a - t if r.polarity == "Higher" else t - a) * (1 if k == 4 else 100)
    status = "On target" if gap >= 0 else ("Close" if gap >= -(10 if k == 4 else 3) else "Off target")   # same rule as DAX [Scorecard Status]
    fmt = (lambda x: f"{x:.1f} min") if k == 4 else (lambda x: f"{x * 100:.1f}%")
    rows.append({"KPI Order": k, "KPI": r.kpi, "Actual": fmt(a), "Target": ("0%" if k == 5 else (f"{t:.0f} min" if k == 4 else f"{t * 100:.0f}%")),
                 "Status": status, "Gap": round(gap, 1), "Month": lmth})
finish(pd.DataFrame(rows), "tb_scorecard")
