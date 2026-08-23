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
$backupDir = Join-Path $ProjectRoot "backups"
Ensure-Directory $backupDir

$dbContainer = docker compose -f $composeFile ps -q database
if ([string]::IsNullOrWhiteSpace($dbContainer)) { throw "Container database não encontrado." }

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$name = "aicommerce_backup_$timestamp.dump"
$containerPath = "/tmp/$name"
$localPath = Join-Path $backupDir $name

docker exec $dbContainer pg_dump -U postgres -d aicommerce -Fc -f $containerPath
if ($LASTEXITCODE -ne 0) { throw "pg_dump falhou." }

docker exec $dbContainer sh -c "test -s '$containerPath'"
if ($LASTEXITCODE -ne 0) { throw "Dump vazio dentro do container." }

docker cp "${dbContainer}:$containerPath" $localPath
if ($LASTEXITCODE -ne 0) { throw "Falha ao copiar dump." }

$hash = (Get-FileHash -LiteralPath $localPath -Algorithm SHA256).Hash
$catalog = docker exec $dbContainer pg_restore -l $containerPath
if ($LASTEXITCODE -ne 0) { throw "Catálogo do backup inválido." }

Write-Host "Backup:" $localPath
Write-Host "Tamanho:" (Get-Item -LiteralPath $localPath).Length
Write-Host "SHA-256:" $hash
Write-Host "Catálogo validado."
