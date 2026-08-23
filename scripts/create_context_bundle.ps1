[CmdletBinding()]
param(
    [string]$ProjectRoot = "C:\Projetos\AI_Commerce_Autonomous_OS_SPRINT_220"
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$destinationDir = Join-Path $ProjectRoot "context-bundles"
New-Item -ItemType Directory -Force -Path $destinationDir | Out-Null
$name = "AI_Commerce_Context_{0}.zip" -f (Get-Date -Format "yyyyMMdd_HHmmss")
$zipPath = Join-Path $destinationDir $name

$excludedDirectoryNames = @('.git','backups','__pycache__','.pytest_cache','.venv','venv','node_modules','context-bundles')
$excludedFileNames = @('.env')
$excludedExtensions = @('.dump','.pyc','.pyo')

$stream = [System.IO.File]::Open($zipPath, [System.IO.FileMode]::CreateNew)
try {
    $archive = New-Object System.IO.Compression.ZipArchive($stream, [System.IO.Compression.ZipArchiveMode]::Create, $false)
    try {
        Get-ChildItem -LiteralPath $ProjectRoot -File -Recurse | ForEach-Object {
            $file = $_
            $relative = $file.FullName.Substring($ProjectRoot.Length).TrimStart('\\','/').Replace('\\','/')
            $segments = $relative.Split('/')
            if ($segments | Where-Object { $_ -in $excludedDirectoryNames }) { return }
            if ($file.Name -in $excludedFileNames) { return }
            if ($file.Extension -in $excludedExtensions) { return }
            if ($relative -match 'secret|token|credential' -and $relative -notmatch 'credentials\.py$') {
                Write-Warning "Revisar arquivo potencialmente sensível antes de compartilhar: $relative"
            }
            [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
                $archive, $file.FullName, $relative, [System.IO.Compression.CompressionLevel]::Optimal
            ) | Out-Null
        }
    }
    finally { $archive.Dispose() }
}
finally { $stream.Dispose() }

Write-Host "Pacote de contexto:" $zipPath
Write-Host "Tamanho:" (Get-Item -LiteralPath $zipPath).Length
Write-Host "SHA-256:" (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash
Write-Host "Revise o conteúdo antes de anexar a uma nova conversa."
