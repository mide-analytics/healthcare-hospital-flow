"""Exploratory analysis, calibration checks against NHS England statistics, the occupancy -> performance model and the
what-if scenario table.

Outputs: reports/findings.json (every number quoted on the dashboards and in the docs), reports/figures/*.png,
reports/calibration.md, data/processed/fact_whatif.csv (beds-released scenarios, used by Power BI and Tableau).
SYNTHETIC DATA - fictional trust.
"""
import json
import os

import matplotlib
import numpy as np
import pandas as pd

import config as C

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

P = lambda n: os.path.join(C.PROC, n + ".csv")  # noqa: E731
FIG = os.path.join(C.REPORTS, "figures")
os.makedirs(FIG, exist_ok=True)
NHS_BLUE, DARK, LIGHT, GREY, RED, GREEN = "#005EB8", "#003087", "#41B6E6", "#768692", "#DA291C", "#009639"

a = pd.read_csv(P("fact_ed_attendance"), parse_dates=["arrival_date"])
dept = pd.read_csv(P("dim_department"))
a = a.merge(dept[["dept_id", "site_id", "dept_type"]], on="dept_id")
a["t1"] = a.dept_type.eq("Type 1 ED")
a["month"] = a.arrival_date.dt.to_period("M")
a["fy"] = np.where(a.arrival_date.dt.month >= 4, a.arrival_date.dt.year, a.arrival_date.dt.year - 1)
a["adm"] = a.disposition.eq("Admitted")
v = a[a.time_valid == 1]
s = pd.read_csv(P("fact_spell"), parse_dates=["admit_date", "discharge_date"])
b = pd.read_csv(P("fact_beds_daily"), parse_dates=["date"])
b["fy"] = np.where(b.date.dt.month >= 4, b.date.dt.year, b.date.dt.year - 1)
b["month"] = b.date.dt.to_period("M")
rtt = pd.read_csv(P("fact_rtt_monthly"), parse_dates=["month_start"])
nb = pd.read_csv(P("dim_neighbourhood"))
FYL = {2024: "2024/25", 2025: "2025/26", 2026: "2026/27 YTD"}
F = {}


def r(x, d=4):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), d)


def four(df):
    return df.within_4h.sum() / len(df) if len(df) else np.nan


# ------------------------------------------------------------------ A&E headline
F["fy"] = {}
for fy, lab in FYL.items():
    vf, vt = v[v.fy == fy], v[(v.fy == fy) & v.t1]
    bf = b[b.fy == fy]
    h = a[(a.fy == fy) & (a.handover_valid == 1)]
    F["fy"][lab] = {
        "att_per_day": r(len(a[a.fy == fy]) / a[a.fy == fy].arrival_date.nunique(), 1),
        "four_hour_all": r(four(vf)), "four_hour_t1": r(four(vt)), "twelve_hour_t1": r(vt.over_12h.mean()),
        "admitted_4h_t1": r(four(vt[vt.adm])), "non_admitted_4h_t1": r(four(vt[~vt.adm])),
        "handover_mean": r(h.handover_min.mean(), 1), "handover_over45": r((h.handover_min > 45).mean()),
        "handover_over60": r((h.handover_min > 60).mean()), "handover_within15": r((h.handover_min <= 15).mean()),
        "handover_hours_lost_per_month": r(h.handover_lost_min.sum() / 60 / h.month.nunique(), 0),
        "occupancy": r(bf.occupied_beds.sum() / bf.available_beds.sum()),
        "nctr_per_day": r(bf.groupby("date").nctr_patients.sum().mean(), 1),
        "nctr_share": r(bf.nctr_patients.sum() / bf.occupied_beds.sum()),
        "long_stay21_per_day": r(bf.groupby("date").los_21plus_patients.sum().mean(), 1),
        "dta_12h_per_month": r(a[(a.fy == fy) & (a.dta_over_12h == 1)].shape[0] / a[a.fy == fy].month.nunique(), 0),
    }
