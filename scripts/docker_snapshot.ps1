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

Assert-Command docker
$composeFile = Join-Path $ProjectRoot "docker-compose.yml"
$continuity = Join-Path $ProjectRoot "continuity"
Ensure-Directory $continuity
$output = Join-Path $continuity "DOCKER_SNAPSHOT.txt"

$lines = @()
$lines += "Gerado em: $(Get-Date -Format o)"
$lines += ""
$lines += "SERVIÇOS"
$lines += docker compose -f $composeFile config --services
$lines += ""
$lines += "CONTAINERS"
$lines += docker compose -f $composeFile ps -a
$lines | Set-Content -LiteralPath $output -Encoding UTF8

Write-Host "Snapshot Docker:" $output
