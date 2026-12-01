"""Build the Power BI semantic model in TMDL (Power BI Project / .pbip format).

Output: powerbi/<Stem>.SemanticModel/      (Stem = config file_stem, ThamesbrookHospitalFlow)
Reads : data/processed/*.csv (column types inferred, overridable below) + scripts/bi/measures.py
Data  : every table is loaded by Power Query from the DataFolder parameter
        (default C:\\Users\\user\\Documents\\ChatGPT\\8 Portfolio\\<project>\\data\\processed\\).
Also writes powerbi/Model.dax (all measures) and powerbi/queries/*.pq (Power Query M per table) for the public repo.
SYNTHETIC DATA - fictional NHS trust.
"""
import csv
import json
import os
import re
import shutil
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import config as CFG  # noqa: E402
from measures import M  # noqa: E402

STEM = CFG.P["file_stem"]
PROC = os.path.join(ROOT, "data", "processed")
OUT = os.path.join(ROOT, "powerbi", STEM + ".SemanticModel")
DEFAULT_FOLDER = "C:\\Users\\user\\Documents\\ChatGPT\\8 Portfolio\\" + CFG.P["project_slug"] + "\\data\\processed\\"
NS = uuid.UUID("7a2d3b63-7b54-4e5f-8b68-566c74617261")

TABLES = ["dim_date", "dim_site", "dim_department", "dim_age_band", "dim_specialty", "dim_neighbourhood", "dim_time_band",
          "dim_handover_band", "fact_ed_attendance", "fact_spell", "fact_beds_daily", "fact_beds_specialty_daily",
          "fact_rtt_monthly", "fact_whatif", "ref_trajectory", "ref_targets"]
KIND = {t: ("Dimension" if t.startswith("dim_") else "Fact" if t.startswith("fact_") else "Reference") for t in TABLES}
# (from_table, from_column, to_table, to_column[, inactive])
RELS = [
    ("fact_ed_attendance", "arrival_date", "dim_date", "date"), ("fact_ed_attendance", "dept_id", "dim_department", "dept_id"),
    ("dim_department", "site_id", "dim_site", "site_id"), ("fact_ed_attendance", "age_band", "dim_age_band", "age_band"),
    ("fact_ed_attendance", "nbh_code", "dim_neighbourhood", "nbh_code"),
    ("fact_ed_attendance", "time_band_id", "dim_time_band", "time_band_id"),
    ("fact_ed_attendance", "handover_band_id", "dim_handover_band", "handover_band_id"),
    ("fact_spell", "admit_date", "dim_date", "date"), ("fact_spell", "discharge_date", "dim_date", "date", True),
    ("fact_spell", "site_id", "dim_site", "site_id"), ("fact_spell", "specialty", "dim_specialty", "specialty"),
    ("fact_spell", "age_band", "dim_age_band", "age_band"), ("fact_spell", "nbh_code", "dim_neighbourhood", "nbh_code"),
    ("fact_beds_daily", "date", "dim_date", "date"), ("fact_beds_daily", "site_id", "dim_site", "site_id"),
    ("fact_beds_specialty_daily", "date", "dim_date", "date"), ("fact_beds_specialty_daily", "site_id", "dim_site", "site_id"),
    ("fact_beds_specialty_daily", "specialty", "dim_specialty", "specialty"),
    ("fact_rtt_monthly", "month_start", "dim_date", "date"),
    ("fact_whatif", "month_start", "dim_date", "date"), ("fact_whatif", "site_id", "dim_site", "site_id"),
    ("ref_trajectory", "month_start", "dim_date", "date"),
]
FORCE_TEXT = {"nbh_code"}
SORT_BY = {
    ("dim_date", "month_label"): "month_index", ("dim_date", "month_name"): "fy_month_num", ("dim_date", "day_of_week"): "day_of_week_num",
    ("dim_date", "hub_period"): "hub_period_order", ("dim_site", "site_name"): "site_order", ("dim_site", "site_short"): "site_order",
    ("dim_department", "dept_name"): "dept_order", ("dim_department", "dept_short"): "dept_order",
    ("dim_department", "dept_type"): "dept_type_order", ("dim_age_band", "age_band"): "age_order",
    ("dim_specialty", "specialty"): "specialty_order", ("dim_specialty", "specialty_short"): "specialty_order",
    ("dim_time_band", "time_band"): "time_band_id", ("dim_handover_band", "handover_band"): "handover_band_id",
    ("fact_spell", "delay_band"): "delay_band_order", ("dim_neighbourhood", "imd_quintile"): "imd_quintile_order",
    ("ref_targets", "kpi"): "kpi_order",
}
DATA_CATEGORY = {("dim_neighbourhood", "latitude"): "Latitude", ("dim_neighbourhood", "longitude"): "Longitude",
                 ("dim_site", "latitude"): "Latitude", ("dim_site", "longitude"): "Longitude"}
