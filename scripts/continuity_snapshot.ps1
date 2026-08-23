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

$scripts = Join-Path $ProjectRoot "scripts"
& (Join-Path $scripts "preflight.ps1") -ProjectRoot $ProjectRoot
& (Join-Path $scripts "git_snapshot.ps1") -ProjectRoot $ProjectRoot
& (Join-Path $scripts "docker_snapshot.ps1") -ProjectRoot $ProjectRoot
& (Join-Path $scripts "database_snapshot.ps1") -ProjectRoot $ProjectRoot
& (Join-Path $scripts "health_check.ps1") -ProjectRoot $ProjectRoot
Write-Host "Snapshot de continuidade concluído. Nenhum dado do banco foi alterado."
