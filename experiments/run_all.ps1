# Runs every experiment on dev and test, most useful results first, then the analyses.
#
#   pwsh -File experiments\run_all.ps1        (or: powershell -ExecutionPolicy Bypass -File ...)
#
# On an RTX 2060 (6 GB) it takes about 24 hours, almost all of it reranking: Qwen3-Reranker
# scores about 29 claim-paper pairs per second and bge-reranker about 73, for 100 candidates
# per claim (4 993 dev and 8 172 test claims). A reranking run saves every claim it finishes
# in results/checkpoints, so running this script again after a stop continues where it was:
# a finished reranking is read back from its checkpoint, and the first stages are cheap
# with the cached embeddings and translations.
# The log is results/logs/run_all.log.

# Python writes warnings to stderr; they must not stop the script. A failure is the exit code.
$ErrorActionPreference = "Continue"

# Windows would otherwise sleep after its idle timeout and pause the run. This asks for
# "system required" while the script runs; it changes no setting, and the display may
# still turn off.
Add-Type -TypeDefinition 'using System.Runtime.InteropServices; public static class KeepAwake { [DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint flags); }'
[KeepAwake]::SetThreadExecutionState([uint32]2147483649) | Out-Null  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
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
