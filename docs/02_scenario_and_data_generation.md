# 02 Scenario and data generation

Run `python scripts/generate_data.py` (seed fixed in `scripts/config.py`, so results repeat). It simulates
1 April 2024 to 31 October 2026 (FY2024/25, FY2025/26 and months 1-7 of FY2026/27), after a 300-day bed-model warm-up.

| Raw extract (`data/raw/`) | Shape | Notes |
|---|---|---|
| `ecds_attendances` | One row per A&E attendance | Arrival, departure, department, age band, arrival mode, disposition, handover time, neighbourhood |
| `apc_spells` | One row per inpatient spell | Admission / discharge time, specialty, method, discharge-ready date, pathway |
| `sitrep_beds_daily` | One row per site per day | 8am G&A beds, escalation beds, NCTR count, long stays |
| `sitrep_beds_specialty_daily` | Site x specialty x day | Beds available / occupied |
| `rtt_incomplete_monthly` | Month x treatment function | Incomplete pathways by weeks waited |
| `ref_neighbourhoods` | One row per neighbourhood | IMD decile, Core20 flag, population |

**Events built into the timeline**
* Nov 2024: 45-minute ambulance release-to-respond protocol.
* Winter 2024/25: severe flu season, peak occupancy 99.6% in 2025-02.
* Oct 2025: Transfer of Care Hub and discharge-to-assess expansion; SDEC extended at Thamesbrook General.

**Data quality issues injected on purpose** (duplicates, upper-case codes, departure before arrival, missing departure or
handover times, unmapped postcodes, open spells, missing discharge-ready dates, missing sitrep lines) are fixed or flagged by
`scripts/clean_transform.py`; see [05 Data quality report](05_data_quality_report.md).
