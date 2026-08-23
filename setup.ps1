Write-Host "AI Commerce Autonomous OS Setup"
if (!(Test-Path .env)) { Copy-Item .env.example .env }
Write-Host "Setup concluido"
Write-Host "Proximo passo: docker compose up -d"