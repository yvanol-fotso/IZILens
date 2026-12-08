#!/usr/bin/env bash
# Préparation du compte de déploiement (SANS sudo) : bash setup-user.sh
# Crée les dossiers de configuration, de données et de sauvegarde dans le dossier personnel.
set -euo pipefail

install -d -m 700 "$HOME/izilens-config" "$HOME/izilens-backups"
install -d -m 755 "$HOME/izilens-data"

for f in postgres backend dashboard; do
  [ -f "$HOME/izilens-config/$f.env" ] || { cp "$HOME/izilens/infrastructure/deployment/production/$f.env.example" "$HOME/izilens-config/$f.env"; chmod 600 "$HOME/izilens-config/$f.env"; echo "Créé : ~/izilens-config/$f.env (à remplir avec nano)"; }
done

docker compose version >/dev/null
docker info 2>/dev/null | grep -qi rootless && echo "Docker rootless : OK" || echo "Attention : Docker n'est pas en mode rootless, vérifiez l'accès au socket."
loginctl show-user "$USER" 2>/dev/null | grep -i '^Linger=' || true
echo "Linger=yes est nécessaire pour que les conteneurs restent en marche après votre déconnexion (voir DEPLOY.md, étape 3)."
