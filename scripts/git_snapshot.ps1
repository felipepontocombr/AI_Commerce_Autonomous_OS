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

Assert-Command git
$continuity = Join-Path $ProjectRoot "continuity"
Ensure-Directory $continuity
$output = Join-Path $continuity "GIT_SNAPSHOT.txt"

Push-Location $ProjectRoot
try {
    $branch = git branch --show-current
    $head = git rev-parse HEAD
    $tags = git tag --points-at HEAD
    $status = git status --short
    $remoteNames = git remote

    $lines = @()
    $lines += "Gerado em: $(Get-Date -Format o)"
    $lines += "Branch: $branch"
    $lines += "HEAD: $head"
    $lines += "Tags no HEAD: $($tags -join ', ')"
    $lines += "Remotes: $($remoteNames -join ', ')"
    $lines += ""
    $lines += "STATUS --SHORT"
    $lines += $status
    $lines | Set-Content -LiteralPath $output -Encoding UTF8
}
finally { Pop-Location }

Write-Host "Snapshot Git:" $output
