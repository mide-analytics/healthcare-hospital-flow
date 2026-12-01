# Windows PowerShell equivalent of run_all.sh. Run from anywhere:
#   & "C:\Users\user\Documents\ChatGPT\8 Portfolio\healthcare-hospital-flow\scripts\run_all.ps1"
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot
$steps = @(
  "scripts\generate_data.py", "scripts\clean_transform.py", "scripts\eda_validate.py",
  "scripts\bi\build_semantic_model.py", "scripts\bi\design.py", "scripts\bi\build_report.py",
  "scripts\bi\build_tableau_data.py", "scripts\bi\build_tableau.py", "scripts\build_docs.py"
)
foreach ($s in $steps) {
  Write-Host ">> python $s"
  & python "$ProjectRoot\$s"
  if ($LASTEXITCODE -ne 0) { throw "Step failed: $s" }
}
Write-Host "Done. Open powerbi\ThamesbrookHospitalFlow.pbip and tableau\ThamesbrookHospitalFlow.twbx"