mon = v.groupby("month").apply(four)
mon_t1 = v[v.t1].groupby("month").apply(four)
F["mar26_four_hour_all"] = r(mon[pd.Period("2026-03")])
F["latest_month"] = "Oct 2026"
F["oct26_four_hour_all"] = r(mon[pd.Period("2026-10")])
F["oct25_four_hour_all"] = r(mon[pd.Period("2025-10")])
F["oct26_four_hour_t1"] = r(mon_t1[pd.Period("2026-10")])
F["best_month"] = str(mon.idxmax())
F["best_month_value"] = r(mon.max())
F["worst_month"] = str(mon.idxmin())
F["worst_month_value"] = r(mon.min())
F["gap_to_82"] = r(0.82 - F["fy"]["2026/27 YTD"]["four_hour_all"])
site_fy = v[(v.fy == 2026) & v.t1].groupby("site_id").apply(four)
F["t1_4h_by_site_fy2627"] = {k: r(x) for k, x in site_fy.items()}
by_dept = v[v.fy == 2026].groupby("dept_id").apply(four)
F["four_hour_by_dept_fy2627"] = {k: r(x) for k, x in by_dept.items()}
hr = v[(v.fy == 2026) & v.t1].groupby("arrival_hour").apply(four)
F["worst_arrival_hour"] = int(hr.idxmin())
F["worst_arrival_hour_value"] = r(hr.min())
F["best_arrival_hour"] = int(hr.idxmax())
F["best_arrival_hour_value"] = r(hr.max())
ag = v[(v.fy == 2026) & v.t1].groupby("age_band").apply(four)
F["t1_4h_by_age_fy2627"] = {k: r(x) for k, x in ag.items()}
tw = v[(v.fy == 2026) & v.t1]
F["t1_12h_share_admitted_fy2627"] = r(tw[tw.adm].over_12h.mean())
F["t1_12h_admitted_share_of_breaches"] = r(tw[tw.adm].over_12h.sum() / tw.over_12h.sum())
F["lwbs_t1_fy2627"] = r(a[(a.fy == 2026) & a.t1].disposition.eq("Left before treatment").mean())
F["amb_share_t1"] = r(a[a.t1].arrival_mode.eq("Ambulance").mean())
F["admission_rate_t1"] = r(a[a.t1].adm.mean())

# ambulance
h = a[a.handover_valid == 1]
hs = h[h.fy == 2026].groupby("site_id").handover_min.mean()
F["handover_mean_by_site_fy2627"] = {k: r(x, 1) for k, x in hs.items()}
hh = h[h.fy == 2026].groupby("arrival_hour").handover_lost_min.sum() / 60
F["handover_peak_hour"] = int(hh.idxmax())
pre_r2r = h[(h.arrival_date >= "2024-04-01") & (h.arrival_date < "2024-11-01")]
post_r2r = h[(h.arrival_date >= "2024-11-01") & (h.arrival_date < "2025-06-01")]
F["over60_pre_r2r"] = r((pre_r2r.handover_min > 60).mean())
F["over60_post_r2r"] = r((post_r2r.handover_min > 60).mean())

# beds / discharge, before vs after the hub (12 months each side, same seasons)
pre = (b.date >= "2024-10-01") & (b.date < "2025-10-01")
post = (b.date >= "2025-10-01") & (b.date < "2026-10-01")
F["hub"] = {}
for lab, msk_b, lo, hi in (("before", pre, "2024-10-01", "2025-10-01"), ("after", post, "2025-10-01", "2026-10-01")):
    bb = b[msk_b]
    ss = s[(s.discharge_date >= lo) & (s.discharge_date < hi) & (s.is_discharged == 1)]
    nel = ss[ss.admission_method != "Elective"]
    wk = ss[ss.los_days > 0].copy()
    wk["dow"] = wk.discharge_date.dt.dayofweek
    per_dow = wk.groupby("dow").size() / wk.groupby("dow").discharge_date.nunique()
    vv = v[(v.arrival_date >= lo) & (v.arrival_date < hi)]
    F["hub"][lab] = {
        "nctr_per_day": r(bb.groupby("date").nctr_patients.sum().mean(), 1),
        "nctr_share": r(bb.nctr_patients.sum() / bb.occupied_beds.sum()),
        "occupancy": r(bb.occupied_beds.sum() / bb.available_beds.sum()),
        "delay_bed_days_per_month": r(ss.delay_days.sum() / 12, 0),
        "mean_delay_delayed": r(ss[ss.is_delayed == 1].delay_days.mean(), 1),
        "share_delayed": r(ss[ss.drd_recorded == 1].is_delayed.mean()),
        "before_noon": r(ss[ss.los_days > 0].discharged_before_noon.mean()),
        "weekend_ratio": r(per_dow[[5, 6]].mean() / per_dow[[0, 1, 2, 3, 4]].mean()),
        "nel_mean_los": r(nel.los_days.mean(), 2),
        "nel_los_excl_zero": r(nel[nel.los_days > 0].los_days.mean(), 2),
        "four_hour_all": r(four(vv)), "four_hour_t1": r(four(vv[vv.t1])), "twelve_hour_t1": r(vv[vv.t1].over_12h.mean()),
        "escalation_beds_per_day": r(bb.groupby("date").escalation_beds.sum().mean(), 1),
    }
