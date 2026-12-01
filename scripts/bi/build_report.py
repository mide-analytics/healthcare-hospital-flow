"""Build the Power BI report (PBIR + a PBIR-Legacy fallback) for the hospital-flow dashboard.

Layout: every page has an NHS-styled background image (navigation rail, banner, KPI tile frames, card frames - drawn by
design.py) and transparent live visuals placed on the same rectangles (pages.py). The rail icons are transparent
page-navigation buttons; 'Reset filters' clears every slicer.
Outputs (powerbi/):  <Stem>.pbip + <Stem>.Report/ (PBIR)   and   <Stem>_Legacy.pbip + <Stem>_Legacy.Report/ (PBIR-Legacy)
Both reference ../<Stem>.SemanticModel (byPath).  Theme: powerbi/theme/NHSThamesbrook.json (written here).
SYNTHETIC DATA - Thamesbrook University Hospitals NHS FT is fictional.
"""
import json
import os
import shutil
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import config as CFG  # noqa: E402
import pages as PG  # noqa: E402
from measures import M  # noqa: E402
from palette import (NHS_BLUE, NHS_DARK_BLUE, NHS_LIGHT_BLUE, NHS_AQUA_GREEN, NHS_DARK_GREY, NHS_MID_GREY, NHS_PALE_GREY,  # noqa: E402
                     NHS_RED, TEXT, WHITE, BORDER, TINT_BLUE, CATEGORICAL, GREY_BAR)

PBI = os.path.join(ROOT, "powerbi")
STEM = CFG.P["file_stem"]
SM_NAME = STEM + ".SemanticModel"
THEME_FILE = CFG.P["theme_file"]
THEME_SRC = os.path.join(PBI, "theme", THEME_FILE)
BASE_THEME_SRC = os.path.join(HERE, "CY24SU10.json")
BG_DIR = os.path.join(PBI, "backgrounds")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/{}/{}/schema.json"
V_VISUAL, V_PAGE, V_REPORT, V_PAGES, V_VERSION = "2.2.0", "2.0.0", "3.0.0", "1.0.0", "1.0.0"
NS = uuid.UUID("2c6f0e1a-8d4b-4b8e-9a51-4e4853466c6f")
W, H = 1920, 1080
FONT, FONT_SB = "Segoe UI", "Segoe UI Semibold"


# ------------------------------------------------------------------ expression helpers
def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def s(text):
    return lit("'" + str(text).replace("'", "''") + "'")


def num(n):
    return lit(f"{n}D")


def b(v):
    return lit("true" if v else "false")


def solid(hexcol):
    return {"solid": {"color": s(hexcol)}}


def C(table, column, label=None):
    return {"kind": "Column", "entity": table, "prop": column, "label": label}


def Me(measure, label=None):
    return {"kind": "Measure", "entity": "_Measures", "prop": measure, "label": label}


def field_expr(f, source=None):
    ref = {"Source": source} if source else {"Entity": f["entity"]}
    return {f["kind"]: {"Expression": {"SourceRef": ref}, "Property": f["prop"]}}


def query_ref(f):
    return f"{f['entity']}.{f['prop']}"


def measure_fill(measure):
    return {"solid": {"color": {"expr": field_expr(Me(measure))}}}


def image_ref(name):
    return {"name": s(name), "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1,
                                                                       "ItemName": name}}}, "scaling": s("Fit")}


ALL = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


def meta(measure):
    return {"metadata": "_Measures." + measure}


