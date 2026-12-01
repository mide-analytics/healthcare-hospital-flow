"""Generate the SYNTHETIC hospital-flow dataset (ECDS-style A&E attendances, ambulance handovers, inpatient spells,
bed sitrep, RTT headline) for the fictional Thamesbrook University Hospitals NHS Foundation Trust.

Design: a day-by-day flow simulation. Each morning the G&A bed occupancy of each acute site is the result of every
earlier admission and its length of stay (medical LOS + discharge delay after the discharge-ready date). That occupancy
drives exit block in the ED (decision-to-admit waits), ED crowding (non-admitted waits, left-before-treatment) and
ambulance handover delays. Interventions change the mechanism, not the outcome directly:
  * 1 Nov 2024  45-minute ambulance 'release to respond' protocol (caps the handover tail)
  * 1 Oct 2025  Transfer of Care Hub + discharge-to-assess (shorter and fewer post-DRD delays, more pre-noon and
                weekend discharges) and SDEC extended at Thamesbrook General (fewer ED admissions, more direct SDEC)
Outputs data/raw/*.csv.gz with deliberately injected data-quality issues (duplicates, missing timestamps, clock
errors, unknown postcodes) that scripts/clean_transform.py detects and fixes.
SYNTHETIC DATA - fictional trust, no real patients.
"""
import gzip
import os

import numpy as np
import pandas as pd

import config as C

rng = np.random.default_rng(C.SEED)
os.makedirs(C.RAW, exist_ok=True)

START, END = pd.Timestamp(C.START), pd.Timestamp(C.END)
SIM0 = START - pd.Timedelta(days=C.WARMUP_DAYS)
DAYS = pd.date_range(SIM0, END + pd.Timedelta(days=1))
ND = len(DAYS)
HUB = pd.Timestamp(C.HUB_GO_LIVE)
R2R = pd.Timestamp(C.R2R_GO_LIVE)
SDEC = pd.Timestamp(C.SDEC_EXPANSION)
BH = set(pd.to_datetime(C.BANK_HOLIDAYS))
AGES = C.AGE_BANDS
SPEC = [s[0] for s in C.SPECIALTIES]
SPEC_W = np.array([s[3] for s in C.SPECIALTIES], dtype=float)            # spec x age
SPEC_W = SPEC_W / SPEC_W.sum(axis=0, keepdims=True)
SPEC_LOS = np.array([s[4] for s in C.SPECIALTIES])
BED_SITES = ["TGH", "LFH"]
CORE = {s[0]: s[6] for s in C.SITES}
ESC_CAP = {"TGH": 40, "LFH": 24}
BED_CUT = pd.Timestamp("2026-04-01")      # temporary ward decommissioned after the hub reduced delays
CUT = {"TGH": 18, "LFH": 8}

# ------------------------------------------------------------------ neighbourhoods (fictional names, real-ish geography)
_PRE = ["Abbots", "Ash", "Beech", "Bramble", "Brook", "Castle", "Church", "Cold", "Elm", "Fern", "Hazel", "Holly",
        "Kings", "Lark", "Linden", "Mill", "Oak", "Orchard", "Pond", "Queens", "Rook", "Sedge", "Thorn", "Willow"]
_SUF = ["mead", "field", "ley", "wick", "bridge", "ford", "hurst", "combe", "dene", "stead", "worth", "gate"]