occ_site = b[b.fy == 2026].groupby("site_id").apply(lambda x: x.occupied_beds.sum() / x.available_beds.sum())
F["occupancy_by_site_fy2627"] = {k: r(x) for k, x in occ_site.items()}
mo = b.groupby("month").apply(lambda x: x.occupied_beds.sum() / x.available_beds.sum())
F["months_over_92"] = int((mo > 0.92).sum())
F["months_total"] = int(len(mo))
F["peak_occupancy_month"] = str(mo.idxmax())
F["peak_occupancy_value"] = r(mo.max())
F["electives_cancelled_bed_pressure"] = int(b.electives_cancelled.sum())
F["electives_cancelled_winter2425"] = int(b[(b.date >= "2024-12-01") & (b.date < "2025-03-01")].electives_cancelled.sum())
sd = s[(s.is_discharged == 1) & (s.discharge_date >= "2026-04-01")]
F["path_delay_mean_fy2627"] = {k: r(x, 1) for k, x in sd[sd.is_delayed == 1].groupby("discharge_pathway").delay_days.mean().items()}
F["path_share_of_delay_days_fy2627"] = {k: r(x) for k, x in (sd.groupby("discharge_pathway").delay_days.sum() / sd.delay_days.sum()).items()}
los_spec = s[(s.is_discharged == 1) & (s.admission_method != "Elective") & (s.discharge_date >= "2026-04-01")].groupby("specialty").los_days.mean()
F["longest_los_specialty"] = los_spec.idxmax()
F["longest_los_value"] = r(los_spec.max(), 1)
F["readmit_30d"] = r(s[s.admission_method != "Elective"].readmitted_30d.mean())
F["drd_completeness"] = r(s[(s.is_discharged == 1) & (s.discharge_pathway != "Died in hospital")].drd_recorded.mean())

# RTT headline
rt = rtt.groupby("month_start")[["incomplete_pathways", "within_18_weeks", "over_52_weeks", "over_65_weeks", "over_78_weeks"]].sum()
rt["p18"] = rt.within_18_weeks / rt.incomplete_pathways
F["rtt"] = {"latest_list": int(rt.incomplete_pathways.iloc[-1]), "latest_18w": r(rt.p18.iloc[-1]),
            "mar26_18w": r(rt.loc["2026-03-01", "p18"]), "apr24_18w": r(rt.p18.iloc[0]),
            "latest_52w": int(rt.over_52_weeks.iloc[-1]), "latest_52w_share": r(rt.over_52_weeks.iloc[-1] / rt.incomplete_pathways.iloc[-1]),
            "latest_65w": int(rt.over_65_weeks.iloc[-1]), "apr24_52w": int(rt.over_52_weeks.iloc[0])}
rs = rtt[rtt.month_start == rtt.month_start.max()].assign(p=lambda x: x.within_18_weeks / x.incomplete_pathways)
F["rtt_worst_specialty"] = rs.sort_values("p").treatment_function.iloc[0]
F["rtt_worst_value"] = r(rs.p.min())

# neighbourhoods / inequalities (feeds dashboard C later)
att_n = a[a.fy == 2026].groupby("nbh_code").size().rename("att").reset_index().merge(nb, on="nbh_code")
att_n = att_n[att_n.population > 0]
months_2627 = a[a.fy == 2026].month.nunique()
att_n["rate"] = att_n.att / att_n.population * 1000 * 12 / months_2627
core = att_n[att_n.core20.str.startswith("Core20")]
oth = att_n[~att_n.core20.str.startswith("Core20")]
F["core20_att_rate"] = r(core.att.sum() / core.population.sum() * 1000 * 12 / months_2627, 0)
F["other_att_rate"] = r(oth.att.sum() / oth.population.sum() * 1000 * 12 / months_2627, 0)
F["highest_rate_neighbourhood"] = att_n.sort_values("rate").neighbourhood.iloc[-1]

