# Case study: hospital flow and A&E performance (NHS, synthetic)

**The ask.** A fictional two-site acute trust, Thamesbrook University Hospitals NHS FT, missed the 78% 4-hour ambition
for March 2026 (77.6%) and must reach 82% by March 2027. The board wanted one dashboard covering the
whole patient flow, front door to discharge, in both Power BI and Tableau.

**What I built**
* A Python pipeline that simulates 31 months of patient-level A&E attendances (736,937 after cleaning), 140,538 inpatient
  spells and a daily bed model, calibrated to NHS England statistics (A&E, ECDS, AQI, KH03, discharge sitrep, RTT).
* Realistic data quality problems, then a cleaning step with a published DQ report.
* A star schema with 283 DAX measures (Power BI) and an 11-extract Tableau workbook with the same definitions.
* Six NHS-branded pages: Overview, A&E Performance, Ambulance Handovers, Beds & Occupancy, Discharge & Length of Stay,
  What-if & Planned Care.

**What it shows** (synthetic data)
* Oct 2026: 4-hour 76.2% (all types), 61.5% at Type 1 EDs; the gap is
  at the Type 1 EDs and in patients aged 80+.
* Occupancy is above 92% in 27 of 31 months; two thirds of 12-hour waits are admitted patients.
* The Transfer of Care Hub cut NCTR patients by about 27 a day.
* Releasing 40 beds through on-time discharge lifts modelled 4-hour from 76.4% to 80.0%.

**Skills:** Python (pandas, NumPy, matplotlib, Pillow), data simulation and calibration, data quality, dimensional
modelling, DAX, Power Query, Power BI PBIR / TMDL, Tableau (LODs, filter actions, dashboard design), NHS performance standards.
