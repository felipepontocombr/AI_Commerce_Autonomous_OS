[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$BackupPath,
    [string]$ProjectRoot = "C:\Projetos\AI_Commerce_Autonomous_OS_SPRINT_220"
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
if (-not (Test-Path -LiteralPath $BackupPath)) { throw "Backup não encontrado: $BackupPath" }
$composeFile = Join-Path $ProjectRoot "docker-compose.yml"
$dbContainer = docker compose -f $composeFile ps -q database
if ([string]::IsNullOrWhiteSpace($dbContainer)) { throw "Container database não encontrado." }
$name = [System.IO.Path]::GetFileName($BackupPath)
$containerPath = "/tmp/validate_$name"
docker cp $BackupPath "${dbContainer}:$containerPath"
if ($LASTEXITCODE -ne 0) { throw "Falha ao copiar backup para validação." }
docker exec $dbContainer pg_restore -l $containerPath | Select-Object -First 100
if ($LASTEXITCODE -ne 0) { throw "Backup inválido." }
Write-Host "SHA-256:" (Get-FileHash -LiteralPath $BackupPath -Algorithm SHA256).Hash
Write-Host "Backup validado sem restauração."