# ------------------------------------------------------------------ theme
def write_theme():
    def sc_(c):
        return {"solid": {"color": c}}
    theme = {
        "name": "NHS Thamesbrook",
        "dataColors": CATEGORICAL,
        "background": WHITE, "foreground": TEXT, "tableAccent": NHS_BLUE,
        "good": "#009639", "neutral": "#FFB81C", "bad": NHS_RED, "maximum": NHS_DARK_BLUE, "center": NHS_LIGHT_BLUE, "minimum": TINT_BLUE,
        "textClasses": {"callout": {"fontSize": 28, "fontFace": FONT_SB, "color": NHS_DARK_BLUE},
                        "title": {"fontSize": 13, "fontFace": FONT_SB, "color": TEXT},
                        "header": {"fontSize": 12, "fontFace": FONT_SB, "color": TEXT},
                        "label": {"fontSize": 10, "fontFace": FONT, "color": NHS_DARK_GREY}},
        "visualStyles": {
            "*": {"*": {
                "background": [{"show": False}], "border": [{"show": False}], "dropShadow": [{"show": False}],
                "title": [{"show": False, "fontColor": sc_(TEXT), "fontSize": 12, "fontFamily": FONT_SB}],
                "visualHeader": [{"show": True, "foreground": sc_(NHS_MID_GREY), "background": sc_(WHITE), "border": sc_(BORDER)}],
                "padding": [{"top": 4, "bottom": 4, "left": 6, "right": 6}],
                "categoryAxis": [{"labelColor": sc_(NHS_DARK_GREY), "fontSize": 9, "showAxisTitle": False, "gridlineShow": False}],
                "valueAxis": [{"labelColor": sc_(NHS_DARK_GREY), "fontSize": 9, "showAxisTitle": False, "gridlineColor": sc_("#E8EDEE"),
                               "gridlineStyle": "solid"}],
                "legend": [{"labelColor": sc_(TEXT), "fontSize": 9, "position": "Top"}],
                "labels": [{"color": sc_(TEXT), "fontSize": 9}]}},
            "page": {"*": {"background": [{"color": sc_(NHS_PALE_GREY), "transparency": 0}],
                           "outspace": [{"color": sc_(NHS_PALE_GREY)}]}},
            "card": {"*": {"labels": [{"fontSize": 28, "fontFamily": FONT_SB, "color": sc_(NHS_DARK_BLUE)}],
                           "categoryLabels": [{"show": False}]}},
            "slicer": {"*": {"items": [{"fontColor": sc_(TEXT), "fontSize": 10, "background": sc_(WHITE)}],
                             "header": [{"fontColor": sc_(NHS_DARK_GREY), "fontSize": 9}]}},
            "tableEx": {"*": {"columnHeaders": [{"backColor": sc_(WHITE), "fontColor": sc_(NHS_DARK_BLUE), "fontFamily": FONT_SB, "fontSize": 10}],
                              "values": [{"fontColorPrimary": sc_(TEXT), "backColorPrimary": sc_(WHITE), "fontColorSecondary": sc_(TEXT),
                                          "backColorSecondary": sc_("#F4F7F8"), "fontSize": 10}],
                              "grid": [{"gridHorizontal": True, "gridHorizontalColor": sc_(BORDER), "gridVertical": False, "rowPadding": 4}]}},
        },
    }
    os.makedirs(os.path.dirname(THEME_SRC), exist_ok=True)
    with open(THEME_SRC, "w", encoding="utf-8") as fh:
        json.dump(theme, fh, indent=2)


