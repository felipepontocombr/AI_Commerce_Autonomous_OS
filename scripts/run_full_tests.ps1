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

$composeFile = Join-Path $ProjectRoot "docker-compose.yml"
$runtime = Join-Path $ProjectRoot "continuity\runtime"
Ensure-Directory $runtime
$log = Join-Path $runtime ("full_tests_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
docker compose -f $composeFile exec -T backend python -m unittest discover -s tests -p "test_*.py" -v 2>&1 | Tee-Object -FilePath $log
if ($LASTEXITCODE -ne 0) { throw "Suíte completa falhou. Log: $log" }
Copy-Item -LiteralPath $log -Destination (Join-Path $ProjectRoot "continuity\LAST_TEST_RUN.txt") -Force
Write-Host "Suíte completa aprovada. Log:" $log
