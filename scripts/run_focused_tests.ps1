[CmdletBinding()]
param(
    [string]$ProjectRoot = "C:\Projetos\AI_Commerce_Autonomous_OS_SPRINT_220",
    [string]$TestFile = "test_marketplace_connectors.py"
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$composeFile = Join-Path $ProjectRoot "docker-compose.yml"
$runtime = Join-Path $ProjectRoot "continuity\runtime"
New-Item -ItemType Directory -Force -Path $runtime | Out-Null
$log = Join-Path $runtime ("focused_tests_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
docker compose -f $composeFile exec -T backend python -m unittest discover -s tests -p $TestFile -v 2>&1 | Tee-Object -FilePath $log
if ($LASTEXITCODE -ne 0) { throw "Teste focado falhou. Log: $log" }
Write-Host "Teste focado aprovado. Log:" $log