FORMATS = {"latitude": "0.0000", "longitude": "0.0000", "four_hour_trajectory": "0.0%", "twelve_hour_trajectory": "0.0%",
           "occupancy_target": "0%", "target": "0.0%", "handover_min": "#,0.0", "handover_lost_min": "#,0.0"}
HIDE = {"month_index", "day_of_week_num", "hub_period_order", "site_order", "dept_order", "dept_type_order", "age_order",
        "specialty_order", "delay_band_order", "imd_quintile_order", "kpi_order", "fy_start_year"}
TYPE_MAP = {  # spec type -> (TMDL dataType, M type, formatString)
    "Integer": ("int64", "Int64.Type", "0"),
    "Decimal": ("double", "type number", "#,0.00"),
    "Text": ("string", "type text", None),
    "Boolean": ("boolean", "type logical", None),
    "Date": ("dateTime", "type date", "yyyy-mm-dd"),
    "DateTime": ("dateTime", "type datetime", "yyyy-mm-dd hh:nn"),
}


def tag(*parts):
    return str(uuid.uuid5(NS, "|".join(parts)))


SIMPLE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def q(name):
    return name if SIMPLE.match(name) else "'" + name.replace("'", "''") + "'"


def infer(table):
    """Infer spec types from up to 20k sampled CSV rows."""
    with open(os.path.join(PROC, table + ".csv"), newline="", encoding="utf-8") as fh:
        rd = csv.reader(fh)
        header = next(rd)
        vals = [set() for _ in header]
        for i, row in enumerate(rd):
            for j, v in enumerate(row):
                if v != "" and len(vals[j]) < 400:
                    vals[j].add(v)
            if i > 20000:
                break
    out = []
    for h, vs in zip(header, vals):
        if h in FORCE_TEXT or not vs:
            t = "Text"
        elif all(v in ("True", "False") for v in vs):
            t = "Boolean"
        elif all(re.fullmatch(r"-?\d+", v) for v in vs):
            t = "Integer"
        elif all(re.fullmatch(r"-?\d+(\.\d+)?([eE]-?\d+)?", v) for v in vs):
            t = "Decimal"
        elif all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) for v in vs):
            t = "Date"
        elif all(re.fullmatch(r"\d{4}-\d{2}-\d{2}( \d{2}:\d{2}:\d{2})?", v) for v in vs):
            t = "DateTime" if any(":" in v for v in vs) else "Date"
        else:
            t = "Text"
        out.append((h, t))
    return out


def rows(table):
    with open(os.path.join(PROC, table + ".csv"), "rb") as fh:
        return sum(1 for _ in fh) - 1


FK = {(r[0], r[1]) for r in RELS}


def hidden(table, col):
    return ((table, col) in FK and not table.startswith("dim_")) or col in HIDE


def tmdl_column(table, name, typ):
    dt, _, fmt = TYPE_MAP[typ]
    fmt = FORMATS.get(name, fmt)
    L = [f"\tcolumn {q(name)}", f"\t\tdataType: {dt}"]
    if table == "dim_date" and name == "date":
        L.append("\t\tisKey")
    if fmt:
        L.append(f"\t\tformatString: {fmt}")
    if hidden(table, name):
        L.append("\t\tisHidden")
    L.append(f"\t\tlineageTag: {tag(table, 'col', name)}")
    cat = DATA_CATEGORY.get((table, name))
    if cat:
        L.append(f"\t\tdataCategory: {cat}")
    L.append("\t\tsummarizeBy: none")
    L.append(f"\t\tsourceColumn: {name}")
    sb = SORT_BY.get((table, name))
    if sb:
        L.append(f"\t\tsortByColumn: {sb}")
    L += ["", "\t\tannotation SummarizationSetBy = User", ""]
    return L


