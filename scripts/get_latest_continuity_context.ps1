[CmdletBinding()]
param(
    [string]$Directory = "C:\Projetos\AI_Commerce_Autonomous_OS_SPRINT_220\backups",
    [ValidateSet("canonical", "legacy-6.11.1")]
    [string]$Mode = "canonical"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

if (-not (Test-Path -LiteralPath $Directory)) {
    throw "Diretório não encontrado: $Directory"
}

$pattern = switch ($Mode) {
    "canonical" { '^context_.+\.json$' }
    "legacy-6.11.1" { '^homologation_6_11_1_\d{14}-[0-9a-fA-F]{8}\.json$' }
}

$match = Get-ChildItem -LiteralPath $Directory -File |
    Where-Object { $_.Name -match $pattern } |
    Sort-Object LastWriteTimeUtc -Descending |
    Select-Object -First 1

if ($null -eq $match) {
    throw "Nenhum contexto compatível encontrado. Modo: $Mode"
}

Write-Output $match.FullName
