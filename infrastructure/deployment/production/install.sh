#!/usr/bin/env bash
# Première préparation du serveur Ubuntu (à exécuter UNE fois, avec sudo) : bash install.sh
# Docker est supposé déjà installé. Ne touche ni à Nginx existant ni au pare-feu (serveur partagé).
set -euo pipefail

DEPLOY_USER="${DEPLOY_USER:-izilenz}"

apt-get update
apt-get install -y nginx certbot python3-certbot-nginx git curl
docker compose version >/dev/null || { echo "Le plugin « docker compose » est absent"; exit 1; }
id -nG "$DEPLOY_USER" | grep -qw docker || usermod -aG docker "$DEPLOY_USER"

# Dossiers : le conteneur backend tourne en uid 10001
install -d -o 10001 -g 10001 -m 750 /var/lib/izilens/storage /var/lib/izilens/models
install -d -o "$DEPLOY_USER" -g "$DEPLOY_USER" -m 755 /opt/izilens
install -d -o "$DEPLOY_USER" -g "$DEPLOY_USER" -m 700 /var/backups/izilens
install -d -o root -g "$DEPLOY_USER" -m 750 /etc/izilens

for f in postgres backend dashboard; do
  [ -f "/etc/izilens/$f.env" ] || { install -m 640 -o root -g "$DEPLOY_USER" /dev/null "/etc/izilens/$f.env"; echo "Créé : /etc/izilens/$f.env (à remplir depuis $f.env.example)"; }
done
echo "OK. Suite : DEPLOY.md, étape 3."