def neighbourhoods():
    centres = {"TGH": (51.4560, -0.9710), "LFH": (51.4010, -1.3230), "FCH": (51.5420, -1.1450)}
    counts = {"TGH": 16, "LFH": 12, "FCH": 8}
    rows, used = [], set()
    k = 0
    for site, n in counts.items():
        la0, lo0 = centres[site]
        for j in range(n):
            while True:
                nm = rng.choice(_PRE) + rng.choice(_SUF)
                if nm not in used:
                    used.add(nm)
                    break
            r = 0.02 + 0.11 * rng.random() ** 0.8
            ang = rng.random() * 2 * np.pi
            urban = r < 0.06
            # deprivation: urban cores more deprived; national IMD deciles (1 = most deprived 10% in England)
            dec = int(np.clip(round(rng.normal(4.2 if urban else 7.0, 2.0)), 1, 10))
            pop = int(rng.normal(14500 if urban else 9800, 2400))
            k += 1
            rows.append((f"N{k:02d}", nm, site, round(la0 + r * np.sin(ang) * 0.75, 4), round(lo0 + r * np.cos(ang) * 1.2, 4),
                         pop, dec, "Urban" if urban else "Town & rural"))
    df = pd.DataFrame(rows, columns=["nbh_code", "neighbourhood", "home_site", "latitude", "longitude", "population",
                                     "imd_decile", "settlement"])
    # make sure the Core20 (deciles 1-2) group exists in each catchment
    for site in centres:
        idx = df.index[df.home_site == site][:2]
        df.loc[idx, "imd_decile"] = [1, 2]
    return df


NBH = neighbourhoods()


def nbh_probs(site):
    d = np.hypot((NBH.latitude - {"TGH": 51.4560, "LFH": 51.4010, "FCH": 51.5420}[site]) / 0.75,
                 (NBH.longitude - {"TGH": -0.9710, "LFH": -1.3230, "FCH": -1.1450}[site]) / 1.2)
    w = NBH.population * np.exp(-d / 0.05) * (1 + 0.075 * (10 - NBH.imd_decile))
    return (w / w.sum()).to_numpy()


NBH_P = {s: nbh_probs(s) for s in ("TGH", "LFH", "FCH")}

# ------------------------------------------------------------------ demand profiles
HOUR_ED = np.array([2.6, 2.1, 1.8, 1.5, 1.3, 1.3, 1.6, 2.4, 3.9, 5.3, 6.1, 6.2, 6.0, 5.8, 5.6, 5.5, 5.4, 5.5, 5.6, 5.4,
                    4.9, 4.3, 3.7, 3.1])
AGE_MIX = {"Type 1 ED": np.array([.21, .26, .26, .15, .12]), "Type 3 UTC": np.array([.28, .34, .25, .09, .04])}
AMB_P = np.array([.08, .17, .29, .49, .66])
ADMIT_P = np.array([.085, .07, .165, .325, .465])
DOW_ED = np.array([1.11, 1.01, .98, .97, .98, .95, 1.00])
DOW_UTC = np.array([1.02, .96, .95, .95, .97, 1.08, 1.12])


def hour_profile(open_):
    h = HOUR_ED.copy()
    s, e = open_
    m = np.zeros(24)
    m[s:e] = 1
    h = h * m
    return h / h.sum()


def season(d):
    doy = d.dayofyear
    summer = 1 + 0.045 * np.cos(2 * np.pi * (doy - 190) / 365.25)
    winter = 1 + 0.09 * np.exp(-((((doy + 20) % 365.25) - 20) / 52.0) ** 2)   # peak early January (respiratory/frailty)
    return summer, winter


def growth(d):
    return 1.024 ** ((d - START).days / 365.25)


# ------------------------------------------------------------------ simulation state
n_days = ND + 200
occ_diff = {s: np.zeros(n_days) for s in BED_SITES}
spec_diff = {s: np.zeros((len(SPEC), n_days)) for s in BED_SITES}
nctr_diff = {s: np.zeros(n_days) for s in BED_SITES}
ls7_diff = {s: np.zeros(n_days) for s in BED_SITES}
ls21_diff = {s: np.zeros(n_days) for s in BED_SITES}
spec_nctr_diff = {s: np.zeros((len(SPEC), n_days)) for s in BED_SITES}
occ_run = {s: 0.0 for s in BED_SITES}
# start roughly full so the warm-up converges faster

