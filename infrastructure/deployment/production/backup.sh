#!/usr/bin/env bash
# Sauvegarde quotidienne (Docker) : dump PostgreSQL + fichiers chiffrés. Conserve 14 jours.
# Lancé chaque nuit par cron (crontab -e de l'utilisateur izilenz), voir DEPLOY.md.
set -euo pipefail

SOCK="/run/user/$(id -u)/docker.sock"
[ -S "$SOCK" ] && export DOCKER_HOST="${DOCKER_HOST:-unix://$SOCK}"

APP_DIR="${APP_DIR:-$HOME/izilens}"
COMPOSE_FILE="$APP_DIR/infrastructure/deployment/production/docker-compose.prod.yml"
BACKUP_DIR="${BACKUP_DIR:-$HOME/izilens-backups}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
dc() { docker compose -f "$COMPOSE_FILE" "$@"; }

umask 077
mkdir -p "$BACKUP_DIR"
dc exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom' > "$BACKUP_DIR/db-$STAMP.dump"
dc exec -T backend tar --create --gzip -C /var/lib/izilens storage > "$BACKUP_DIR/storage-$STAMP.tar.gz"
find "$BACKUP_DIR" -type f \( -name 'db-*.dump' -o -name 'storage-*.tar.gz' \) -mtime +14 -delete
echo "Sauvegarde terminée : $STAMP"
# Les clés DATA_ENCRYPTION_KEYS ne figurent PAS dans la sauvegarde : conservez-les séparément (coffre de secrets).
# Restauration : docker compose exec -T postgres pg_restore -U izilens -d izilens --clean < db-XXXX.dump
