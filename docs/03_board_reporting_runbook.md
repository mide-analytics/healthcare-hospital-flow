# 03 Monthly board reporting runbook

1. Drop the new month's extracts into `data/raw/` (or rerun `scripts/generate_data.py` for the demo).
2. Run `scripts/run_all.ps1` (Windows) or `bash scripts/run_all.sh`. It cleans the data, writes the DQ report, the findings
   and calibration, rebuilds the Power BI project and the Tableau workbook, and refreshes the docs.
3. Read `docs/05_data_quality_report.md`; chase departments with missing departure or handover times before publishing.
4. Power BI: open `powerbi/ThamesbrookHospitalFlow.pbip`, **Refresh**, check the Overview scorecard, publish to the service.
5. Tableau: open `tableau/ThamesbrookHospitalFlow.twbx` and publish to Tableau Server / Cloud or Tableau Public.
6. Update the "What the data says" narrative if the latest month changes the story (it is generated from `reports/findings.json`).
