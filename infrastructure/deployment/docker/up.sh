#!/usr/bin/env bash
# Démarre / met à jour IZI LENS en Docker : bash up.sh   (depuis ce dossier)
set -euo pipefail
cd "$(dirname "$0")"
[ -f .env ] || { echo "Créez d'abord .env : cp .env.docker.example .env"; exit 1; }
if grep -q "=GENERER" .env; then
  echo "Remplissez les valeurs GENERER de .env. Pour les secrets :"
  echo "  docker compose -f docker-compose.prod.yml run --rm --no-deps backend python scripts/generate_secrets.py"
  exit 1
fi
docker compose -f docker-compose.prod.yml up -d --build
echo "Attente de l'API…"
for i in $(seq 1 40); do
  docker compose -f docker-compose.prod.yml exec -T backend curl -fsS http://127.0.0.1:8000/health/ready >/dev/null 2>&1 && { echo "API prête."; break; }
  sleep 5
done
docker compose -f docker-compose.prod.yml ps
echo "Premier administrateur (une fois) :"
echo "  docker compose -f docker-compose.prod.yml exec backend python scripts/bootstrap.py --email admin@kafintech.com"