# ------------------------------------------------------------------ occupancy -> performance model (daily, per acute site)
day = v[v.t1].groupby(["arrival_date", "site_id"]).agg(n=("within_4h", "size"), w=("within_4h", "sum"), o12=("over_12h", "sum")).reset_index()
ho = h.groupby(["arrival_date", "site_id"]).agg(lost=("handover_lost_min", "sum"), arr=("handover_min", "size")).reset_index()
day = day.merge(ho, on=["arrival_date", "site_id"], how="left")
day = day.merge(b.rename(columns={"date": "arrival_date"})[["arrival_date", "site_id", "occupied_beds", "available_beds", "nctr_patients"]],
                on=["arrival_date", "site_id"])
day["occ"] = day.occupied_beds / day.available_beds
day["post"] = (day.arrival_date >= C.SDEC_EXPANSION).astype(float)
day["wkend"] = (day.arrival_date.dt.dayofweek >= 5).astype(float)


def logit(p):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def expit(x):
    return 1 / (1 + np.exp(-x))


MODEL = {}
for site_id, g in day.groupby("site_id"):
    X = np.column_stack([np.ones(len(g)), g.occ, g.post, g.wkend])
    coefs = {}
    for key, y, w in (("t1_4h", logit(g.w / g.n), g.n), ("t1_12h", logit(g.o12 / g.n), g.n),
                      ("hand_lost", np.log(g.lost / g.arr + 0.5), g.arr.fillna(1))):
        W = np.sqrt(w.to_numpy())
        beta, *_ = np.linalg.lstsq(X * W[:, None], y.to_numpy() * W, rcond=None)
        coefs[key] = beta.tolist()
    MODEL[site_id] = coefs
F["model"] = {k: {kk: [round(x, 4) for x in vv] for kk, vv in m_.items()} for k, m_ in MODEL.items()}
# marginal effect at 93% occupancy (pts of type 1 4-hour per 1 pt occupancy)
mid = day[day.site_id == "TGH"]
p0 = (mid.w / mid.n).mean()
F["t1_4h_pts_per_occ_pt"] = r(MODEL["TGH"]["t1_4h"][1] * p0 * (1 - p0) / 100, 3)

# ------------------------------------------------------------------ what-if: release NCTR beds (fact_whatif)
share = b[b.fy == 2026].groupby("site_id").nctr_patients.mean()
share = share / share.sum()
t3 = v[~v.t1].groupby([v[~v.t1].arrival_date.dt.to_period("M"), "site_id"]).agg(t3n=("within_4h", "size"), t3w=("within_4h", "sum")).reset_index()
rows = []
for k in range(0, 130, 10):
    dd = day.copy()
    dd["k"] = np.minimum(np.round(k * dd.site_id.map(share)), dd.nctr_patients)
    dd["occ_s"] = (dd.occupied_beds - dd.k) / dd.available_beds
    for site_id, g in dd.groupby("site_id"):
        m_ = MODEL[site_id]
        p = (g.w / g.n).clip(1e-4, 1 - 1e-4)
        p_s = expit(logit(p) + m_["t1_4h"][1] * (g.occ_s - g.occ))
        q = (g.o12 / g.n).clip(1e-4, 1 - 1e-4)
        q_s = expit(logit(q) + m_["t1_12h"][1] * (g.occ_s - g.occ))
        l_s = g.lost.fillna(0) * np.exp(m_["hand_lost"][1] * (g.occ_s - g.occ))
        g = g.assign(w_s=p_s * g.n, o12_s=q_s * g.n, lost_s=l_s, month=g.arrival_date.dt.to_period("M"),
                     occ_bd=g.occupied_beds, occ_bd_s=g.occupied_beds - g.k)
        agg = g.groupby("month").agg(t1_valid=("n", "sum"), t1_within_actual=("w", "sum"), t1_within_pred=("w_s", "sum"),
                                     t1_over12_actual=("o12", "sum"), t1_over12_pred=("o12_s", "sum"),
                                     occupied_bed_days=("occ_bd", "sum"), occupied_bed_days_pred=("occ_bd_s", "sum"),
                                     available_bed_days=("available_beds", "sum"), handover_lost_hours_actual=("lost", "sum"),
                                     handover_lost_hours_pred=("lost_s", "sum")).reset_index()
        agg["handover_lost_hours_actual"] /= 60
        agg["handover_lost_hours_pred"] /= 60
        agg["site_id"] = site_id
        agg["beds_released"] = k
        rows.append(agg)
    # type 3 (UTC) rows are unaffected by beds; written once per scenario so 'all types' sums work
    t3k = t3.rename(columns={"arrival_date": "month"}).copy()
    t3k["beds_released"] = k
    rows.append(t3k)
