# Live progress of experiments\run_all.ps1, refreshed every few seconds. Read-only: it
# only reads the log and asks the GPU and Windows for their state.
#
#   powershell -ExecutionPolicy Bypass -File experiments\progress.ps1
#
# The steps come from run_all.ps1 and are matched with results\logs\run_all.log. The time
# left is an estimate for an RTX 2060 (6 GB); during a reranking it uses the "min left"
# that the reranker prints.

param(
    [int]$Seconds = 10,
    [switch]$Once
)

$root = Split-Path -Parent $PSScriptRoot
$runner = Join-Path $PSScriptRoot "run_all.ps1"
$log = Join-Path $root "results\logs\run_all.log"

# The step list of run_all.ps1: only its $first and $steps assignments are evaluated.
$tree = [System.Management.Automation.Language.Parser]::ParseFile($runner, [ref]$null, [ref]$null)
$assignments = $tree.FindAll({
        param($node)
        $node -is [System.Management.Automation.Language.AssignmentStatementAst] -and
        $node.Left.Extent.Text -in '$first', '$steps'
    }, $false)
foreach ($assignment in $assignments) { . ([scriptblock]::Create($assignment.Extent.Text)) }
$plan = @($steps | ForEach-Object { "main.py " + ($_ -join " ") })
$plan += "error_analysis.py --split dev", "error_analysis.py --split test"

# Hours of one experiment on the RTX 2060. A step without reranking is a first stage.
$rerankHours = @{
    "dev C5" = 4.8; "test C5" = 7.8; "dev C4" = 1.9; "test C4" = 3.1
    "dev C5-en" = 1.0; "test C5-en" = 2.0; "dev C4-en" = 0.4; "test C4-en" = 0.8
}

function Get-StepParts([string]$step) {
    $words = $step.Split(" ")
    $split = if ($words -contains "test") { "test" } else { "dev" }
    $experiments = @($words | Where-Object { $_ -match '^[ABC]\d' })
    return $split, $experiments
}

function Get-StepHours([string]$step) {
    if ($step -like "error_analysis*") { return 0.05 }
    $split, $experiments = Get-StepParts $step
    $reranked = @($experiments | Where-Object { $rerankHours.ContainsKey("$split $_") })
    if (-not $reranked) { return $(if ($split -eq "dev") { 1.0 } else { 0.5 }) }
    $total = 0.1  # the first stage that a reranking step computes again
    foreach ($name in $reranked) { $total += $rerankHours["$split $name"] }
    return $total
}

function Format-Span([double]$hours) {
    $minutes = [int][math]::Round($hours * 60)
    if ($minutes -lt 60) { return "{0}m" -f $minutes }
    return "{0}h{1:00}m" -f [math]::Floor($minutes / 60), ($minutes % 60)
}

function Get-Time([string]$line) {
    return [datetime]::ParseExact($line.Substring(0, 19), "yyyy-MM-dd HH:mm:ss", $null)
}

