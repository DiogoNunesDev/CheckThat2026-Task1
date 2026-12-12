# Runs all the experiments on dev and test, then the error analysis.
#   powershell -ExecutionPolicy Bypass -File experiments\run_all.ps1
# Takes about 24 h on an RTX 2060 (6 GB), mostly reranking. Reranking saves each finished
# claim in results/checkpoints, so after a crash just run it again and it picks up from there.
# Log: results/logs/run_all.log

# python prints warnings to stderr, don't stop on those (we check the exit code instead)
$ErrorActionPreference = "Continue"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$python = Join-Path $root ".venv\Scripts\python.exe"
$log = Join-Path $root "results\logs\run_all.log"
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$env:PYTHONIOENCODING = "utf-8"

$first = "A1 A2 A3 A4 A5 A6 A7 B1 B2 B3 B4 B1m B2m B3m B4m B2t B3t B4t C1 C2 C3".Split(" ")
$steps = @(
    (@("--split", "dev") + $first),
    @("--split", "dev", "C5"),
    (@("--split", "test") + $first),
    @("--split", "test", "C5"),
    @("--split", "dev", "C4", "C4-en", "C5-en"),
    @("--split", "test", "C4", "C4-en", "C5-en")
)

function Write-Log([string]$text) {
    Add-Content -Path $log -Encoding UTF8 -Value $text
}

function Invoke-Logged([string[]]$arguments) {
    & $python -X utf8 @arguments 2>&1 | ForEach-Object {
        $line = "$_"
        if ($line -notmatch "Loading weights|it/s\]|^\s*$") { Write-Log $line }
    }
    return $LASTEXITCODE
}

foreach ($step in $steps) {
    Write-Log "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') START main.py $($step -join ' ')"
    $code = Invoke-Logged (@("src\main.py") + $step)
    if ($code -ne 0) {
        Write-Log "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') FAILED main.py $($step -join ' ') (exit $code)"
        exit $code
    }
    Write-Log "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') DONE main.py $($step -join ' ')"
}

foreach ($split in "dev", "test") {
    Write-Log "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') START error_analysis.py --split $split"
    $code = Invoke-Logged @("src\error_analysis.py", "--split", $split)
    Write-Log "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') DONE error_analysis.py --split $split (exit $code)"
}
Write-Log "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ALL DONE"
