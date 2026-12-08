# Déploiement production IZI LENS (Docker rootless, déploiement automatique)

Serveur Ubuntu **partagé** avec une autre application. IZI LENS tourne avec le compte `izilenz`, dans **son dossier personnel**,
avec le **Docker rootless** de ce compte : aucun `sudo` n'est nécessaire pour déployer, et rien de ce qui appartient à l'autre
développeur n'est touché. Seul l'ajout de la configuration Nginx (et HTTPS) demande un administrateur, une seule fois.

```
Internet ──443──> Nginx (admin) ──127.0.0.1:13000──> dashboard ──réseau Docker──> backend ──> postgres
                         └───────127.0.0.1:18000──> backend (clients API)
```

Rien n'est joignable par IP:port : PostgreSQL n'est publié nulle part, API et dashboard ne le sont que sur `127.0.0.1`.

| Quoi | Où (compte izilenz) |
|---|---|
| Code | `~/izilens` |
| Secrets (hors git) | `~/izilens-config/{postgres,backend,dashboard}.env` |
| Version en ligne | `~/izilens-data/deployed_tag` |
| Sauvegardes | `~/izilens-backups` |
| Données (fichiers chiffrés, modèles, base) | volumes Docker du compte |

## 0. Nom de domaine, DNS, « app » et « api »
- Le serveur n'a qu'**une seule adresse IP** mais plusieurs applications : Nginx choisit laquelle répondre d'après **le nom tapé**
  (`app.izilens.com`…). D'où le nom de domaine.
- Une **entrée DNS** (type A) est une ligne chez le gestionnaire du domaine : « `app.izilens.com` = 51.161.161.250 ».
- `app.…` = le site et le dashboard (navigateur) ; `api.…` = le moteur que les logiciels des clients appellent avec une clé API.
- Pour tester sans domaine : `app.51-161-161-250.sslip.io` et `api.51-161-161-250.sslip.io` pointent tout seuls vers l'IP.

## 1. Clé du serveur vers GitHub (lecture seule) et clonage
Sur le serveur, en `izilenz` :

    ssh-keygen -t ed25519 -f ~/.ssh/github_izilens -N "" -C "vps-izilens"
    printf 'Host github.com\n  IdentityFile ~/.ssh/github_izilens\n  IdentitiesOnly yes\n' >> ~/.ssh/config
    chmod 600 ~/.ssh/config
    ssh-keyscan github.com >> ~/.ssh/known_hosts
    cat ~/.ssh/github_izilens.pub

GitHub → `yvanol-fotso/IZILens` → Settings → Deploy keys → Add deploy key (titre `vps-izilens`, « Allow write access » décoché).

    ssh -T git@github.com
    git clone -b dev git@github.com:yvanol-fotso/IZILens.git ~/izilens

## 2. Configuration (sans sudo)
    bash ~/izilens/infrastructure/deployment/production/setup-user.sh
    nano ~/izilens-config/postgres.env
    nano ~/izilens-config/backend.env
    nano ~/izilens-config/dashboard.env

- Le mot de passe PostgreSQL doit être **identique** dans `postgres.env` et dans `DATABASE_URL` de `backend.env`.
- Secrets du backend : sur votre PC, dans `backend/`, `python scripts/generate_secrets.py` (valeurs différentes du développement).
- **E-mails obligatoires** : l'inscription envoie un lien de confirmation. Renseignez `EMAIL_BACKEND=smtp` et les variables `SMTP_*` (Brevo, Resend ou Gmail gratuits). `console` est refusé en production, `disabled` bloque les inscriptions.
- Remplacez `app.example.com` / `api.example.com` par vos domaines. Aucun commentaire en fin de ligne.
- Conservez `DATA_ENCRYPTION_KEYS` dans un coffre : perdue, les pièces d'identité stockées sont illisibles.

## 3. Les conteneurs doivent survivre à la déconnexion
Avec Docker rootless, le moteur s'arrête à la déconnexion **sauf** si le compte est en mode « linger ».

    loginctl show-user izilenz | grep Linger

