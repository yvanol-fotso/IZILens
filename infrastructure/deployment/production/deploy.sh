#!/usr/bin/env bash
# Déploiement production (Docker) : build, migrations, redémarrage, health check, rollback automatique.
# Appelé par GitHub Actions (deploy.yml) après un `git reset --hard <sha>`. Utilisable à la main : bash deploy.sh
set -Eeuo pipefail

# Docker « rootless » : le démon de l'utilisateur écoute sur ce socket (utile aussi en SSH non interactif)
SOCK="/run/user/$(id -u)/docker.sock"
[ -S "$SOCK" ] && export DOCKER_HOST="${DOCKER_HOST:-unix://$SOCK}"

APP_DIR="${APP_DIR:-$HOME/izilens}"
COMPOSE_FILE="$APP_DIR/infrastructure/deployment/production/docker-compose.prod.yml"
STATE_FILE="${STATE_FILE:-$HOME/izilens-data/deployed_tag}"
API_HEALTH="${API_HEALTH:-http://127.0.0.1:18000/health/ready}"
APP_HEALTH="${APP_HEALTH:-http://127.0.0.1:13000/login}"
HEALTH_TRIES="${HEALTH_TRIES:-100}"     # 100 x 3 s : le premier démarrage charge les modèles OCR

NEW_TAG="$(git -C "$APP_DIR" rev-parse --short=12 HEAD)"
PREV_TAG="$(cat "$STATE_FILE" 2>/dev/null || true)"

log() { printf '\n==> %s\n' "$*"; }
dc()  { local tag="$1"; shift; IZILENS_TAG="$tag" docker compose -f "$COMPOSE_FILE" "$@"; }

healthy() {
  for _ in $(seq 1 "$HEALTH_TRIES"); do
    if curl -fsS --max-time 5 "$API_HEALTH" >/dev/null && curl -fsS --max-time 5 -o /dev/null "$APP_HEALTH"; then
      return 0
    fi
    sleep 3
  done
  return 1
}

log "Déploiement $NEW_TAG (précédent : ${PREV_TAG:-aucun})"

log "Construction des images"
dc "$NEW_TAG" build

log "Base de données"
dc "$NEW_TAG" up -d --wait postgres

log "Migrations"
dc "$NEW_TAG" run --rm --no-deps backend alembic upgrade head

log "Démarrage"
# --force-recreate : relit aussi les fichiers ~/izilens-config/*.env modifiés depuis le dernier déploiement
dc "$NEW_TAG" up -d --remove-orphans --force-recreate backend maintenance dashboard

if healthy; then
  install -d "$(dirname "$STATE_FILE")"
  echo "$NEW_TAG" > "$STATE_FILE"
  log "OK : $NEW_TAG en ligne"
  # Garde l'image courante et la précédente (rollback), supprime le reste
  docker images --format '{{.Repository}}:{{.Tag}}' | grep -E '^izilens-(backend|dashboard):' \
    | grep -v -e ":$NEW_TAG\$" ${PREV_TAG:+-e ":$PREV_TAG\$"} | xargs -r docker rmi || true
  docker image prune -f --filter 'label=com.izilens=1' >/dev/null || true   # uniquement nos images (serveur partagé)
  exit 0
fi

log "Health check KO : journaux puis retour arrière"
dc "$NEW_TAG" logs --tail=60 backend dashboard || true
if [ -n "$PREV_TAG" ]; then
  dc "$PREV_TAG" up -d --remove-orphans --force-recreate backend maintenance dashboard
  if healthy; then log "Rollback effectué vers $PREV_TAG (les migrations, elles, ne sont pas annulées)"; else log "Rollback KO aussi : intervention manuelle"; fi
else
  log "Aucune version précédente à restaurer"
fi
exit 1
