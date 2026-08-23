[CmdletBinding()]
param(
    [string]$ProjectRoot = "C:\Projetos\AI_Commerce_Autonomous_OS_SPRINT_220"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Assert-Command {
    param([Parameter(Mandatory = $true)][string]$Name)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Comando obrigatório não encontrado: $Name"
    }
}

function Ensure-Directory {
    param([Parameter(Mandatory = $true)][string]$Path)
    New-Item -ItemType Directory -Force -Path $Path | Out-Null
}

$runtime = Join-Path $ProjectRoot "continuity\runtime"
Ensure-Directory $runtime
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$log = Join-Path $runtime "diagnostics_$timestamp.txt"
$composeFile = Join-Path $ProjectRoot "docker-compose.yml"

$lines = @()
$lines += "Gerado em: $(Get-Date -Format o)"
$lines += ""
$lines += "DOCKER PS"
$lines += docker compose -f $composeFile ps -a
$lines += ""
$lines += "BACKEND LOGS"
$lines += docker compose -f $composeFile logs backend --tail 250
$lines += ""
$lines += "WORKER LOGS"
$lines += docker compose -f $composeFile logs connector_worker --tail 250
$lines += ""
$lines += "GIT STATUS"
Push-Location $ProjectRoot
try { $lines += git status --short } finally { Pop-Location }
$lines | Set-Content -LiteralPath $log -Encoding UTF8
Write-Host "Diagnóstico:" $log
