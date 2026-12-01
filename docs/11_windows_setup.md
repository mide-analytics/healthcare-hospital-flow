# 11 Windows setup

Project folder: `C:\Users\user\Documents\ChatGPT\8 Portfolio\healthcare-hospital-flow`

1. **Python (optional, only to rebuild):** install Python 3.11+, then in PowerShell:
   ```powershell
   cd "C:\Users\user\Documents\ChatGPT\8 Portfolio\healthcare-hospital-flow"
   python -m pip install -r requirements.txt
   powershell -ExecutionPolicy Bypass -File ".\scripts\run_all.ps1"
   ```
2. **Power BI Desktop** (current version): open `powerbi\ThamesbrookHospitalFlow.pbip`. The model reads CSVs from the
   `DataFolder` parameter (default `...\healthcare-hospital-flow\data\processed\`). If you moved the folder, change it under
   *Transform data > Edit parameters*, then **Refresh**. If the PBIR report does not open in an older Desktop build, open
   `ThamesbrookHospitalFlow_Legacy.pbip` instead. The theme is `powerbi\theme\NHSThamesbrook.json`.
3. **Tableau Desktop** (2024.2 or later): open `tableau\ThamesbrookHospitalFlow.twbx`, a packaged workbook with its data and
   background images. The unpackaged `.twb` points at `...\healthcare-hospital-flow\tableau\data` and `tableau\images`.
   To reuse the NHS palettes in your own workbooks, copy the blocks from `tableau\nhs_Preferences.tps` into
   `Documents\My Tableau Repository\Preferences.tps`.
4. Frutiger is not installed on most PCs; both tools fall back to Segoe UI.
