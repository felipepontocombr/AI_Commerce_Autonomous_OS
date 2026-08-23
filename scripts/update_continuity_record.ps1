[CmdletBinding()]
param(
    [string]$ProjectRoot = "C:\Projetos\AI_Commerce_Autonomous_OS_SPRINT_220",
    [Parameter(Mandatory = $true)][string]$Stage,
    [Parameter(Mandatory = $true)][string]$Event,
    [Parameter(Mandatory = $true)][ValidateSet("COMPLETED","HOMOLOGATED","FAILED","PENDING")][string]$Status,
    [string]$Evidence = "",
    [string]$NextAction = "",
    [switch]$ApprovedByHuman
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
if (-not $ApprovedByHuman) {
    throw "Atualização do registro exige -ApprovedByHuman após aprovação explícita."
}
$continuity = Join-Path $ProjectRoot "continuity"
New-Item -ItemType Directory -Force -Path $continuity | Out-Null
$ledger = Join-Path $continuity "EXECUTION_LEDGER.jsonl"
$entry = [ordered]@{
    timestamp = (Get-Date).ToString("o")
    stage = $Stage
    event = $Event
    status = $Status
    evidence = $Evidence
    next_action = $NextAction
    human_approval = $true
}
($entry | ConvertTo-Json -Depth 10 -Compress) | Add-Content -LiteralPath $ledger -Encoding UTF8
Write-Host "Entrada anexada ao ledger:" $ledger
Write-Host "Revise e atualize PROJECT_STATE.md e PROJECT_STATE.json com os valores comprovados."
