# Hospital flow & A&E performance (NHS, synthetic data)

Repository: [https://github.com/mide-analytics/healthcare-hospital-flow](https://github.com/mide-analytics/healthcare-hospital-flow)

An NHS board-style dashboard for a fictional acute trust, **Thamesbrook University Hospitals NHS Foundation Trust**, built
in **Power BI** and **Tableau** from a Python pipeline. It follows patients from the front door to discharge: the 4-hour
standard (78% interim and 82% targets), 12-hour waits, ambulance handovers, G&A bed occupancy, no criteria to reside
(NCTR) and discharge delays, length of stay, emergency admissions, performance by site and department, and an RTT headline.

> **Synthetic data.** The trust, its hospitals, Kennet & Downs ICB and Downland Ambulance Service are fictional. Volumes and
> performance are calibrated to published NHS England statistics ([sources](docs/10_data_sources_and_calibration.md)).
> No real patient data.

## Headlines (Oct 2026)

| Measure | Latest | Target |
|---|---:|---:|
| 4-hour, all types | 76.2% | 78% Mar-26, 82% Mar-27 |
| 4-hour, Type 1 EDs | 61.5% | |
| 12 hours from arrival, Type 1 | 7.6% | local 8% |
| Mean ambulance handover | 33.1 min | 15 min (45 min maximum) |
| G&A bed occupancy | 93.5% | 92% |
| NCTR share of occupied beds | 11.3% | local 9% |
| RTT within 18 weeks | 65.0% | 65% Mar-26, 70% trust plan Mar-27 |

Releasing 40 beds by discharging NCTR patients on time lifts modelled 4-hour performance (2026/27 year to date) from
76.4% to 80.0%. See [insights](docs/09_insights_and_recommendations.md).

## Dashboard pages
1. **Overview**: six KPI tiles vs same month last year, 4-hour vs trajectory, planning scorecard, attendances, occupancy.
2. **A&E Performance**: by department, hour of arrival, 12-hour waits, time-in-department bands.
3. **Ambulance Handovers**: mean handover by hospital, delay distribution, by hour, crew hours lost.
4. **Beds & Occupancy**: occupancy by hospital and specialty, emergency admissions, long-stay patients.
5. **Discharge & Length of Stay**: NCTR trend, delay by pathway, LOS by specialty, discharges by weekday.
6. **What-if & Planned Care**: beds-released scenarios and the RTT headline.

NHS identity colours throughout (NHS Blue #005EB8 and Dark Blue #003087 on Pale Grey #E8EDEE); red is used only for breaches.

![4-hour trend](reports/figures/fig1_four_hour_trend.png)

## What is in this repository
| Folder | Contents |
|---|---|
| `scripts/` | Python: data generation, cleaning, validation, and the generators for the Power BI project and Tableau workbook |
| `data/sample/` | 500-row sample of every model table |
| `docs/` | Case study, business problem, data dictionary, DQ report, star schema, KPI catalogue, dashboard spec, insights, sources |
| `reports/` | Findings, calibration and EDA figures |
| `powerbi/` | All DAX (`Model.dax`), Power Query (`queries/*.pq`), theme, README |
| `tableau/` | README, palettes (`nhs_Preferences.tps`), interactivity and label-density reports |

The Power BI project and Tableau workbook files themselves are not in this repository. Rebuild them locally with `scripts/run_all.sh` (`scripts/run_all.ps1` on Windows).

## Rebuild
```bash
python -m pip install -r requirements.txt
bash scripts/run_all.sh
```

Case study: [docs/case-study.md](docs/case-study.md). Windows setup: [docs/11_windows_setup.md](docs/11_windows_setup.md).
