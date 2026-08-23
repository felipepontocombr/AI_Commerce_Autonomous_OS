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

$baseUrl = "http://localhost:8000"
$checks = @(
    "$baseUrl/",
    "$baseUrl/scheduler/health",
    "$baseUrl/marketplace-connectors/supported"
)
foreach ($url in $checks) {
    try {
        $response = Invoke-RestMethod -Method Get -Uri $url -TimeoutSec 15
        Write-Host "OK:" $url
        $response | ConvertTo-Json -Depth 10
    }
    catch { throw "Health check falhou em $url. $($_.Exception.Message)" }
}
