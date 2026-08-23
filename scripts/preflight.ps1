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
Assert-Command git

$composeFile = Join-Path $ProjectRoot "docker-compose.yml"
$backendPath = Join-Path $ProjectRoot "backend"
$continuityPath = Join-Path $ProjectRoot "continuity"

if (-not (Test-Path -LiteralPath $composeFile)) { throw "docker-compose.yml ausente: $composeFile" }
if (-not (Test-Path -LiteralPath $backendPath)) { throw "Backend ausente: $backendPath" }

Write-Host "Projeto:" $ProjectRoot
Write-Host "Compose:" $composeFile
Write-Host "Docker:" (docker --version)
Write-Host "Git:" (git --version)
Write-Host "Serviços definidos:"
docker compose -f $composeFile config --services

Write-Host "Containers atuais:"
docker compose -f $composeFile ps -a

if (Test-Path -LiteralPath $continuityPath) {
    Write-Host "Fundação de continuidade presente."
} else {
    Write-Warning "Pasta continuity ainda não existe na raiz ativa."
}

Write-Host "Preflight concluído sem alteração de banco."
