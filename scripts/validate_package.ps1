[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$PackagePath,
    [Parameter(Mandatory = $true)][string]$ExpectedSha256,
    [long]$ExpectedSize = 0,
    [string[]]$RequiredEntries = @()
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
if (-not (Test-Path -LiteralPath $PackagePath)) { throw "Pacote não encontrado: $PackagePath" }
$info = Get-Item -LiteralPath $PackagePath
$hash = (Get-FileHash -LiteralPath $PackagePath -Algorithm SHA256).Hash
Write-Host "Arquivo:" $info.FullName
Write-Host "Tamanho:" $info.Length
Write-Host "SHA-256:" $hash
if ($ExpectedSize -gt 0 -and $info.Length -ne $ExpectedSize) { throw "Tamanho divergente." }
if ($hash -ne $ExpectedSha256.ToUpperInvariant()) { throw "SHA-256 divergente." }
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive = [System.IO.Compression.ZipFile]::OpenRead($PackagePath)
try {
    $names = @($archive.Entries | ForEach-Object { $_.FullName })
    foreach ($entry in $RequiredEntries) {
        if ($entry -notin $names) { throw "Entrada obrigatória ausente: $entry" }
    }
    $forbidden = $names | Where-Object {
        $_ -match '(^|/)\.env$' -or $_ -match '(^|/)\.git/' -or $_ -match '(^|/)backups/' -or $_ -match '\.dump$' -or $_ -match '__pycache__' -or $_ -match '\.pyc$'
    }
    if ($forbidden) { throw "Pacote contém arquivos proibidos: $($forbidden -join ', ')" }
    Write-Host "Entradas:" $names.Count
}
finally { $archive.Dispose() }
Write-Host "Pacote validado. Nenhum arquivo foi extraído."