# ------------------------------------------------------------------ visual spec
def V(vtype, rect, name, roles=None, sort=None, **kw):
    x0, y0, x1, y1 = rect
    cat = (roles or {}).get("Category")
    if sort is None and vtype in ("clusteredColumnChart", "clusteredBarChart") and cat and cat[0]["kind"] == "Column":
        sort = [(cat[0], "Ascending")]   # chronological / band order (sort-by columns in the model), not by value
    d = {"type": vtype, "x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0, "name": name, "roles": roles or {}, "sort": sort}
    d.update(kw)
    return d


FY = C("dim_date", "financial_year", "Financial year")
MONTH_LBL = C("dim_date", "month_label", "Month")
MONTH = C("dim_date", "month_start", "Month")
SITE = C("dim_site", "site_short", "Hospital")
DEPT = C("dim_department", "dept_short", "Department")
SPEC = C("dim_specialty", "specialty_short", "Specialty")
AGE = C("dim_age_band", "age_band", "Age band")
PATH = C("fact_spell", "discharge_pathway", "Discharge pathway")
BEDS = C("Beds Released", "Beds Released", "Beds released (what-if)")
FY_2627 = {"field": FY, "values": ["2026/27"]}

SLICERS = {
    "overview": [FY, MONTH_LBL, SITE],
    "ae": [FY, MONTH_LBL, SITE, DEPT, AGE],
    "handover": [FY, MONTH_LBL, SITE, AGE],
    "beds": [FY, MONTH_LBL, SITE, SPEC],
    "discharge": [FY, MONTH_LBL, SITE, SPEC, PATH],
    "whatif": [BEDS, FY, MONTH_LBL],
}
SYNC = {"financial_year": "sync_fy", "month_label": "sync_month", "site_short": "sync_site", "dept_short": "sync_dept",
        "specialty_short": "sync_spec", "age_band": "sync_age"}

TILE_MEASURES = {
    "ov_4h": "4h All", "ov_12h": "12h T1", "ov_ho": "Mean Handover", "ov_occ": "Occupancy", "ov_nctr": "NCTR", "ov_rtt": "RTT 18w",
    "ae_4h": "4h All", "ae_t1": "4h T1", "ae_att": "Att per Day", "ae_12h": "12h Waits", "ae_adm": "Admitted 4h", "ae_lwbs": "LWBS",
    "ho_amb": "Amb per Day", "ho_mean": "Mean Handover", "ho_15": "Within 15", "ho_45": "Over 45 %", "ho_60": "Over 60", "ho_lost": "Hours Lost",
    "bd_avail": "Beds Avail", "bd_occ": "Occupancy", "bd_esc": "Escalation", "bd_long": "Long Stay", "bd_nel": "NEL per Day", "bd_canc": "Cancelled",
    "dc_nctr": "NCTR", "dc_share": "NCTR Share", "dc_delay": "Delay Days", "dc_noon": "Before Noon", "dc_wkend": "Weekend Ratio", "dc_los": "NEL LOS",
    "wi_list": "RTT List", "wi_18w": "RTT 18w", "wi_52w": "RTT 52w",
}
WI_TILES = {"wi_4h": ("WI 4-Hour % All (scenario)", "WI 4h All"), "wi_occ": ("WI Occupancy (scenario)", "WI Occupancy"),
            "wi_ho": ("WI Handover Hours Lost (scenario)", "WI Hours Lost")}


def series_colours(pairs, dashed=()):
    o = {"dataPoint": [{"properties": {"fill": solid(c)}, "selector": meta(mm)} for mm, c in pairs]}
    o["lineStyles"] = [{"properties": {"lineStyle": s("dashed" if mm in dashed else "solid"), "strokeWidth": num(2 if mm in dashed else 3),
                                       "showMarker": b(False)}, "selector": meta(mm)} for mm, _ in pairs]
    return o


def bar_fill(measure):
    return {"dataPoint": [{"properties": {"fill": measure_fill(measure)}, "selector": ALL}]}


def ref_line(value, label, colour=NHS_DARK_GREY):
    return {"y1AxisReferenceLine": [{"properties": {"show": b(True), "displayName": s(label), "value": num(value), "lineColor": solid(colour),
                                                    "transparency": num(20), "style": s("dashed"), "position": s("front"),
                                                    "dataLabelShow": b(True), "dataLabelColor": solid(colour),
                                                    "dataLabelText": s("Name"), "dataLabelHorizontalPosition": s("right"),
                                                    "dataLabelVerticalPosition": s("above")},
                                     "selector": {"id": "1"}}]}


def merge(*objs):
    out = {}
    for o in objs:
        for k, v in o.items():
            out.setdefault(k, []).extend(v)
    return out


def card_visuals(key, body):
    """Live visual(s) for one card, by card key (see pages.CARDS)."""
    x0, y0, x1, y1 = body
    r = body
    lab = {"labels": [{"properties": {"show": b(True), "fontSize": num(9), "color": solid(TEXT)}}]}
    if key == "ov_trend":
        return [V("lineChart", r, key, {"Category": [MONTH], "Y": [Me("4-Hour %", "All types"), Me("4-Hour % Type 1", "Type 1 ED"),
                                                              Me("4-Hour Trajectory", "Trajectory")]},
                  objects=series_colours([("4-Hour %", NHS_BLUE), ("4-Hour % Type 1", NHS_LIGHT_BLUE), ("4-Hour Trajectory", NHS_DARK_GREY)],
                                         dashed=("4-Hour Trajectory",)))]
    if key == "ov_score":
        return [V("tableEx", r, key, {"Values": [C("ref_targets", "kpi", "Measure"), Me("Scorecard Actual", "Latest"),
                                                 Me("Scorecard Target", "Target"), Me("Scorecard Gap", "Gap (pts / min)"),
                                                 Me("Scorecard Status", "Status")]},
                  objects={"values": [{"properties": {"backColor": measure_fill("Scorecard Colour"), "fontColor": measure_fill("Scorecard Font Colour")},
                                       "selector": {**ALL, **meta("Scorecard Status")}},
                                      {"properties": {"fontColor": measure_fill("Scorecard Gap Colour")}, "selector": {**ALL, **meta("Scorecard Gap")}}]})]
    if key == "ov_att":
        return [V("clusteredColumnChart", r, key, {"Category": [MONTH_LBL], "Y": [Me("Attendances per Day")]}, objects=bar_fill("Latest Month Colour"))]
    if key == "ov_occ":
        return [V("lineChart", r, key, {"Category": [MONTH], "Y": [Me("G&A Occupancy %", "Occupancy"), Me("Occupancy Target", "92% ambition")]},
                  objects=series_colours([("G&A Occupancy %", NHS_BLUE), ("Occupancy Target", NHS_DARK_GREY)], dashed=("Occupancy Target",)))]
    if key == "ae_dept":
        return [V("tableEx", r, key, {"Values": [DEPT, C("dim_department", "dept_type", "Type"), Me("Attendances per Day", "Per day"),
                                                 Me("4-Hour %", "4-hour %"), Me("12-Hour Waits", "12-hour waits"),
                                                 Me("Mean Hours in Department", "Mean hours")]},
                  data_bars=[("4-Hour %", NHS_BLUE), ("12-Hour Waits", NHS_LIGHT_BLUE)])]
    if key == "ae_hour":
        return [V("clusteredColumnChart", r, key, {"Category": [C("fact_ed_attendance", "arrival_hour", "Hour of arrival")],
                                                   "Y": [Me("4-Hour % Type 1", "4-hour % (Type 1)")]},
                  sort=[(C("fact_ed_attendance", "arrival_hour"), "Ascending")], objects=bar_fill("Hour T1 Colour"))]
    if key == "ae_12h":
        return [V("clusteredColumnChart", r, key, {"Category": [MONTH_LBL], "Y": [Me("12-Hour Waits Type 1", "12-hour waits")]},
                  objects=bar_fill("Latest Month Colour"))]
    if key == "ae_band":
        return [V("clusteredColumnChart", r, key, {"Category": [C("dim_time_band", "time_band", "Time in department")],
                                                   "Y": [Me("Time Band Share Type 1", "Share")]}, objects=merge(bar_fill("Time Band Colour"), lab))]
    if key == "ho_trend":
        return [V("lineChart", r, key, {"Category": [MONTH], "Y": [Me("Mean Handover (min)", "Mean handover")], "Series": [SITE]},
                  objects=ref_line(15, "15-minute standard"))]
    if key == "ho_band":
        return [V("clusteredBarChart", r, key, {"Category": [C("dim_handover_band", "handover_band", "Delay band")],
                                                "Y": [Me("Handover Share", "Share")]}, objects=merge(bar_fill("Handover Band Colour"), lab))]
    if key == "ho_hour":
        return [V("clusteredColumnChart", r, key, {"Category": [C("fact_ed_attendance", "arrival_hour", "Hour of arrival")],
                                                   "Y": [Me("Mean Handover (min)", "Mean handover")]},
                  sort=[(C("fact_ed_attendance", "arrival_hour"), "Ascending")], objects=bar_fill("Handover Hour Colour"))]
    if key == "ho_lost":
        return [V("clusteredColumnChart", r, key, {"Category": [MONTH_LBL], "Y": [Me("Handover Hours Lost per Day", "Hours lost per day")]},
                  objects=bar_fill("Latest Month Colour"))]
    if key == "bd_trend":
        return [V("lineChart", r, key, {"Category": [MONTH], "Y": [Me("G&A Occupancy %", "Occupancy")], "Series": [SITE]},
                  objects=ref_line(0.92, "92% ambition"))]
    if key == "bd_spec":
        return [V("clusteredBarChart", r, key, {"Category": [SPEC], "Y": [Me("Specialty Occupancy %", "Occupancy")]},
                  sort=[(Me("Specialty Occupancy %"), "Descending")], objects=merge(bar_fill("Specialty Bar Colour"), lab))]
    if key == "bd_nel":
        return [V("clusteredColumnChart", r, key, {"Category": [MONTH_LBL], "Y": [Me("Emergency Admissions per Day", "Per day")]},
                  objects=bar_fill("Latest Month Colour"))]
    if key == "bd_long":
        return [V("lineChart", r, key, {"Category": [MONTH], "Y": [Me("Long Stay 21+ (avg)", "21+ day patients"), Me("Long Stay 7+ (avg)", "7+ day patients")]},
                  objects=series_colours([("Long Stay 21+ (avg)", NHS_BLUE), ("Long Stay 7+ (avg)", NHS_LIGHT_BLUE)]))]
    if key == "dc_trend":
        return [V("clusteredColumnChart", r, key, {"Category": [MONTH_LBL], "Y": [Me("NCTR Patients (avg)", "NCTR patients")]},
                  objects=bar_fill("Hub Period Colour"))]
    if key == "dc_path":
        return [V("clusteredBarChart", r, key, {"Category": [PATH], "Y": [Me("Mean Delay (delayed patients)", "Mean delay (days)")]},
                  sort=[(PATH, "Ascending")], objects=merge(bar_fill("Pathway Colour"), lab))]
    if key == "dc_los":
        return [V("clusteredBarChart", r, key, {"Category": [SPEC], "Y": [Me("NEL Mean LOS (days)", "Mean LOS (days)")]},
                  sort=[(Me("NEL Mean LOS (days)"), "Descending")], objects=merge(bar_fill("LOS Bar Colour"), lab))]
    if key == "dc_dow":
        return [V("clusteredColumnChart", r, key, {"Category": [C("dim_date", "day_of_week", "Day")], "Y": [Me("Discharges per Day", "Discharges per day")]},
                  objects=merge(bar_fill("Weekend Colour"), lab))]
    if key == "wi_curve":
        return [V("clusteredColumnChart", r, key, {"Category": [C("fact_whatif", "beds_released", "Beds released")],
                                                   "Y": [Me("WI Curve 4-Hour %", "4-hour % (modelled)")]},
                  sort=[(C("fact_whatif", "beds_released"), "Ascending")],
                  objects=merge(bar_fill("WI Curve Colour"), lab, ref_line(0.82, "82% by March 2027", NHS_DARK_BLUE)), vfilter=FY_2627)]
    if key == "wi_table":
        return [V("tableEx", r, key, {"Values": [C("fact_whatif", "beds_released", "Beds released"), Me("WI Curve 4-Hour %", "4-hour %"),
                                                 Me("WI Curve Type 1 %", "Type 1 4-hour"), Me("WI Curve 12-Hour %", "12-hour %"),
                                                 Me("WI Curve Occupancy", "Occupancy"), Me("WI Curve Hours Lost", "Handover hours lost")]},
                  data_bars=[("WI Curve 4-Hour %", NHS_BLUE)], vfilter=FY_2627,
                  objects={"values": [{"properties": {"backColor": measure_fill("WI Row Colour")}, "selector": {**ALL, **meta(mm)}}
                                      for mm in ("WI Curve Type 1 %", "WI Curve 12-Hour %", "WI Curve Occupancy", "WI Curve Hours Lost")]})]
    if key == "wi_rtt":
        return [V("lineChart", r, key, {"Category": [MONTH], "Y": [Me("RTT Within 18 Weeks %", "Within 18 weeks")]},
                  objects=merge(series_colours([("RTT Within 18 Weeks %", NHS_BLUE)]), ref_line(0.65, "65% Mar-26")))]
    if key == "wi_spec":
        return [V("clusteredBarChart", r, key, {"Category": [C("fact_rtt_monthly", "treatment_function", "Treatment function")],
                                                "Y": [Me("RTT Within 18 Weeks %", "Within 18 weeks")]},
                  sort=[(Me("RTT Within 18 Weeks %"), "Ascending")], objects=merge(bar_fill("RTT 18w Bar Colour"), lab))]
    if key.endswith("_story"):
        pk = key.split("_")[0]
        page = {"ov": "overview", "ae": "ae", "ho": "handover", "bd": "beds", "dc": "discharge", "wi": "whatif"}[pk]
        paras = []
        for hdr, body in PG.STORY[page]:
            paras.append([(hdr.upper(), "10pt", "bold", NHS_BLUE)])
            paras.append([(body, "11pt", "normal", TEXT)])
            paras.append([(" ", "6pt", "normal", TEXT)])
        return [V("textbox", r, key, paragraphs=paras[:-1])]
    raise KeyError(key)


def page_visuals(pi):
    key = PG.PAGES[pi][0]
    vis = []
    # navigation buttons (transparent over the rail icons) + reset
    for i, rect in enumerate(PG.nav_rects("pbi")):
        if i == pi:
            continue
        tgt = PG.PAGES[i][0]
        vis.append(V("actionButton", (6, rect[1] + 4, 98, rect[3] - 4), f"nav_{tgt}", nav=("PageNavigation", "page_" + tgt,
                                                                                          "Go to " + PG.PAGE_NAMES[tgt])))
    vis.append(V("actionButton", (6, H - 112, 98, H - 36), "nav_reset", nav=("ClearAllSlicers", None, "Reset all slicers on this page")))
    # banner: data-as-at (white text, top right)
    L = PG.LAYOUT["pbi"]
    vis.append(V("card", (L["x1"] - 520, L["banner"][0] + 10, L["x1"] - 16, L["banner"][0] + 44), "banner_asat",
                 {"Values": [Me("Data As At")]}, card_font=11, card_color=WHITE, card_family=FONT))
    # slicers
    fx0, fy0, fx1, fy1 = PG.filter_rect("pbi")
    x = fx0 + 130
    for f in SLICERS[key]:
        wdt = 220 if f is not MONTH_LBL else 180
        single = f is BEDS
        vis.append(V("slicer", (x, fy0 + 2, x + wdt, fy1 - 2), "slicer_" + f["prop"].replace(" ", "_").lower(), {"Values": [f]},
                     sync=SYNC.get(f["prop"]), single=single))
        x += wdt + 14
    # KPI tiles
    for (tk, lab, ic, foot), rect in zip(PG.TILES[key], PG.tile_rects("pbi")):
        tx0, ty0, tx1, ty1 = rect
        vbox = (tx0 + 10, ty0 + 44, tx1 - 10, ty0 + 98)
        dbox = (tx0 + 10, ty0 + 98, tx1 - 10, ty0 + 124)
        if tk in WI_TILES:
            vm, base = WI_TILES[tk]
            vis.append(V("card", vbox, "tile_" + tk, {"Values": [Me(vm)]}, card_font=27, vfilter=FY_2627))
            vis.append(V("card", dbox, "tile_" + tk + "_delta", {"Values": [Me(base + " Change Label")]}, card_font=10.5,
                         card_color_measure=base + " Change Colour", card_family=FONT_SB, vfilter=FY_2627))
        else:
            base = TILE_MEASURES[tk]
            vis.append(V("card", vbox, "tile_" + tk, {"Values": [Me(base + " (LM)")]}, card_font=27))
            vis.append(V("card", dbox, "tile_" + tk + "_delta", {"Values": [Me(base + " Delta Label")]}, card_font=10.5,
                         card_color_measure=base + " Delta Colour", card_family=FONT_SB))
    # cards
    for ck, ctitle, csub, pos in PG.CARDS[key]:
        body = PG.card_body("pbi", pos, pad=14 if ck.endswith("_story") else 10)
        if ck.endswith("_story"):
            body = (body[0] + 6, body[1] - 10, body[2] - 4, body[3])
        for v in card_visuals(ck, body):
            v["alt"] = f"{ctitle}: {csub}"
            vis.append(v)
    return vis


# ------------------------------------------------------------------ JSON
def container_objects(v):
    vco = {"title": [{"properties": {"show": b(False)}}],
           "background": [{"properties": {"show": b(False)}}],
           "border": [{"properties": {"show": b(False)}}],
           "dropShadow": [{"properties": {"show": b(False)}}]}
    if v.get("alt"):
        vco["general"] = [{"properties": {"altText": s(v["alt"])}}]
    if v["type"] in ("card", "textbox", "actionButton", "slicer"):
        vco["visualHeader"] = [{"properties": {"show": b(False)}}]
    if v["type"] == "card":
        vco["padding"] = [{"properties": {"top": num(0), "bottom": num(0), "left": num(0), "right": num(0)}}]
    if v.get("nav"):
        typ, target, tip = v["nav"]
        p = {"show": b(True), "type": s(typ), "tooltip": s(tip)}
        if target:
            p["navigationSection"] = s(target)
        vco["visualLink"] = [{"properties": p}]
    return vco


def visual_objects(v):
    o = {k: list(x) for k, x in (v.get("objects") or {}).items()}
    t = v["type"]
    if t == "textbox":
        paras = []
        for runs in v["paragraphs"]:
            paras.append({"textRuns": [{"value": txt, "textStyle": {"fontFamily": FONT_SB if w == "bold" else FONT, "fontSize": size,
                                                                     "fontWeight": w, "color": col}} for txt, size, w, col in runs]})
        o["general"] = [{"properties": {"paragraphs": paras}}]
    elif t == "card":
        col = measure_fill(v["card_color_measure"]) if v.get("card_color_measure") else solid(v.get("card_color", NHS_DARK_BLUE))
        o["labels"] = [{"properties": {"fontSize": num(v.get("card_font", 27)), "color": col,
                                       "fontFamily": s(v.get("card_family", FONT_SB))}}]
        o["categoryLabels"] = [{"properties": {"show": b(False)}}]
    elif t == "slicer":
        o["data"] = [{"properties": {"mode": s("Dropdown")}}]
        o["header"] = [{"properties": {"show": b(True), "fontColor": solid(NHS_DARK_GREY), "textSize": num(9)}}]
        o["items"] = [{"properties": {"fontColor": solid(TEXT), "textSize": num(10)}}]
        if v.get("single"):
            o["selection"] = [{"properties": {"singleSelect": b(True), "strictSingleSelect": b(True)}}]
    elif t == "actionButton":
        o["icon"] = [{"properties": {"shapeType": s("blank")}, "selector": {"id": "default"}}]
        o["text"] = [{"properties": {"show": b(False)}}]
        o["outline"] = [{"properties": {"show": b(False)}}]
        o["fill"] = [{"properties": {"show": b(True), "fillColor": solid(WHITE), "transparency": num(100)}, "selector": {"id": "default"}},
                     {"properties": {"show": b(True), "fillColor": solid(WHITE), "transparency": num(84)}, "selector": {"id": "hover"}},
                     {"properties": {"show": b(True), "fillColor": solid(WHITE), "transparency": num(70)}, "selector": {"id": "selected"}}]
    elif t == "tableEx":
        o.setdefault("columnHeaders", [{"properties": {"fontColor": solid(NHS_DARK_BLUE), "backColor": solid(WHITE), "fontSize": num(10),
                                                       "wordWrap": b(True)}}])
        o.setdefault("values", []).insert(0, {"properties": {"fontSize": num(10)}})
        o["total"] = [{"properties": {"totals": b(False)}}]
        for mm, col in v.get("data_bars", []):
            o.setdefault("columnFormatting", []).append({
                "properties": {"dataBars": {"positiveColor": solid(col), "negativeColor": solid(NHS_RED), "axisColor": solid(NHS_MID_GREY),
                                            "reverseDirection": b(False), "hideText": b(False)}},
                "selector": meta(mm)})
    if t in ("lineChart", "clusteredColumnChart", "clusteredBarChart"):
        multi = len(v["roles"].get("Y", [])) > 1 or "Series" in v["roles"]
        o.setdefault("legend", [{"properties": {"show": b(multi), "position": s("TopLeft"), "fontSize": num(9)}}])
        o.setdefault("categoryAxis", [{"properties": {"showAxisTitle": b(False), "fontSize": num(9), "gridlineShow": b(False)}}])
        o.setdefault("valueAxis", [{"properties": {"showAxisTitle": b(False), "fontSize": num(9), "gridlineShow": b(True),
                                                   "gridlineColor": solid("#E8EDEE")}}])
    return {k: x for k, x in o.items() if x}


def projections(v):
    qs = {}
    for role, fields in v["roles"].items():
        projs = []
        for f in fields:
            p = {"field": field_expr(f), "queryRef": query_ref(f), "nativeQueryRef": f["prop"]}
            if f.get("label"):
                p["displayName"] = f["label"]
            if f["kind"] == "Column":
                p["active"] = True
            projs.append(p)
        qs[role] = {"projections": projs}
    return qs


def filter_json(vf, name):
    f = vf["field"]
    return {"name": name, "field": field_expr(f), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "d", "Entity": f["entity"], "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [field_expr(f, "d")],
                                                       "Values": [[{"Literal": {"Value": "'" + x + "'"}}] for x in vf["values"]]}}}]},
            "howCreated": "User"}


