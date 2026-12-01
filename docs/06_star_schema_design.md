# 06 Star schema design

Power BI model (`powerbi/Model.dax`, `powerbi/queries/*.pq`): 18 tables, 22 single-direction many-to-one relationships
(one inactive), 283 measures in `_Measures`.

| Facts | Grain | Dimensions |
|---|---|---|
| `fact_ed_attendance` | Attendance | date (arrival), department -> site, age band, time band, handover band, neighbourhood |
| `fact_spell` | Inpatient spell | date (admission, active; discharge, inactive and used with `USERELATIONSHIP`), site, specialty |
| `fact_beds_daily` | Site x day | date, site |
| `fact_beds_specialty_daily` | Site x specialty x day | date, site, specialty |
| `fact_rtt_monthly` | Month x treatment function | date (month start) |
| `fact_whatif` | Month x site x beds released | date, site, `Beds Released` (disconnected what-if table, 0-120 step 10) |

Reference tables: `ref_targets` (national and local targets), `ref_trajectory` (monthly 4-hour trajectory to 78% / 82%).

`dim_date` carries the NHS financial year (April-March) hierarchy **Financial Year > Quarter > Month > Day**, with sort-by
columns so months sort April first. Site latitude / longitude have data categories. Measures are ratio-of-sums, so they
add up correctly across sites, departments and months; "same month last year" deltas use `DATEADD(..., -12, MONTH)`.

Tableau uses 11 pre-aggregated extracts in `tableau/data/` (built by `scripts/bi/build_tableau_data.py`) with the same
definitions; last-year values are precomputed as `Py ...` columns, so the workbook needs no table calculations or parameters.