def m_source_csv(table, cols):
    type_pairs = ", ".join('{"%s", %s}' % (c, TYPE_MAP[t][1]) for c, t in cols)
    return [
        "let",
        f'    Source = Csv.Document(File.Contents(DataFolder & "{table}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        "    BlanksToNull = Table.ReplaceValue(Promoted, \"\", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted)),",
        f"    Typed = Table.TransformColumnTypes(BlanksToNull, {{{type_pairs}}}, \"en-US\")",
        "in",
        "    Typed",
    ]


def partition_block(name, m_lines):
    L = [f"\tpartition {q(name)} = m", "\t\tmode: import", "\t\tsource = ```"]
    L += ["\t\t\t\t" + ln for ln in m_lines]
    L += ["\t\t\t\t```", ""]
    return L


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines).rstrip("\n") + "\n")


HELPERS = {
    "Beds Released": {
        "desc": "What-if parameter: NCTR patients discharged on time across the trust (beds released, 0-120)",
        "cols": [("Beds Released", "Integer", "0")],
        "m": ['let',
              '    Source = Table.FromList(List.Transform({0..12}, each _ * 10), Splitter.SplitByNothing(), {"Beds Released"}),',
              '    Typed = Table.TransformColumnTypes(Source, {{"Beds Released", Int64.Type}})',
              'in',
              '    Typed'],
    },
}