PATHWAY_P = {  # P0 home no new support, P1 home with support, P2 rehab/community bed, P3 care home
    "18-39": [.95, .04, .01, .00], "40-64": [.88, .08, .03, .01], "65-79": [.71, .17, .08, .04], "80+": [.47, .29, .14, .10]}
DELAY_P = np.array([.078, .40, .56, .64])
DELAY_MEAN = np.array([1.2, 3.9, 7.8, 12.0])

att_rows, spell_rows, site_rows, spec_rows = [], [], [], []
att_id = 0
spell_id = 0
DEPT_HOURS = {d[0]: hour_profile(d[5]) for d in C.DEPTS}


def add_spell(site, d_idx, age_i, method, hour, nbh_idx):
    """Create one inpatient spell; returns the spell record and updates the bed model."""
    global spell_id
    d = DAYS[d_idx]
    post_hub = d >= HUB
    winter = d.month in (12, 1, 2)
    if method == "Elective":
        sp = rng.choice(list(C.ELECTIVE_SPECS), p=np.array(list(C.ELECTIVE_SPECS.values())))
        s_i = SPEC.index(sp)
        med = max(1, int(np.ceil(rng.lognormal(np.log(1.7), 0.6))))
    else:
        s_i = rng.choice(len(SPEC), p=SPEC_W[:, age_i])
        zero_p = 0.47 if method.startswith("Emergency direct") else (0.45 if age_i == 0 else 0.20)
        if rng.random() < zero_p:
            med = 0
        else:
            agef = [0.8, 0.8, 0.9, 1.1, 1.3][age_i]
            med = max(1, int(np.ceil(rng.lognormal(np.log(SPEC_LOS[s_i] * agef), 0.78))))
    ab = AGES[age_i]
    died = (method != "Elective") and rng.random() < (0.035 if age_i == 4 else 0.018 if age_i == 3 else 0.004)
    if age_i == 0 or died or med == 0:
        path = 0 if not died else -1
    else:
        pp = PATHWAY_P[ab] if method != "Elective" else [.93, .05, .02, 0]
        path = rng.choice(4, p=pp)
    delay = 0
    if path >= 0 and med > 0:
        p = DELAY_P[path] * (0.92 if post_hub else 1.0) * (1.10 if winter else 1.0)
        if rng.random() < min(p, 0.97):
            mean = DELAY_MEAN[path] * (0.84 if post_hub else 1.0) * (1.12 if winter else 1.0)
            delay = int(np.ceil(rng.gamma(1.25, mean / 1.25)))
    los = med + delay
    disc = d_idx + los
    # weekend / bank holiday effect: some discharges slip to the next working day (adds delay after DRD)
    if los > 0 and disc < ND:
        dd = DAYS[disc]
        slip_p = (0.22 if post_hub else 0.32)
        if (dd.dayofweek >= 5 or dd in BH) and rng.random() < slip_p:
            shift = 7 - dd.dayofweek if dd.dayofweek >= 5 else 1
            disc += shift
            los += shift
            if path >= 0:
                delay += shift
    noon_p = (0.15 if not post_hub else 0.235) + (0.06 if path == 0 else 0)
    before_noon = int(rng.random() < noon_p) if los > 0 else 0
    readmit = int(rng.random() < [0.06, 0.07, 0.10, 0.14, 0.17][age_i] * (0.93 if post_hub else 1))
    spell_id += 1
    # bed model: occupies 8am snapshots on days admit+1 .. admit+los
    if los > 0:
        occ_diff[site][d_idx + 1] += 1
        occ_diff[site][min(disc + 1, n_days - 1)] -= 1
        spec_diff[site][s_i, d_idx + 1] += 1
        spec_diff[site][s_i, min(disc + 1, n_days - 1)] -= 1
        if delay > 0:
            drd = d_idx + med
            # NCTR at the 8am board round on days drd+1 .. disc (ready, not yet gone)
            nctr_diff[site][drd + 1] += 1
            nctr_diff[site][min(disc + 1, n_days - 1)] -= 1
            spec_nctr_diff[site][s_i, drd + 1] += 1
            spec_nctr_diff[site][s_i, min(disc + 1, n_days - 1)] -= 1
        if los >= 7:
            ls7_diff[site][d_idx + 7] += 1
            ls7_diff[site][min(disc + 1, n_days - 1)] -= 1
        if los >= 21:
            ls21_diff[site][d_idx + 21] += 1
            ls21_diff[site][min(disc + 1, n_days - 1)] -= 1
    pathway = ["Died in hospital", "P0 home (no new support)", "P1 home with support", "P2 rehab / community bed",
               "P3 care home"][path + 1]
    if age_i == 0 and not died:
        pathway = "P0 home (no new support)"
    return (spell_id, site, d_idx, hour, method, ab, SPEC[s_i], med, delay, los, disc, pathway, before_noon, readmit,
            NBH.nbh_code.iat[nbh_idx])