wf = pd.concat(rows, ignore_index=True)
wf = wf.groupby(["beds_released", "month", "site_id"], as_index=False).sum(numeric_only=True)
wf["month_start"] = wf.month.dt.start_time.dt.date
wf = wf.drop(columns="month")
num = [c for c in wf.columns if c not in ("beds_released", "month_start", "site_id")]
wf[num] = wf[num].round(2)
wf = wf[["beds_released", "month_start", "site_id"] + num]
wf.to_csv(P("fact_whatif"), index=False)
fy27 = wf[pd.to_datetime(wf.month_start) >= "2026-04-01"].groupby("beds_released").sum(numeric_only=True)
fy27["all4"] = (fy27.t1_within_pred + fy27.t3w) / (fy27.t1_valid + fy27.t3n)
fy27["occ"] = fy27.occupied_bed_days_pred / fy27.available_bed_days
F["whatif"] = {int(k): {"four_hour_all": r(x.all4), "four_hour_t1": r(x.t1_within_pred / x.t1_valid),
                        "twelve_hour_t1": r(x.t1_over12_pred / x.t1_valid), "occupancy": r(x.occ),
                        "handover_hours_lost_per_month": r(x.handover_lost_hours_pred / 7, 0)} for k, x in fy27.iterrows()}
F["beds_for_92"] = int(next((k for k, x in fy27.iterrows() if x.occ <= 0.92), 130))
print(f"what-if rows: {len(wf):,}")

# ------------------------------------------------------------------ calibration vs NHS England
fy = F["fy"]["2026/27 YTD"]
CAL = [
    ("4-hour, all types (Oct 2026)", F["oct26_four_hour_all"], 0.740, "A&E Attendances & Emergency Admissions, Oct 2026: 74.0%"),
    ("4-hour, Type 1 (Oct 2026)", F["oct26_four_hour_t1"], 0.601, "Same publication: 60.1%"),
    ("Admitted from Type 1/2 (share)", F["admission_rate_t1"], 0.188, "ECDS Oct 2026: 18.8% admitted"),
    ("12 hours from arrival, Type 1 (FY26/27 YTD)", fy["twelve_hour_t1"], 0.107, "ECDS Oct 2026: 10.7% of Type 1 & 2"),
    ("Admitted within 4 h, Type 1 (FY26/27 YTD)", fy["admitted_4h_t1"], 0.289, "ECDS Oct 2026: 28.9%"),
    ("Non-admitted within 4 h, Type 1 (FY26/27 YTD)", fy["non_admitted_4h_t1"], 0.663, "ECDS Oct 2026: 66.3%"),
    ("Mean ambulance handover, min (FY26/27 YTD)", fy["handover_mean"], 32.2, "AQI Oct 2026: 32:11 mean"),
    ("G&A occupancy (FY26/27 YTD)", fy["occupancy"], 0.909, "KH03 Q1 2026/27: 90.9%"),
    ("NCTR share of occupied beds (FY26/27 YTD)", fy["nctr_share"], 0.13, "Discharge sitrep Sep 2026: ~13,647 / ~103k beds"),
    ("RTT within 18 weeks (latest)", F["rtt"]["latest_18w"], 0.658, "RTT Sep 2026: 65.8%"),
    ("RTT over 52 weeks, share (latest)", F["rtt"]["latest_52w_share"], 116353 / 7.4e6, "RTT Sep 2026: 116,353 of 7.4m"),
]
F["calibration"] = [{"metric": m_, "trust": r(t), "england": r(e), "source": s_} for m_, t, e, s_ in CAL]
with open(os.path.join(C.REPORTS, "calibration.md"), "w") as fh:
    fh.write("| Metric | Thamesbrook (synthetic) | England (published) | Source |\n|---|---:|---:|---|\n")
    for m_, t, e, s_ in CAL:
        fmt = (lambda x: f"{x:.1f}") if e > 1 else (lambda x: f"{x * 100:.1f}%")
        fh.write(f"| {m_} | {fmt(t)} | {fmt(e)} | {s_} |\n")
