#!/usr/bin/env bash
# Sauvegarde Docker : dump PostgreSQL (mode A) + fichiers chiffrés. À lancer par cron. Conserve 14 jours.
set -euo pipefail
cd "$(dirname "$0")"
OUT="${BACKUP_DIR:-/var/backups/izilens}"; STAMP="$(date -u +%Y%m%dT%H%M%SZ)"; C="docker compose -f docker-compose.prod.yml"
umask 077; mkdir -p "$OUT"
$C exec -T postgres pg_dump -U izilens -Fc izilens > "$OUT/db-$STAMP.dump"
$C exec -T backend tar -czf - -C /var/lib/izilens storage > "$OUT/storage-$STAMP.tar.gz"
find "$OUT" -type f -mtime +14 -delete
echo "Sauvegarde terminée : $STAMP (conservez DATA_ENCRYPTION_KEYS à part)"