function Show-Progress {
    $now = Get-Date
    $lines = @(if (Test-Path $log) { Get-Content $log -Encoding UTF8 })
    # The current run begins at the last start of its first step.
    $begin = 0
    for ($i = $lines.Count - 1; $i -ge 0; $i--) {
        if ($lines[$i] -match '^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d START ' -and $lines[$i].Substring(20) -eq "START $($plan[0])") {
            $begin = $i; break
        }
    }
    $current = @($lines | Select-Object -Skip $begin)
    $events = @($current | Where-Object { $_ -match '^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d (START|DONE|FAILED) ' })

    $python = @(Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" -ErrorAction SilentlyContinue |
            Where-Object { $_.CommandLine -match 'main\.py|error_analysis\.py' })
    $finished = $current -match 'ALL DONE'

    if (-not $Once) { Clear-Host }
    Write-Host ("CheckThat! 2026 - run_all progress".PadRight(60) + $now.ToString("dd MMM HH:mm:ss")) -ForegroundColor Cyan
    if ($events) {
        $started = Get-Time $events[0]
        Write-Host ("Run started {0} ({1} ago)" -f $started.ToString("dd MMM HH:mm"), (Format-Span ($now - $started).TotalHours))
    }
    Write-Host ""

    $left = 0.0
    foreach ($step in $plan) {
        $start = $events | Where-Object { $_.Substring(20) -eq "START $step" } | Select-Object -Last 1
        $done = $events | Where-Object { $_.Substring(20).StartsWith("DONE $step") } | Select-Object -Last 1
        $failed = $events | Where-Object { $_.Substring(20).StartsWith("FAILED $step") } | Select-Object -Last 1
        $label = $step -replace '^main\.py ', '' -replace '^--split ', '' -replace '^error_analysis\.py --split ', 'analysis '
        if ($label.Length -gt 58) { $label = $label.Substring(0, 55) + "..." }
        if ($failed) {
            Write-Host ("  [FAILED]       {0}" -f $label) -ForegroundColor Red
        }
        elseif ($done) {
            $took = (Get-Time $done) - (Get-Time $start)
            Write-Host ("  [done {0,6}]  {1}" -f (Format-Span $took.TotalHours), $label) -ForegroundColor Green
        }
        elseif ($start) {
            $elapsed = ($now - (Get-Time $start)).TotalHours
            $remaining = [math]::Max(0.05, (Get-StepHours $step) - $elapsed)
            # During a reranking, its own estimate plus the experiments after it.
            $index = [array]::IndexOf($current, $start)
            $after = @($current | Select-Object -Skip $index)
            $experiment = $after | Where-Object { $_ -match '^\[(dev|test)\] (\S+)' } | Select-Object -Last 1
            $progress = $null
            if ($experiment) {
                $from = [array]::LastIndexOf($after, $experiment)
                $progress = @($after | Select-Object -Skip $from) | Where-Object { $_ -match '^\s+\d+/\d+ claims' } | Select-Object -Last 1
                if ($progress -match '(\d+) min left') {
                    $split, $experiments = Get-StepParts $step
                    $name = ($experiment -replace '^\[(dev|test)\] ', '').Trim()
                    $position = [array]::IndexOf($experiments, $name)
                    $remaining = [double]$Matches[1] / 60
                    if ($position -ge 0) {
                        foreach ($later in ($experiments | Select-Object -Skip ($position + 1))) {
                            if ($rerankHours.ContainsKey("$split $later")) { $remaining += $rerankHours["$split $later"] }
                        }
                    }
                }
            }
            $left += $remaining
            Write-Host ("  [running {0,4}]  {1}" -f (Format-Span $elapsed), $label) -ForegroundColor Yellow
            if ($experiment) { Write-Host ("                  now: {0}" -f $experiment.Trim()) -ForegroundColor Yellow }
            if ($progress) { Write-Host ("                  {0}" -f $progress.Trim()) -ForegroundColor Yellow }
        }
        else {
            $left += Get-StepHours $step
            Write-Host ("  [ ]             {0}" -f $label) -ForegroundColor DarkGray
        }
    }

    Write-Host ""
    if ($finished) {
        Write-Host "All done." -ForegroundColor Green
    }
    elseif ($python) {
        Write-Host ("About {0} left, ending around {1} (estimate)" -f (Format-Span $left), $now.AddHours($left).ToString("ddd dd MMM HH:mm"))
    }
    else {
        Write-Host "No experiment is running. If the run stopped, start run_all.ps1 again: it continues where it was." -ForegroundColor Red
    }

    $gpu = & nvidia-smi '--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu' '--format=csv,noheader,nounits' 2>$null
    if ($gpu) {
        $g = $gpu.Split(",") | ForEach-Object { $_.Trim() }
        Write-Host ("GPU {0}% busy, {1} / {2} MB, {3} C" -f $g[0], $g[1], $g[2], $g[3])
    }

    Write-Host ""
    Write-Host "Last lines of results\logs\run_all.log:" -ForegroundColor DarkGray
    $current | Where-Object { $_ -notmatch 'HF_TOKEN' } | Select-Object -Last 8 | ForEach-Object {
        $text = if ($_.Length -gt 100) { $_.Substring(0, 97) + "..." } else { $_ }
        Write-Host "  $text" -ForegroundColor DarkGray
    }
    Write-Host ""
    Write-Host "Refreshes every $Seconds s. Closing this window does not stop the run." -ForegroundColor DarkGray
}

if (-not $Once) { $Host.UI.RawUI.WindowTitle = "CheckThat! run_all - progress" }
do {
    Show-Progress
    if (-not $Once) { Start-Sleep -Seconds $Seconds }
} while (-not $Once)