cancel_rows = []
for i, d in enumerate(DAYS[:-1]):
    summer, winter_f = season(d)
    g = growth(d)
    post_hub, post_sdec, post_r2r = d >= HUB, d >= SDEC, d >= R2R
    dow = d.dayofweek
    bh = d in BH
    occ_rate, esc_open, avail, core_d = {}, {}, {}, {}
    for s in BED_SITES:
        occ_run[s] += occ_diff[s][i]
        occ = occ_run[s]
        core = CORE[s] - (CUT[s] if d >= BED_CUT else 0)
        core_d[s] = core
        win = d.month in (11, 12, 1, 2, 3)
        thr = 0.955 * core if win else 0.985 * core
        esc = int(np.clip(occ - thr, 0, ESC_CAP[s]))
        esc_open[s] = esc
        avail[s] = core + esc
        occ_rate[s] = occ / avail[s]
    occ_rate["FCH"] = occ_rate["TGH"]
    # ---------------------------------------------------------- ED / UTC attendances
    for dept, site, dname, dtype, base, open_ in C.DEPTS:
        t1 = dtype == "Type 1 ED"
        dowf = (DOW_ED if t1 else DOW_UTC)[6 if bh else dow]
        lam = base * g * dowf * summer * (1 + (winter_f - 1) * (0.55 if t1 else 0.25))
        # after the UTC-first streaming change (Oct 2025) some minors move from TGH ED to TGH UTC
        if post_sdec and dept == "TGH-ED":
            lam *= 0.955
        if post_sdec and dept == "TGH-UTC":
            lam *= 1.10
        n = rng.poisson(lam)
        if n == 0:
            continue
        mix = AGE_MIX[dtype].copy()
        if t1:
            mix = mix * np.array([1 + (winter_f - 1) * 1.2, 1, 1, 1 + (winter_f - 1) * 1.0, 1 + (winter_f - 1) * 1.6])
        mix /= mix.sum()
        age = rng.choice(5, size=n, p=mix)
        hour = rng.choice(24, size=n, p=DEPT_HOURS[dept])
        minute = rng.integers(0, 60, size=n)
        occ = occ_rate["TGH" if site == "FCH" else site]
        crowd = max(0.0, occ - 0.90)
        if t1:
            amb = rng.random(n) < AMB_P[age]
            ap = ADMIT_P[age] * np.where(amb, 1.45, 0.85) * (1 + (winter_f - 1) * 0.9) / summer ** 1.2
            if post_sdec and site == "TGH":
                ap = ap * 0.93
            admitted = rng.random(n) < np.clip(ap, 0, 0.9)
            transferred = (~admitted) & (rng.random(n) < 0.012)
            lwbs = (~admitted) & (~transferred) & (rng.random(n) < (0.018 + 0.30 * crowd) * np.where(amb, 0.2, 1.0))
            triage = np.where(amb, rng.choice([1, 2, 3, 4], size=n, p=[.03, .27, .55, .15]),
                              rng.choice([2, 3, 4, 5], size=n, p=[.08, .38, .45, .09]))
            hourf = np.where((hour >= 10) & (hour <= 22), 1.12, 0.88)
            site_f = 1.0 if site == "TGH" else 1.10        # Lindenford: smaller medical take, fewer senior decision makers
            # non-admitted: lognormal time to discharge
            med_na = 140 * (0.92 if post_sdec else 1.0) * (1 + 3.2 * crowd) * hourf * site_f * np.where(triage <= 2, 1.25, 1.0) * np.where(age >= 3, 1.18, 1.0)
            t_na = rng.lognormal(np.log(med_na), 0.62)
            t_na = np.where(lwbs, rng.lognormal(np.log(150), 0.5), t_na)
            # admitted: time to decision to admit + exit-block wait that grows with G&A occupancy.
            # A share of admissions (direct to resus/ITU/cath lab or an immediately available bed) is fast-tracked.
            qfast = np.clip(0.44 - 2.4 * max(0.0, occ - 0.88), 0.15, 0.5)
            fast = rng.random(n) < qfast
            to_dta = rng.lognormal(np.log(np.where(fast, 135, 240) * (1 + 1.4 * crowd) * site_f), 0.40)
            m_wait = 500 * np.exp((occ - 0.95) * 8.5)
            dta_wait = np.where(fast, rng.exponential(25, n), rng.gamma(1.6, m_wait / 1.6, n))
            dta_wait = np.where(age == 0, rng.exponential(45, n), dta_wait)       # separate paediatric beds
            total = np.where(admitted, to_dta + dta_wait, t_na)
            # long non-admitted waits (mental health assessment, transport, social care) - the other 12-hour driver
            longwait = (~admitted) & (~lwbs) & (rng.random(n) < 0.029 * (1 + 9 * crowd) * (0.85 if post_hub else 1.0))
            total = np.where(longwait, rng.lognormal(np.log(13 * 60), 0.30, n), total)
            total = np.where(transferred, rng.lognormal(np.log(190), 0.5), total)
            # ambulance handover (arrival to clinical handover)
            hand = np.full(n, np.nan)
            if amb.any():
                hourf2 = np.where((hour[amb] >= 11) & (hour[amb] <= 21), 1.22, 0.82)
                hm = 13.0 * np.exp((occ - 0.90) * 11.0) * hourf2 * (1.08 if site == "LFH" else 1.0) * (0.97 if post_hub else 1.0)
                h = 7 + rng.lognormal(np.log(hm), 0.85)
                if post_r2r:
                    cap = (h > 45) & (rng.random(h.size) < 0.58)
                    h = np.where(cap, 45 + rng.exponential(5.0, h.size), h)
                hand[amb] = h
        else:
            amb = rng.random(n) < 0.008
            admitted = rng.random(n) < 0.006
            transferred = (~admitted) & (rng.random(n) < 0.042)
            lwbs = (~admitted) & (~transferred) & (rng.random(n) < 0.012)
            triage = rng.choice([3, 4, 5], size=n, p=[.12, .62, .26])
            busy = 1 + 0.25 * (lam / base - 1)
            total = rng.lognormal(np.log(74 * busy), 0.55)
            total = np.where(transferred, rng.lognormal(np.log(95), 0.4), total)
            dta_wait = np.zeros(n)
            hand = np.full(n, np.nan)
        disp = np.where(admitted, "Admitted", np.where(transferred, "Transferred", np.where(lwbs, "Left before treatment", "Discharged")))
        nbh = rng.choice(len(NBH), size=n, p=NBH_P[site])
        for j in range(n):
            att_id += 1
            att_rows.append((att_id, dept, i, int(hour[j]), int(minute[j]), int(age[j]), int(triage[j]), bool(amb[j]),
                             disp[j], float(total[j]), float(dta_wait[j]) if admitted[j] else np.nan, float(hand[j]), int(nbh[j])))
        # admitted patients become emergency spells (UTC admissions go to Thamesbrook General)
        bsite = "TGH" if site == "FCH" else site
        for j in np.flatnonzero(admitted):
            dep_day = i + int((hour[j] * 60 + total[j]) // 1440)
            if dep_day < ND - 1:
                spell_rows.append(add_spell(bsite, dep_day, int(age[j]), "Emergency via ED", int(((hour[j] * 60 + total[j]) % 1440) // 60), int(nbh[j])))
    # ---------------------------------------------------------- direct emergency admissions (GP / SDEC) and electives
    for s in BED_SITES:
        base_direct = {"TGH": 17.5, "LFH": 10.5}[s] * g * (1 + (winter_f - 1) * 0.7) * (0.75 if dow >= 5 or bh else 1.08)
        if post_sdec and s == "TGH":
            base_direct *= 1.15
        for _ in range(rng.poisson(base_direct)):
            a = rng.choice(5, p=[.05, .17, .30, .26, .22])
            spell_rows.append(add_spell(s, i, a, "Emergency direct (SDEC/GP)", int(rng.integers(9, 21)), int(rng.choice(len(NBH), p=NBH_P[s]))))
        if dow < 5 and not bh:
            planned = rng.poisson({"TGH": 20.0, "LFH": 12.5}[s] * g)
            cancelled = int(round(planned * 0.30)) if occ_rate[s] > 0.965 else (int(round(planned * 0.08)) if occ_rate[s] > 0.94 else 0)
            for _ in range(planned - cancelled):
                a = rng.choice(5, p=[.02, .15, .38, .32, .13])
                spell_rows.append(add_spell(s, i, a, "Elective", 8, int(rng.choice(len(NBH), p=NBH_P[s]))))
        else:
            planned, cancelled = 0, 0
        # NCTR / long-stay counters advance with the same running sums (computed after the loop)
        site_rows.append((i, s, core_d[s], esc_open[s], occ_run[s], planned, cancelled))

print(f"attendances {len(att_rows):,}  spells {len(spell_rows):,}")

# ------------------------------------------------------------------ assemble daily bed sitrep
def running(arr):
    return np.cumsum(arr)


bed = []
spec_bed = []
for s in BED_SITES:
    occ_c, nctr_c, ls7_c, ls21_c = (running(occ_diff[s]), running(nctr_diff[s]), running(ls7_diff[s]), running(ls21_diff[s]))
    sp_c, spn_c = np.cumsum(spec_diff[s], axis=1), np.cumsum(spec_nctr_diff[s], axis=1)
    for (i, ss, core, esc, occ_r, planned, canc) in [r for r in site_rows if r[1] == s]:
        bed.append((DAYS[i].date(), s, core, esc, int(min(round(occ_c[i]), core + esc)), int(round(nctr_c[i])), int(round(ls7_c[i])), int(round(ls21_c[i])),
                    planned, canc))
        for k, sp in enumerate(SPEC):
            spec_bed.append((DAYS[i].date(), s, sp, int(round(sp_c[k, i])), int(round(spn_c[k, i]))))
bed = pd.DataFrame(bed, columns=["sitrep_date", "site_code", "core_ga_beds", "escalation_beds_open", "ga_beds_occupied", "nctr_patients",
                                 "los_7plus_patients", "los_21plus_patients", "electives_planned", "electives_cancelled_bed_pressure"])
spec_bed = pd.DataFrame(spec_bed, columns=["sitrep_date", "site_code", "specialty", "beds_occupied", "nctr_patients"])

# ------------------------------------------------------------------ attendances -> ECDS-style raw extract
A = pd.DataFrame(att_rows, columns=["id", "dept", "day", "hour", "minute", "age", "triage", "amb", "disp", "mins", "dta_wait", "hand", "nbh"])
A["arrival_dt"] = DAYS.values[A.day] + pd.to_timedelta(A.hour * 60 + A.minute, unit="m")
keep = A.arrival_dt >= START
A = A[keep & (A.arrival_dt < END + pd.Timedelta(days=1))].copy()
A["departure_dt"] = A.arrival_dt + pd.to_timedelta(A.mins.round(), unit="m")
A["dta_dt"] = A.departure_dt - pd.to_timedelta(A.dta_wait.round(), unit="m")
A["handover_dt"] = A.arrival_dt + pd.to_timedelta(A.hand.round(1), unit="m")
A["age_band"] = np.array(AGES)[A.age]
A["arrival_mode"] = np.where(A.amb, "Ambulance", "Walk-in / other")
A["nbh_code"] = NBH.nbh_code.to_numpy()[A.nbh]
A["attendance_ref"] = ["ATT" + str(x).zfill(8) for x in A.id]
raw = A[["attendance_ref", "dept", "arrival_dt", "departure_dt", "dta_dt", "handover_dt", "age_band", "triage", "arrival_mode",
         "disp", "nbh_code"]].rename(columns={"dept": "dept_code", "triage": "triage_category", "disp": "disposition"})
raw.loc[raw.disposition != "Admitted", "dta_dt"] = pd.NaT
# ---- inject data-quality issues (documented in docs/05_data_quality_report.md)
n = len(raw)
dup = raw.sample(frac=0.004, random_state=1)                                     # duplicate submissions
miss_dep = rng.random(n) < 0.0022                                                # departure time not recorded
raw.loc[miss_dep, "departure_dt"] = pd.NaT
clock = (rng.random(n) < 0.0006) & raw.departure_dt.notna().to_numpy()            # departure keyed a day early (midnight roll-over)
raw.loc[clock, "departure_dt"] = raw.loc[clock, "departure_dt"] - pd.Timedelta(days=1)
amb_idx = raw.arrival_mode.eq("Ambulance").to_numpy()
miss_hand = amb_idx & (rng.random(n) < 0.021) & (raw.dept_code.str.endswith("ED").to_numpy())
raw.loc[miss_hand, "handover_dt"] = pd.NaT                                       # handover not recorded on the HAS screen
unk = rng.random(n) < 0.011
raw.loc[unk, "nbh_code"] = ""                                                    # postcode not mapped to a neighbourhood
case = rng.random(n) < 0.03
raw.loc[case, "disposition"] = raw.loc[case, "disposition"].str.upper()          # inconsistent coding
raw = pd.concat([raw, dup]).sort_values(["arrival_dt", "attendance_ref"]).reset_index(drop=True)


def write(df, name, **kw):
    path = os.path.join(C.RAW, name + ".csv.gz")
    with gzip.open(path, "wt", encoding="utf-8", newline="", compresslevel=6) as fh:
        df.to_csv(fh, index=False, **kw)
    print(f"  {name}: {len(df):,} rows")


fmt = "%Y-%m-%d %H:%M"
write(raw, "ecds_attendances", date_format=fmt)

# ------------------------------------------------------------------ spells -> APC-style extract
S = pd.DataFrame(spell_rows, columns=["spell_id", "site", "day", "hour", "method", "age_band", "specialty", "med_los", "delay", "los",
                                      "disc_day", "pathway", "before_noon", "readmit", "nbh_code"])
S["admit_dt"] = DAYS.values[S.day] + pd.to_timedelta(S.hour, unit="h")
S["disc_date"] = pd.to_datetime(DAYS[0]) + pd.to_timedelta(S.disc_day, unit="D")
dh = np.where(S.before_noon == 1, rng.integers(9, 12, len(S)), rng.integers(12, 21, len(S)))
S.loc[S.los == 0, "disc_date"] = S.loc[S.los == 0, "admit_dt"].dt.normalize()
S["discharge_dt"] = S.disc_date + pd.to_timedelta(dh, unit="h") + pd.to_timedelta(rng.integers(0, 60, len(S)), unit="m")
zero = S.los == 0
S.loc[zero, "discharge_dt"] = S.loc[zero, "admit_dt"] + pd.to_timedelta(rng.integers(3, 10, zero.sum()), unit="h")
S["discharge_ready_date"] = (pd.to_datetime(DAYS[0]) + pd.to_timedelta(S.day + S.med_los, unit="D")).dt.date
S.loc[S.pathway.eq("Died in hospital"), "discharge_ready_date"] = pd.NaT
S["readmitted_30d"] = S.readmit
S = S[(S.admit_dt >= START)].copy()
# discharges after the end of the extract are still in hospital -> open spells
S["in_hospital_at_extract"] = S.discharge_dt > END + pd.Timedelta(days=1)
S.loc[S.in_hospital_at_extract, ["discharge_dt", "discharge_ready_date"]] = [pd.NaT, pd.NaT]
S.loc[S.in_hospital_at_extract, "pathway"] = ""
miss_drd = (S.delay > 0).to_numpy() & (rng.random(len(S)) < 0.035)
S.loc[miss_drd, "discharge_ready_date"] = pd.NaT                                 # DRD not recorded although delayed
S["spell_ref"] = ["SPL" + str(x).zfill(7) for x in S.spell_id]
apc = S[["spell_ref", "site", "admit_dt", "discharge_dt", "discharge_ready_date", "method", "age_band", "specialty", "pathway",
         "readmitted_30d", "nbh_code"]].rename(columns={"site": "site_code", "method": "admission_method", "pathway": "discharge_pathway"})
write(apc, "apc_spells", date_format=fmt)

# ------------------------------------------------------------------ bed sitreps (daily 8am snapshot)
bed = bed[pd.to_datetime(bed.sitrep_date) >= START]
spec_bed = spec_bed[pd.to_datetime(spec_bed.sitrep_date) >= START]
gap = rng.random(len(bed)) < 0.004
bed.loc[gap, "nctr_patients"] = np.nan                                           # sitrep line not submitted
write(bed, "sitrep_beds_daily")
write(spec_bed, "sitrep_beds_specialty_daily")

# ------------------------------------------------------------------ RTT headline (monthly, by treatment function)
months = pd.date_range(START, END, freq="MS")
t = np.arange(len(months))
trust_18w = np.interp(t, [0, 11, 23, 30], [0.574, 0.629, 0.642, 0.668]) - 0.011 * np.cos(2 * np.pi * (months.month - 1) / 12)
trust_list = np.interp(t, [0, 12, 30], [57800, 60900, 61400]) * (1 + 0.01 * np.sin(2 * np.pi * t / 12))
share52 = np.interp(t, [0, 23, 30], [0.026, 0.0145, 0.0102])
rtt = []
for m_i, m in enumerate(months):
    for name, share, off, longp in C.RTT_SPECS:
        wl = int(trust_list[m_i] * share * (1 + rng.normal(0, 0.01)))
        p18 = float(np.clip(trust_18w[m_i] + off + rng.normal(0, 0.006), 0.35, 0.95))
        s52 = share52[m_i] * longp * (1 + rng.normal(0, 0.05))
        o52 = int(wl * s52)
        o65 = int(o52 * np.interp(m_i, [0, 30], [0.16, 0.085]))
        o78 = int(o65 * np.interp(m_i, [0, 30], [0.22, 0.10]))
        starts = int(wl * 0.265 * (1 + rng.normal(0, 0.03)))
        rtt.append((m.date(), name, wl, int(wl * p18), o52, o65, o78, starts, int(starts * (1 + rng.normal(-0.002, 0.02)))))
rtt = pd.DataFrame(rtt, columns=["month_start", "treatment_function", "incomplete_pathways", "within_18_weeks", "over_52_weeks",
                                 "over_65_weeks", "over_78_weeks", "clock_starts", "clock_stops"])
write(rtt, "rtt_incomplete_monthly")
write(NBH, "ref_neighbourhoods")
print("done")