def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    d = os.path.join(OUT, "definition")
    tables_dir = os.path.join(d, "tables")
    os.makedirs(tables_dir)
    qdir = os.path.join(ROOT, "powerbi", "queries")
    if os.path.isdir(qdir):
        shutil.rmtree(qdir)
    os.makedirs(qdir)
    table_names, col_index, spec = [], {}, {}
    for tn in TABLES:
        cols = infer(tn)
        spec[tn] = cols
        L = [f"/// {KIND[tn]} - {rows(tn):,} rows (synthetic)", f"table {q(tn)}", f"\tlineageTag: {tag(tn)}"]
        if tn == "dim_date":
            L.append("\tdataCategory: Time")
        L.append("")
        for c, typ in cols:
            L += tmdl_column(tn, c, typ)
        if tn == "dim_date":
            L += ["\thierarchy Calendar", f"\t\tlineageTag: {tag(tn, 'hier')}", ""]
            for lvl, col in (("Financial Year", "financial_year"), ("Quarter", "fy_year_quarter"), ("Month", "month_label"), ("Day", "date")):
                L += [f"\t\tlevel {q(lvl)}", f"\t\t\tlineageTag: {tag(tn, 'lvl', lvl)}", f"\t\t\tcolumn: {col}", ""]
        mq = m_source_csv(tn, cols)
        L += partition_block(tn, mq)
        L += ["\tannotation PBI_ResultType = Table"]
        write(os.path.join(tables_dir, tn + ".tmdl"), L)
        write(os.path.join(qdir, tn + ".pq"), ["// " + tn + " - Power Query M (DataFolder = folder holding the processed CSVs)"] + mq)
        table_names.append(tn)
        col_index[tn] = [c for c, _ in cols]
    for hn, h in HELPERS.items():
        L = [f"/// {h['desc']}", f"table {q(hn)}", f"\tlineageTag: {tag(hn)}", ""]
        for cn, typ, fmt in h["cols"]:
            L += [f"\tcolumn {q(cn)}", f"\t\tdataType: {TYPE_MAP[typ][0]}"]
            if fmt:
                L.append(f"\t\tformatString: {fmt}")
            L += [f"\t\tlineageTag: {tag(hn, 'col', cn)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {cn}"]
            sb = h.get("sort", {}).get(cn)
            if sb:
                L.append(f"\t\tsortByColumn: {q(sb)}")
            L += ["", "\t\tannotation SummarizationSetBy = User", ""]
        L += partition_block(hn, h["m"])
        L += ["\tannotation PBI_ResultType = Table"]
        write(os.path.join(tables_dir, hn + ".tmdl"), L)
        write(os.path.join(qdir, hn.strip("_").replace(" ", "_") + ".pq"), ["// " + hn + " - helper table"] + h["m"])
        table_names.append(hn)
        col_index[hn] = [c for c, _, _ in h["cols"]]
    # measures
    L = ["/// All KPI measures (see docs/07_kpi_catalogue.md), organised in display folders by page",
         "table _Measures", f"\tlineageTag: {tag('_Measures')}", ""]
    dax = ["// " + CFG.P["model_title"] + " - all DAX measures (table _Measures). Generated by scripts/bi/build_semantic_model.py", ""]
    for folder, name, expr, fmt, desc in M:
        if desc:
            L.append(f"\t/// {desc}")
        if "\n" in expr:
            L.append(f"\tmeasure {q(name)} = ```")
            L += ["\t\t\t" + ln if ln.strip() else "" for ln in expr.split("\n")]
            L.append("\t\t\t```")
        else:
            L.append(f"\tmeasure {q(name)} = {expr.strip()}")
        if fmt:
            L.append(f"\t\tformatString: {fmt}")
        L.append(f"\t\tdisplayFolder: {folder}")
        L.append(f"\t\tlineageTag: {tag('_Measures', name)}")
        L.append("")
        dax += [f"// [{folder}] {desc}".rstrip(), f"[{name}] =", *["    " + ln for ln in expr.strip().split("\n")],
                f"    // format: {fmt}" if fmt else "", ""]
    L += ["\tcolumn Placeholder", "\t\tdataType: string", "\t\tisHidden", f"\t\tlineageTag: {tag('_Measures', 'col')}",
          "\t\tsummarizeBy: none", "\t\tsourceColumn: Placeholder", "", "\t\tannotation SummarizationSetBy = User", ""]
    L += partition_block("_Measures", ["let", "    Source = #table(type table [Placeholder = text], {})", "in", "    Source"])
    L += ["\tannotation PBI_ResultType = Table"]
    write(os.path.join(tables_dir, "_Measures.tmdl"), L)
    write(os.path.join(ROOT, "powerbi", "Model.dax"), dax)
    table_names.insert(0, "_Measures")
    # relationships
    L = []
    for rel in RELS:
        ft, fc, tt, tc = rel[:4]
        assert fc in col_index[ft], (ft, fc)
        assert tc in col_index[tt], (tt, tc)
        L += [f"relationship {tag('rel', ft, fc, tt, tc)}"]
        if len(rel) > 4 and rel[4]:
            L.append("\tisActive: false")
        L += [f"\tfromColumn: {q(ft)}.{q(fc)}", f"\ttoColumn: {q(tt)}.{q(tc)}", ""]
    write(os.path.join(d, "relationships.tmdl"), L)
    write(os.path.join(d, "expressions.tmdl"), [
        "/// Folder holding the processed CSVs - change in Transform data > Manage parameters (keep the trailing backslash)",
        f'expression DataFolder = "{DEFAULT_FOLDER}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        f"\tlineageTag: {tag('expr', 'DataFolder')}", "", "\tannotation PBI_ResultType = Text"])
    order = ["DataFolder"] + table_names
    L = ["model Model", "\tculture: en-GB", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tsourceQueryCulture: en-GB",
         "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
         "annotation __PBI_TimeIntelligenceEnabled = 0", "",
         "annotation PBI_QueryOrder = " + json.dumps(order, ensure_ascii=False), "",
         'annotation PBI_ProTooling = ["DevMode"]', ""]
    L += [f"ref table {q(tn)}" for tn in table_names]
    write(os.path.join(d, "model.tmdl"), L)
    write(os.path.join(d, "database.tmdl"), ["database", "\tcompatibilityLevel: 1567"])
    with open(os.path.join(OUT, "definition.pbism"), "w", encoding="utf-8") as fh:
        json.dump({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                   "version": "4.2", "settings": {}}, fh, indent=2)
    with open(os.path.join(OUT, ".platform"), "w", encoding="utf-8") as fh:
        json.dump({"$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
                   "metadata": {"type": "SemanticModel", "displayName": STEM},
                   "config": {"version": "2.0", "logicalId": tag("logical", "semanticmodel")}}, fh, indent=2)
    with open(os.path.join(ROOT, "powerbi", "_column_inventory.json"), "w") as fh:
        json.dump({t: dict(c) for t, c in spec.items()}, fh, indent=1)
    print(f"Semantic model: {len(table_names)} tables, {len(RELS)} relationships, {len(M)} measures -> {OUT}")
    return spec


if __name__ == "__main__":
    build()