def visual_json(v, z):
    vis = {"visualType": v["type"]}
    if v["roles"]:
        q = {"queryState": projections(v)}
        if v.get("sort"):
            q["sortDefinition"] = {"sort": [{"field": field_expr(f), "direction": d} for f, d in v["sort"]], "isDefaultSort": True}
        vis["query"] = q
    objs = visual_objects(v)
    if objs:
        vis["objects"] = objs
    vis["visualContainerObjects"] = container_objects(v)
    if v.get("sync"):
        vis["syncGroup"] = {"groupName": v["sync"], "fieldChanges": True, "filterChanges": True}
    vis["drillFilterOtherVisuals"] = True
    out = {"$schema": SCHEMA.format("visualContainer", V_VISUAL), "name": v["name"],
           "position": {"x": v["x"], "y": v["y"], "z": z, "height": v["h"], "width": v["w"], "tabOrder": z}, "visual": vis}
    if v.get("vfilter"):
        out["filterConfig"] = {"filters": [filter_json(v["vfilter"], "fy_" + v["name"])]}
    return out


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def bg_name(key):
    return f"pbi_{key}.png"


def static_resources(report_dir):
    sr = os.path.join(report_dir, "StaticResources")
    os.makedirs(os.path.join(sr, "SharedResources", "BaseThemes"), exist_ok=True)
    os.makedirs(os.path.join(sr, "RegisteredResources"), exist_ok=True)
    shutil.copy(BASE_THEME_SRC, os.path.join(sr, "SharedResources", "BaseThemes", "CY24SU10.json"))
    shutil.copy(THEME_SRC, os.path.join(sr, "RegisteredResources", THEME_FILE))
    for p in PG.PAGES:
        shutil.copy(os.path.join(BG_DIR, bg_name(p[0])), os.path.join(sr, "RegisteredResources", bg_name(p[0])))


