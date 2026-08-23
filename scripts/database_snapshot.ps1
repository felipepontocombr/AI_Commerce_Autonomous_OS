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
$output = Join-Path $continuity "DATABASE_SNAPSHOT.json"

$dbContainer = docker compose -f $composeFile ps -q database
if ([string]::IsNullOrWhiteSpace($dbContainer)) { throw "Container database não encontrado." }

$sql = @"
WITH table_counts AS (
    SELECT schemaname, relname,
           (xpath('/row/c/text()', query_to_xml(format('SELECT count(*) AS c FROM %I.%I', schemaname, relname), false, true, '')))[1]::text::bigint AS total
    FROM pg_stat_user_tables
    WHERE schemaname = 'public'
), counts_json AS (
    SELECT COALESCE(jsonb_object_agg(relname, total ORDER BY relname), '{}'::jsonb) AS counts
    FROM table_counts
)
SELECT jsonb_pretty(jsonb_build_object(
    'generated_at', now(),
    'database', current_database(),
    'postgres_version', version(),
    'alembic_version', (SELECT version_num FROM alembic_version LIMIT 1),
    'table_count', (SELECT count(*) FROM pg_tables WHERE schemaname='public'),
    'counts', (SELECT counts FROM counts_json)
));
"@

$result = docker compose -f $composeFile exec -T database psql -At -U postgres -d aicommerce -c $sql
if ($LASTEXITCODE -ne 0) { throw "Falha ao consultar snapshot do banco." }
$result | Set-Content -LiteralPath $output -Encoding UTF8
Write-Host "Snapshot do banco:" $output