Si la réponse est `Linger=no`, un administrateur doit lancer **une fois** : `sudo loginctl enable-linger izilenz`.

## 4. Clé de GitHub Actions vers le serveur
Sur le serveur :

    ssh-keygen -t ed25519 -f ~/.ssh/gha_deploy -N "" -C "github-actions-izilens"
    echo "no-port-forwarding,no-agent-forwarding,no-X11-forwarding $(cat ~/.ssh/gha_deploy.pub)" >> ~/.ssh/authorized_keys
    cat ~/.ssh/gha_deploy
    ssh-keyscan -t ed25519 51.161.161.250

GitHub → Settings → Environments → **New environment** `izilens-production`, avec 4 *Environment secrets* :

| Secret | Valeur |
|---|---|
| `VPS_HOST` | 51.161.161.250 |
| `VPS_USER` | izilenz |
| `VPS_SSH_KEY` | la clé privée `gha_deploy` (de `-----BEGIN` à `END-----`) |
| `VPS_KNOWN_HOSTS` | la ligne de `ssh-keyscan` |

Ensuite : `shred -u ~/.ssh/gha_deploy ~/.ssh/gha_deploy.pub`.

## 5. Premier déploiement à la main
    bash ~/izilens/infrastructure/deployment/production/deploy.sh
    docker compose -f ~/izilens/infrastructure/deployment/production/docker-compose.prod.yml ps
    curl -i http://127.0.0.1:18000/health/ready
    curl -I http://127.0.0.1:13000/login

Le premier build télécharge PaddleOCR : plusieurs minutes. Ces `curl` ne marchent que depuis le serveur, c'est voulu.

## 6. Nginx et HTTPS (par un administrateur, une seule fois)
À transmettre à la personne qui a `sudo`. Cela **ajoute** deux fichiers, sans modifier ceux de l'autre application.

    sudo cp /home/izilenz/izilens/infrastructure/deployment/production/nginx-izilens-dashboard.conf /etc/nginx/sites-available/izilens-app
    sudo cp /home/izilenz/izilens/infrastructure/deployment/production/nginx-izilens.conf           /etc/nginx/sites-available/izilens-api
    sudo nano /etc/nginx/sites-available/izilens-app    # remplacer VOTRE-DOMAINE.com
    sudo nano /etc/nginx/sites-available/izilens-api    # idem
    sudo ln -s /etc/nginx/sites-available/izilens-app /etc/nginx/sites-enabled/
    sudo ln -s /etc/nginx/sites-available/izilens-api /etc/nginx/sites-enabled/
    sudo nginx -t && sudo systemctl reload nginx
    sudo certbot --nginx -d app.VOTRE-DOMAINE.com -d api.VOTRE-DOMAINE.com

Test de non-exposition depuis votre PC (doivent **échouer**) :

    curl -m 5 http://51.161.161.250:18000
    curl -m 5 http://51.161.161.250:13000
    curl -m 5 http://51.161.161.250:5432

## 7. Sauvegardes (cron du compte, sans sudo)
    crontab -e
    # ajouter la ligne :
    30 2 * * * /home/izilenz/izilens/infrastructure/deployment/production/backup.sh >> /home/izilenz/izilens-backups/backup.log 2>&1

## 8. Premier administrateur
    docker exec -it izilens-backend python scripts/bootstrap.py --email admin@kafintech.com
    docker exec -it izilens-backend python scripts/reset_password.py --email admin@kafintech.com

## 9. Au quotidien
1. Branche à partir de `main`, développement et tests en local.
2. Fusion dans `dev`, push (le CI tourne), tests.
3. Pull request `dev` → `main`, merge : le déploiement part tout seul (onglet **Actions**).

Si `~/izilens-config/*.env` change (hors git), relancer à la main : Actions → *Deploy (main → VPS)* → *Run workflow*.
Un déploiement qui échoue au health check revient seul à la version précédente (les migrations ne sont pas annulées).

## Dépannage
    docker compose -f ~/izilens/infrastructure/deployment/production/docker-compose.prod.yml logs --tail=100 backend
    cat ~/izilens-data/deployed_tag