def platform(report_dir, display, key):
    dump(os.path.join(report_dir, ".platform"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": display},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid5(NS, key))}})


def pbip(name, report_folder):
    dump(os.path.join(PBI, name), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": report_folder}}], "settings": {"enableAutoRecovery": True}})


def page_objects(key):
    return {"background": [{"properties": {"image": {"image": image_ref(bg_name(key))}, "transparency": num(0)}}],
            "outspace": [{"properties": {"color": solid(NHS_PALE_GREY), "transparency": num(0)}}]}


def model_fields():
    inv = json.load(open(os.path.join(PBI, "_column_inventory.json")))
    cols = {t: set(c) for t, c in inv.items()}
    cols["Beds Released"] = {"Beds Released"}
    return cols, {x[1] for x in M}


def check(v, cols, meas):
    for fl in v["roles"].values():
        for f in fl:
            if f["kind"] == "Measure":
                assert f["prop"] in meas, f"unknown measure {f['prop']}"
            else:
                assert f["prop"] in cols.get(f["entity"], set()), f"unknown column {f['entity']}[{f['prop']}]"
    for k in ("card_color_measure",):
        if v.get(k):
            assert v[k] in meas, v[k]
    for k, x in (v.get("objects") or {}).items():
        js = json.dumps(x)
        for mm in __import__("re").findall(r'"Property": "([^"]+)"', js):
            assert mm in meas or any(mm in c for c in cols.values()), f"{v['name']}: unknown field {mm} in objects"


ALL_PAGES = [(f"page_{p[0]}", PG.PAGE_NAMES[p[0]], page_visuals(i), p[0]) for i, p in enumerate(PG.PAGES)]


def build_pbir(cols, meas):
    rd = os.path.join(PBI, STEM + ".Report")
    if os.path.isdir(rd):
        shutil.rmtree(rd)
    d = os.path.join(rd, "definition")
    dump(os.path.join(rd, "definition.pbir"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": "../" + SM_NAME}}})
    platform(rd, STEM, "report-pbir")
    static_resources(rd)
    dump(os.path.join(d, "version.json"), {"$schema": SCHEMA.format("versionMetadata", V_VERSION), "version": "2.0.0"})
    items = [{"name": THEME_FILE, "path": THEME_FILE, "type": "CustomTheme"}] + \
            [{"name": bg_name(p[0]), "path": bg_name(p[0]), "type": "Image"} for p in PG.PAGES]
    dump(os.path.join(d, "report.json"), {
        "$schema": SCHEMA.format("report", V_REPORT),
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": {"visual": "1.8.95", "report": "2.0.95", "page": "1.3.95"},
                          "type": "SharedResources"},
            "customTheme": {"name": THEME_FILE, "reportVersionAtImport": {"visual": V_VISUAL, "report": V_REPORT, "page": V_PAGE},
                            "type": "RegisteredResources"}},
        "objects": {"outspacePane": [{"properties": {"expanded": b(False)}}]},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": items}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True},
        "annotations": [{"name": "synthetic_data_notice", "value": PG.FOOTER}],
    })
    order, n = [], 0
    for name, display, vis, key in ALL_PAGES:
        order.append(name)
        pdir = os.path.join(d, "pages", name)
        dump(os.path.join(pdir, "page.json"), {"$schema": SCHEMA.format("page", V_PAGE), "name": name, "displayName": display,
                                               "displayOption": "FitToPage", "height": H, "width": W, "objects": page_objects(key)})
        names = set()
        for i, v in enumerate(vis):
            check(v, cols, meas)
            assert v["name"] not in names, v["name"]
            names.add(v["name"])
            dump(os.path.join(pdir, "visuals", v["name"], "visual.json"), visual_json(v, (i + 1) * 1000))
            n += 1
    dump(os.path.join(d, "pages", "pages.json"), {"$schema": SCHEMA.format("pagesMetadata", V_PAGES), "pageOrder": order,
                                                  "activePageName": order[0]})
    pbip(STEM + ".pbip", STEM + ".Report")
    print(f"PBIR report: {len(order)} pages, {n} visuals -> {rd}")


# ------------------------------------------------------------------ PBIR-Legacy (fallback)
def legacy_visual_config(v, z):
    sv = {"visualType": v["type"], "drillFilterOtherVisuals": True}
    if v["roles"]:
        aliases, frm = {}, []
        for fl in v["roles"].values():
            for f in fl:
                if f["entity"] not in aliases:
                    base = (f["entity"].strip("_")[:1] or "t").lower()
                    a, k = base, 1
                    while a in aliases.values():
                        a, k = f"{base}{k}", k + 1
                    aliases[f["entity"]] = a
                    frm.append({"Name": a, "Entity": f["entity"], "Type": 0})
        sel, projs, colprops = [], {}, {}
        for role, fl in v["roles"].items():
            projs[role] = []
            for f in fl:
                qr = query_ref(f)
                item = {"queryRef": qr}
                if f["kind"] == "Column":
                    item["active"] = True
                projs[role].append(item)
                if all(x["Name"] != qr for x in sel):
                    sel.append({**field_expr(f, aliases[f["entity"]]), "Name": qr, "NativeReferenceName": f["prop"]})
                if f.get("label"):
                    colprops[qr] = {"displayName": f["label"]}
        pq = {"Version": 2, "From": frm, "Select": sel}
        if v.get("sort"):
            for f, _ in v["sort"]:
                if f["entity"] not in aliases:
                    aliases[f["entity"]] = f["entity"][:1].lower() + "s"
                    frm.append({"Name": aliases[f["entity"]], "Entity": f["entity"], "Type": 0})
            pq["OrderBy"] = [{"Direction": 1 if dirn == "Ascending" else 2, "Expression": field_expr(f, aliases[f["entity"]])}
                             for f, dirn in v["sort"]]
        sv["projections"] = projs
        sv["prototypeQuery"] = pq
        if colprops:
            sv["columnProperties"] = colprops
    objs = visual_objects(v)
    if objs:
        sv["objects"] = objs
    sv["vcObjects"] = container_objects(v)
    if v.get("sync"):
        sv["syncGroup"] = {"groupName": v["sync"], "fieldChanges": True, "filterChanges": True}
    return {"name": v["name"], "layouts": [{"id": 0, "position": {"x": v["x"], "y": v["y"], "z": z, "width": v["w"], "height": v["h"],
                                                                  "tabOrder": z}}], "singleVisual": sv}


def legacy_filters(v):
    if not v.get("vfilter"):
        return "[]"
    f = filter_json(v["vfilter"], "fy_" + v["name"])
    f["expression"] = f.pop("field")
    f["howCreated"] = 1
    return json.dumps([f], separators=(",", ":"))


def build_legacy():
    rd = os.path.join(PBI, STEM + "_Legacy.Report")
    if os.path.isdir(rd):
        shutil.rmtree(rd)
    os.makedirs(rd)
    dump(os.path.join(rd, "definition.pbir"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/1.0.0/schema.json",
        "version": "1.0", "datasetReference": {"byPath": {"path": "../" + SM_NAME}, "byConnection": None}})
    platform(rd, STEM + "_Legacy", "report-legacy")
    static_resources(rd)
    cfg = {"version": "5.59", "themeCollection": {"baseTheme": {"name": "CY24SU10", "version": "5.61", "type": 2},
                                                   "customTheme": {"name": THEME_FILE, "version": "5.61", "type": 1}},
           "activeSectionIndex": 0, "defaultDrillFilterOtherVisuals": True,
           "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": 1, "useEnhancedTooltips": True,
                        "useDefaultAggregateDisplayName": True},
           "objects": {"outspacePane": [{"properties": {"expanded": b(False)}}]}}
    sections = []
    for i, (name, display, vis, key) in enumerate(ALL_PAGES):
        vcs = []
        for j, v in enumerate(vis):
            z = (j + 1) * 1000
            vcs.append({"config": json.dumps(legacy_visual_config(v, z), ensure_ascii=False, separators=(",", ":")),
                        "filters": legacy_filters(v), "height": float(v["h"]), "width": float(v["w"]), "x": float(v["x"]),
                        "y": float(v["y"]), "z": float(z)})
        sections.append({"config": json.dumps({"objects": page_objects(key)}, separators=(",", ":")), "displayName": display,
                         "displayOption": 1, "filters": "[]", "height": float(H), "name": name, "ordinal": i,
                         "visualContainers": vcs, "width": float(W)})
    report = {"config": json.dumps(cfg, separators=(",", ":")), "layoutOptimization": 0,
              "resourcePackages": [
                  {"resourcePackage": {"disabled": False, "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": 202}],
                                       "name": "SharedResources", "type": 2}},
                  {"resourcePackage": {"disabled": False,
                                       "items": [{"name": THEME_FILE, "path": THEME_FILE, "type": 201}] +
                                                [{"name": bg_name(p[0]), "path": bg_name(p[0]), "type": 100} for p in PG.PAGES],
                                       "name": "RegisteredResources", "type": 1}}],
              "sections": sections}
    dump(os.path.join(rd, "report.json"), report)
    pbip(STEM + "_Legacy.pbip", STEM + "_Legacy.Report")
    print(f"PBIR-Legacy fallback report: {len(sections)} pages -> {rd}")


if __name__ == "__main__":
    write_theme()
    c, m_ = model_fields()
    build_pbir(c, m_)
    build_legacy()
