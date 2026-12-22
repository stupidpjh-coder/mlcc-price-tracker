$ErrorActionPreference = "Continue"
$RootDir = "D:\MLCC\mlcc_tracker_kit"
$LogDir = Join-Path $RootDir "logs"
$LogFile = Join-Path $LogDir "daily_publish.log"

if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

$Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
Add-Content -Path $LogFile -Value "=== [$Timestamp] Start daily MLCC merge and push ===" -Encoding UTF8

$env:PYTHONIOENCODING = "utf-8"
Set-Location $RootDir

$Output = & python "D:\MLCC\mlcc_tracker_kit\scripts\merge_and_push.py" --latest --push 2>&1
$ExitCode = $LASTEXITCODE

foreach ($Line in $Output) {
    Add-Content -Path $LogFile -Value $Line.ToString() -Encoding UTF8
}

$EndTimestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
Add-Content -Path $LogFile -Value "=== [$EndTimestamp] Finished with exit code $ExitCode ===" -Encoding UTF8
Add-Content -Path $LogFile -Value "" -Encoding UTF8

exit $ExitCode
