# =============================================================
# Design Image Studio - Windows PowerShell Demo Script
# =============================================================
# 用法:
#   1. cd "g:\design agent\design-image-studio"
#   2. .\demo.ps1                      # 跑 dry-run, 不需要 API Key
#   3. .\demo.ps1 -Generate            # 真实生图, 需要在 .env 里配好 ARK_API_KEY
#   4. .\demo.ps1 -Task product        # 改任务类型
#   5. .\demo.ps1 -AllDirections       # 一次跑 conservative+balanced+bold 三方向
# =============================================================

[CmdletBinding()]
param(
    [string]$Task = "poster",
    [string]$Brief = "为 AI 训练营生成一张高冲击力招生海报，强调速度、增长、实战",
    [string]$Direction = "balanced",
    [string]$Aspect = "",
    [string]$Quality = "final",
    [switch]$Generate,
    [switch]$AllDirections
)

$ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition
Push-Location $ScriptRoot

try {
    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host " Design Image Studio - Demo" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host (" Task       : {0}" -f $Task)
    Write-Host (" Brief      : {0}" -f $Brief)
    Write-Host (" Direction  : {0}" -f $Direction)
    if ($Aspect) { Write-Host (" Aspect     : {0}" -f $Aspect) }
    Write-Host (" Quality    : {0}" -f $Quality)
    $modeText = if ($Generate) { 'GENERATE (requires ARK_API_KEY)' } else { 'PROMPT-ONLY (dry run, no API call)' }
    Write-Host (" Mode       : {0}" -f $modeText)
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host ""

    if ($Generate -and -not $env:ARK_API_KEY) {
        if (Test-Path .env) {
            Write-Host "[info] Loading ARK_API_KEY from .env ..." -ForegroundColor Yellow
            Get-Content .env | ForEach-Object {
                if ($_ -match '^\s*ARK_API_KEY\s*=\s*(.+?)\s*$') {
                    $env:ARK_API_KEY = $matches[1].Trim('"').Trim("'")
                }
            }
        }
        if (-not $env:ARK_API_KEY -or $env:ARK_API_KEY -eq "your_volcengine_ark_api_key") {
            Write-Host ""
            Write-Host "[error] ARK_API_KEY is not set." -ForegroundColor Red
            Write-Host "  Please either:"
            Write-Host "  1) Copy .env.example to .env and fill in real key, or"
            Write-Host "  2) Run:  `$env:ARK_API_KEY = '<your-key>'  before this script"
            exit 1
        }
        Write-Host ("[ok] ARK_API_KEY loaded (length={0})" -f $env:ARK_API_KEY.Length) -ForegroundColor Green
        Write-Host ""
    }

    $directions = if ($AllDirections) { @('conservative','balanced','bold') } else { @($Direction) }
    $totalCode = 0

    foreach ($d in $directions) {
        if ($AllDirections) {
            Write-Host ""
            Write-Host ("------ direction = {0} ------" -f $d) -ForegroundColor Magenta
        }

        $argsList = @(
            "scripts\design_image.py",
            "--task", $Task,
            "--brief", $Brief,
            "--direction", $d,
            "--quality", $Quality
        )
        if ($Aspect) { $argsList += @("--aspect", $Aspect) }

        if (-not $Generate) {
            $argsList += "--prompt-only"
        } else {
            $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
            $outFile = Join-Path "outputs" ("{0}-{1}-{2}.png" -f $Task, $d, $stamp)
            if (-not (Test-Path "outputs")) { New-Item -ItemType Directory -Path "outputs" | Out-Null }
            $argsList += @("--output", $outFile)
            Write-Host (">> Output will be saved to: {0}" -f $outFile) -ForegroundColor Yellow
        }

        Write-Host (">> python {0}" -f ($argsList -join ' ')) -ForegroundColor Gray
        Write-Host ""

        & python @argsList
        $code = $LASTEXITCODE
        if ($code -ne 0) { $totalCode = $code }
    }

    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    if ($totalCode -eq 0) {
        Write-Host " [done] Demo finished successfully (exit=0)." -ForegroundColor Green
        if (-not $Generate) {
            Write-Host "        Re-run with -Generate to actually call the image API." -ForegroundColor Gray
        }
    } else {
        Write-Host (" [fail] Exit code: {0}" -f $totalCode) -ForegroundColor Red
    }
    Write-Host "============================================================" -ForegroundColor Cyan

    exit $totalCode
}
finally {
    Pop-Location
}