with open(os.path.join(C.REPORTS, "findings.json"), "w") as fh:
    json.dump(F, fh, indent=1)

# ------------------------------------------------------------------ figures
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False, "font.size": 9})
fig, ax = plt.subplots(figsize=(9, 3.6))
x = mon.index.to_timestamp()
ax.plot(x, mon.values * 100, color=NHS_BLUE, lw=2.2, label="4-hour, all types")
ax.plot(x, mon_t1.values * 100, color=LIGHT, lw=2, label="4-hour, Type 1")
traj = pd.read_csv(P("ref_trajectory"), parse_dates=["month_start"])
ax.plot(traj.month_start, traj.four_hour_trajectory * 100, color=GREY, ls="--", lw=1.4, label="Trajectory (78% Mar-26, 82% Mar-27)")
ax.axvline(pd.Timestamp(C.HUB_GO_LIVE), color=DARK, lw=0.8, ls=":")
ax.text(pd.Timestamp(C.HUB_GO_LIVE), 52, " Transfer of Care Hub", color=DARK, fontsize=8)
ax.set_ylabel("% within 4 hours")
ax.legend(frameon=False, fontsize=8, ncol=3, loc="lower right")
ax.set_title("Thamesbrook UH (synthetic): 4-hour performance", loc="left", color=DARK)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig1_four_hour_trend.png"), dpi=150)
plt.close(fig)
fig, ax = plt.subplots(figsize=(6, 4))
mm = day.assign(m=day.arrival_date.dt.to_period("M")).groupby(["m", "site_id"]).agg(w=("w", "sum"), n=("n", "sum"), o=("occupied_beds", "sum"),
                                                                                   av=("available_beds", "sum")).reset_index()
for sid, col in (("TGH", NHS_BLUE), ("LFH", LIGHT)):
    g = mm[mm.site_id == sid]
    ax.scatter(g.o / g.av * 100, g.w / g.n * 100, color=col, s=22, label=sid)
ax.axvline(92, color=GREY, ls="--", lw=1)
ax.set_xlabel("G&A bed occupancy (%)")
ax.set_ylabel("Type 1 4-hour (%)")
ax.legend(frameon=False)
ax.set_title("Monthly: higher occupancy, lower 4-hour performance", loc="left", color=DARK, fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig2_occupancy_vs_4h.png"), dpi=150)
plt.close(fig)
fig, ax = plt.subplots(figsize=(9, 3.4))
nm = b.groupby("date").nctr_patients.sum().rolling(7).mean()
ax.plot(nm.index, nm.values, color=NHS_BLUE)
ax.axvline(pd.Timestamp(C.HUB_GO_LIVE), color=DARK, lw=0.8, ls=":")
ax.set_title("Patients with no criteria to reside (7-day average)", loc="left", color=DARK)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig3_nctr.png"), dpi=150)
plt.close(fig)
ks = sorted(F["whatif"])
fig, ax = plt.subplots(figsize=(6, 3.4))
ax.plot(ks, [F["whatif"][k]["four_hour_all"] * 100 for k in ks], color=NHS_BLUE, marker="o")
ax.axhline(82, color=GREY, ls="--")
ax.set_xlabel("NCTR beds released (trust)")
ax.set_ylabel("4-hour all types, FY26/27 YTD (%)")
ax.set_title("What-if: releasing delayed-discharge beds", loc="left", color=DARK, fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig4_whatif.png"), dpi=150)
plt.close(fig)
print(json.dumps({k: F[k] for k in ("fy", "hub", "whatif", "beds_for_92", "t1_4h_pts_per_occ_pt")}, indent=0)[:4000])
