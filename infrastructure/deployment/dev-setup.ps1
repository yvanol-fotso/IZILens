# Lance PostgreSQL (Docker) puis crée/prépare l'admin. À exécuter depuis n'importe où.
# Prérequis : Docker Desktop démarré, backend\.venv activé, backend\.env avec
# DATABASE_URL=postgresql+psycopg://izilens:izilens_dev@localhost:5432/izilens
param([string]$Email = "admin@kafintech.com")
$ErrorActionPreference = "Stop"
$deploy  = $PSScriptRoot
$backend = Join-Path $deploy "..\..\backend"

docker compose -f (Join-Path $deploy "docker-compose.dev.yml") up -d --wait
if ($LASTEXITCODE -ne 0) { throw "PostgreSQL n'a pas démarré (Docker Desktop est-il lancé ?)" }

# Neutralise toute DATABASE_URL laissée dans la session PowerShell : le .env du backend fait foi
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue

Push-Location $backend
try { python scripts/bootstrap.py --email $Email } finally { Pop-Location }
