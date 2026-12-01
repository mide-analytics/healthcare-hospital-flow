# 10 Data sources and calibration

**All data in this project is synthetic.** Thamesbrook University Hospitals NHS Foundation Trust (Thamesbrook General,
Lindenford and Fernmoor Community hospitals), Kennet & Downs ICB and Downland Ambulance Service are fictional. No real
patient, trust or NHS data is used. `scripts/generate_data.py` simulates patient-level attendances, inpatient spells and a
daily bed model, and its parameters were tuned so the trust-level results sit close to published national figures.
`scripts/eda_validate.py` checks the result and writes `reports/calibration.md`.

## Sources


| Publication (NHS England) | Used for | Link |
|---|---|---|
| A&E Attendances and Emergency Admissions (monthly) and ECDS supplementary analysis | 4-hour by department type, 12 hours from arrival, admitted / non-admitted, time-in-department bands | https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/ |
| Ambulance Quality Indicators (AQI, Systems Indicators) | Mean arrival-to-handover, handovers over 15 / 30 / 45 / 60 minutes, hours lost | https://www.england.nhs.uk/statistics/statistical-work-areas/ambulance-quality-indicators/ |
| Bed Availability and Occupancy (KH03) and the UEC daily sitrep | G&A beds available and occupied, 8am occupancy, escalation beds | https://www.england.nhs.uk/statistics/statistical-work-areas/bed-availability-and-occupancy/ |
| Discharge Delays (Acute) | Patients with no criteria to reside (NCTR), discharge pathways P0-P3, delay days | https://www.england.nhs.uk/statistics/statistical-work-areas/discharge-delays-acute-data/ |
| Consultant-led Referral to Treatment (RTT) Waiting Times | Incomplete pathways, % within 18 weeks, 52+ and 65+ week waits by treatment function | https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/ |
| 2025/26 priorities and operational planning guidance | 78% 4-hour by March 2026; 65% RTT within 18 weeks by March 2026; 12-hour and occupancy ambitions | https://www.england.nhs.uk/publication/2025-26-priorities-and-operational-planning-guidance/ |
| Urgent and emergency care plan 2025/26 | 45-minute handover maximum ("release to respond"), discharge and flow actions | https://www.england.nhs.uk/publication/urgent-and-emergency-care-plan-2025-26/ |
| Medium term planning framework 2026/27 to 2028/29 | 82% 4-hour by March 2027; RTT 18-week trajectory toward 92% by March 2029 | https://www.england.nhs.uk/publication/medium-term-planning-framework-delivering-change-together-2026-27-to-2028-29/ |
| NHS identity guidelines: colours | Dashboard palette (NHS Blue #005EB8, NHS Dark Blue #003087, Pale Grey #E8EDEE ...) | https://www.england.nhs.uk/nhsidentity/identity-guidelines/colours/ |


## Calibration result

| Metric | Thamesbrook (synthetic) | England reference | Reference |
|---|---:|---:|---|
| 4-hour, all types (Oct 2026) | 76.2% | 74.0% | A&E Attendances & Emergency Admissions, Oct 2026: 74.0% |
| 4-hour, Type 1 (Oct 2026) | 61.5% | 60.1% | Same publication: 60.1% |
| Admitted from Type 1/2 (share) | 20.0% | 18.8% | ECDS Oct 2026: 18.8% admitted |
| 12 hours from arrival, Type 1 (FY26/27 YTD) | 7.0% | 10.7% | ECDS Oct 2026: 10.7% of Type 1 & 2 |
| Admitted within 4 h, Type 1 (FY26/27 YTD) | 29.2% | 28.9% | ECDS Oct 2026: 28.9% |
| Non-admitted within 4 h, Type 1 (FY26/27 YTD) | 70.7% | 66.3% | ECDS Oct 2026: 66.3% |
| Mean ambulance handover, min (FY26/27 YTD) | 31.2 | 32.2 | AQI Oct 2026: 32:11 mean |
| G&A occupancy (FY26/27 YTD) | 92.5% | 90.9% | KH03 Q1 2026/27: 90.9% |
| NCTR share of occupied beds (FY26/27 YTD) | 11.6% | 13.0% | Discharge sitrep Sep 2026: ~13,647 / ~103k beds |
| RTT within 18 weeks (latest) | 65.0% | 65.8% | RTT Sep 2026: 65.8% |
| RTT over 52 weeks, share (latest) | 1.1% | 1.6% | RTT Sep 2026: 116,353 of 7.4m |

The trust is set slightly better than England on 4-hour and 12-hour performance and slightly worse on occupancy, the
pattern of a busy two-site acute trust with a Type 3 UTC network. The reference values are the figures that were used
when tuning the generator; check the latest release on the pages above before quoting them.

## Modelled relationships (what the simulator assumes)

* 4-hour and 12-hour performance at each Type 1 ED fall as 8am G&A occupancy rises (about 1.5
  percentage points of Type 1 4-hour performance per point of occupancy above 85%), with winter, weekday and hour-of-arrival effects.
* Handover delays rise with occupancy and fell after the 45-minute release-to-respond protocol (November 2024).
* The Transfer of Care Hub (October 2025) cut NCTR from 130 to 103
  patients a day and lifted discharges before noon from 25.8% to 33.6%.
* The what-if scenarios (`fact_whatif`) reuse the fitted site models: releasing N beds removes N occupied beds and re-scores
  each month. They are planning estimates, not forecasts.
