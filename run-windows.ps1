param(
    [Parameter(Mandatory = $true)]
    [string]$IsaacSimRoot,
    [string]$Duration = "0",
    [ValidateSet("demo", "demo2")]
    [string]$Mode = "demo2"
)

$ErrorActionPreference = "Stop"
$pythonBat = Join-Path $IsaacSimRoot "python.bat"
$demoScript = Join-Path $PSScriptRoot "src\isaac_sim\demo\spinning_cube.py"

if (-not (Test-Path -LiteralPath $pythonBat)) {
    throw "Isaac Sim python.bat not found: $pythonBat"
}
if (-not (Test-Path -LiteralPath $demoScript)) {
    throw "Rover demo source not found: $demoScript"
}

$env:PYTHONPATH = Join-Path $PSScriptRoot "src"
$env:ACCEPT_EULA = "Y"
$env:PRIVACY_CONSENT = "Y"

Push-Location $IsaacSimRoot
try {
    & $pythonBat $demoScript $Duration $Mode
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
