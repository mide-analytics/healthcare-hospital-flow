# 08 Dashboard specification

Six pages, identical in Power BI (1920 x 1080) and Tableau (1600 x 1000). Each page: left navigation rail, NHS Blue banner,
filter strip, six KPI tiles (value, change vs same month last year, footnote), four chart cards and a "What the data says" card.

| Page | KPI tiles | Charts |
|---|---|---|
| **Overview** | 4-hour all types, 12-hour waits (Type 1), mean ambulance handover, G&A occupancy, NCTR, RTT 18 weeks | 4-hour vs trajectory (78% Mar-26, 82% Mar-27), constitutional & planning scorecard, attendances per day, G&A occupancy |
| **A&E Performance** | 4-hour all, 4-hour Type 1, attendances per day, 12-hour waits, admitted in 4 hours, left before treatment | Performance by department, 4-hour by hour of arrival, 12-hour waits trend, time-in-department bands |
| **Ambulance Handovers** | Arrivals, mean handover, within 15 min, over 45, over 60, hours lost | Mean handover by hospital, delay distribution, mean handover by hour of arrival, hours lost per day |
| **Beds & Occupancy** | G&A beds available, occupancy, escalation beds, 21+ day stays, emergency admissions, electives cancelled | Occupancy by hospital vs 92%, occupancy by specialty, emergency admissions per day, long-stay patients |
| **Discharge & Length of Stay** | NCTR, NCTR share, delay bed days, before noon, weekend discharges, emergency mean LOS | NCTR trend (months since the hub went live in Oct 2025 highlighted), delay by pathway, LOS by specialty, discharges by weekday |
| **What-if & Planned Care** | RTT list, RTT 18 weeks, 52+ weeks, scenario 4-hour, occupancy, hours lost | 4-hour by beds released, scenario table, RTT 18-week trend, 18-week by specialty |

**Design rules:** NHS identity colours (NHS Blue #005EB8, Dark Blue #003087, Bright Blue #0072CE, Light Blue #41B6E6,
Aqua Green #00A499, Pale Grey #E8EDEE background, text #212B32). Red (#DA291C) only for breaches and worse-than-last-year
changes; green (#009639) for better. One bar highlighted (latest month or worst / longest category), others grey. Frutiger
is the NHS font; the reports use Segoe UI as the fallback. No NHS logo (the trust is fictional); icons are drawn in code
(`scripts/bi/design.py`).

**Interaction:** Power BI: synced slicers (financial year, month, site and a page-specific slicer), every visual
cross-filters, nav buttons, Reset filters button, Beds Released slicer (default 40) on the What-if page. Tableau: month,
site and department / specialty / treatment-function quick filters on pages 2-6 (one data source per page), filter actions on
the main bar / trend charts (click again to clear), page navigation by the dashboard tabs (the rail shows the page captions). Tableau what-if tiles show the 40-bed scenario.
