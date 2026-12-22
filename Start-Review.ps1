# Local synthetic investigation workstation. Run from a trusted checkout.
param([switch]$Judge, [int]$Port = 8000, [switch]$NoBrowser)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
if ($Port -lt 1024 -or $Port -gt 65535) { throw "Use a port from 1024 to 65535." }
if ($env:RENDER_EXTERNAL_HOSTNAME) { throw "Start in a local shell without hosted settings." }
$python = Join-Path $PSScriptRoot ".venv/Scripts/python.exe"
if (!(Test-Path -LiteralPath $python)) { throw "Install the project environment first." }
$url = "http://127.0.0.1:$Port"
$previous = $env:RING_LOCAL_KEY
$process = $null
try {
    $env:RING_LOCAL_KEY = ""
    if (!$Judge) {
        $env:RING_LOCAL_KEY = & $python -c "import secrets; print(secrets.token_hex(24))"
    }
    $process = Start-Process -FilePath $python -WorkingDirectory $PSScriptRoot -ArgumentList @("-m","uvicorn","ring_review.app:app","--host","127.0.0.1","--port",$Port,"--no-access-log") -WindowStyle Hidden -PassThru
    $ready = $false
    for ($i=0; $i -lt 30; $i++) {
        Start-Sleep -Milliseconds 500
        if ($process.HasExited) { throw "Server exited. Check dependencies or choose another -Port." }
        & $python -c "import sys,httpx; c=httpx.Client(trust_env=False,timeout=2); sys.exit(0 if c.get('$url/review').is_success and c.get('$url/v1/review/catalog').json()['worlds'] else 1)" 2>$null
        if ($LASTEXITCODE -eq 0 -and !$process.HasExited) { $ready = $true; break }
    }
    if (!$ready) { throw "No verified scenario available. See reports/phase6/operations.md." }
    Write-Host "Open $url/review"
    if (!$Judge) { Write-Host "Simulated investigator key for this session only" $env:RING_LOCAL_KEY }
    if (!$NoBrowser) { Start-Process "$url/review" }
    Read-Host "Leave this console open. Press Enter to stop the workspace"
} finally {
    $env:RING_LOCAL_KEY = $previous
    if ($process -and !$process.HasExited) { Stop-Process -Id $process.Id }
}
