#!/usr/bin/env bash
# Migrations puis API. Une migration en échec n'empêche pas le démarrage : l'API ajoute elle-même les colonnes/tables manquantes.
set -u
cd /srv/backend
if [ -f alembic.ini ]; then
  alembic upgrade head || echo "[entrypoint] alembic a échoué (voir ci-dessus) : poursuite du démarrage"
fi
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers "${UVICORN_WORKERS:-1}" --proxy-headers --forwarded-allow-ips="*"
