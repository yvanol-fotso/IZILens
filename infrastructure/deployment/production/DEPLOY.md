# Déploiement production IZI LENS (Docker, déploiement automatique)

IZI LENS vit dans son propre dossier (`/opt/izilens`), avec ses propres
conteneurs (préfixe `izilens-`), ses propres ports et ses propres fichiers Nginx. Rien de ce qui appartient à l'autre
développeur n'est modifié : on ne touche ni à ses fichiers Nginx existants, ni au pare-feu, ni à ses conteneurs.

Tout tourne en conteneurs : **PostgreSQL**, **API (FastAPI)**, **dashboard + site (SvelteKit)** et la tâche de maintenance.
**Nginx** (déjà sur le serveur) est la seule porte d'entrée, par nom de domaine.

```
Internet ──443──> Nginx ──127.0.0.1:13000──> dashboard ──réseau Docker──> backend ──> postgres
                    └────127.0.0.1:18000──> backend (clients API)
```

**Rien n'est joignable par IP:port** : PostgreSQL n'est publié nulle part, et l'API et le dashboard ne sont publiés que sur
`127.0.0.1` (visibles uniquement depuis le serveur lui-même). Quelqu'un qui tape `http://51.161.161.250:18000` n'obtient rien.

## 0. Nom de domaine, DNS, « app » et « api » : explications
- Le serveur n'a qu'**une seule adresse IP** (51.161.161.250) mais héberge plusieurs applications. Quand un visiteur arrive,
  Nginx regarde **le nom tapé** (`app.izilens.com`…) pour savoir à quelle application répondre. D'où le nom de domaine.
- Une **entrée DNS** (type A) est une ligne chez le gestionnaire du domaine qui dit : « `app.izilens.com` correspond à
  51.161.161.250 ». C'est celui qui possède le domaine (Kafintech, ou vous si vous l'achetez) qui la crée.
- **Deux adresses** : `app.…` = le site et le tableau de bord, que les personnes ouvrent dans leur navigateur ; `api.…` =
  le moteur (backend), que les logiciels des clients appellent avec leur clé API. Les deux arrivent sur le même serveur.
- Le nom de domaine sert aussi au **HTTPS** (le cadenas). Sans lui, la connexion sécurisée et le login Google ne marchent pas.

**Pas encore de domaine ?** Pour tester, des noms gratuits qui pointent tout seuls vers l'IP existent : `sslip.io`.
Exemple : `app.51-161-161-250.sslip.io` et `api.51-161-161-250.sslip.io` (rien à configurer chez un registrar ; certbot accepte ces noms).
Pour la vraie mise en ligne, demandez à Kafintech de créer deux sous-domaines (`app.` et `api.`) vers 51.161.161.250.

Dans les commandes ci-dessous, remplacez `VOTRE-DOMAINE.com` par ce que vous utilisez, par exemple `51-161-161-250.sslip.io`.

## 1. Clé du serveur vers GitHub (lecture seule) et clonage
Sur le serveur, connecté en `izilenz` :

    ssh-keygen -t ed25519 -f ~/.ssh/github_izilens -N "" -C "izilens-vps"
    printf 'Host github.com\n  IdentityFile ~/.ssh/github_izilens\n  IdentitiesOnly yes\n' >> ~/.ssh/config
    chmod 600 ~/.ssh/config
    cat ~/.ssh/github_izilens.pub

GitHub → dépôt → Settings → Deploy keys → Add deploy key : coller la ligne, **ne pas** cocher « write access ».

    ssh -T git@github.com            # doit répondre « Hi … You've successfully authenticated »
    sudo mkdir -p /opt/izilens && sudo chown izilenz:izilenz /opt/izilens
    git clone git@github.com:VOTRE-COMPTE/VOTRE-REPO.git /opt/izilens

## 2. Clé de GitHub Actions vers le serveur
Toujours sur le serveur :

    ssh-keygen -t ed25519 -f ~/.ssh/gha_deploy -N "" -C "github-actions-izilens"
    echo "no-port-forwarding,no-agent-forwarding,no-X11-forwarding $(cat ~/.ssh/gha_deploy.pub)" >> ~/.ssh/authorized_keys
    cat ~/.ssh/gha_deploy                       # CLÉ PRIVÉE : à copier en entier dans le secret VPS_SSH_KEY
    ssh-keyscan -t ed25519 51.161.161.250       # une ligne : à copier dans le secret VPS_KNOWN_HOSTS

Quand les secrets sont enregistrés : `shred -u ~/.ssh/gha_deploy ~/.ssh/gha_deploy.pub`.

Sur GitHub : Settings → Environments → **New environment** → nom exact **`izilens-production`**.
Dans cet environnement, ajouter 4 *Environment secrets* :

| Secret | Valeur |
|---|---|
| `VPS_HOST` | 51.161.161.250 |
| `VPS_USER` | izilenz |
| `VPS_SSH_KEY` | la clé privée `gha_deploy` (de `-----BEGIN` à `END-----`) |
| `VPS_KNOWN_HOSTS` | la ligne de `ssh-keyscan` |

(Optionnel : dans l'environnement, « Required reviewers » = vous, pour valider chaque déploiement.)

## 3. Préparer le serveur
    sudo bash /opt/izilens/infrastructure/deployment/production/install.sh
    # reconnectez-vous en SSH si le script vous a ajouté au groupe docker

Remplir les trois fichiers (voir les `*.env.example` du même dossier ; le mot de passe PostgreSQL doit être **identique**
dans `postgres.env` et dans `DATABASE_URL` de `backend.env`) :

    cd /opt/izilens/infrastructure/deployment/production
    sudo cp postgres.env.example  /etc/izilens/postgres.env
    sudo cp backend.env.example   /etc/izilens/backend.env
    sudo cp dashboard.env.example /etc/izilens/dashboard.env
    sudo nano /etc/izilens/postgres.env   # puis les deux autres
    # secrets du backend : sur votre PC, dans backend/ : python scripts/generate_secrets.py (valeurs différentes du développement)

Remplacer `app.example.com` / `api.example.com` par vos vrais domaines. Aucun commentaire en fin de ligne dans ces fichiers.
Conservez `DATA_ENCRYPTION_KEYS` dans un coffre : perdue, les pièces d'identité stockées sont illisibles.

## 4. Nginx et HTTPS
On **ajoute** deux fichiers ; les configurations existantes (celles de l'autre application) ne sont pas touchées.
D'abord, regardez ce qui existe et quels ports sont déjà pris :

    ls /etc/nginx/sites-enabled
    sudo ss -tlnp | grep -E ':(18000|13000)\b' || echo "ports 18000 et 13000 libres"

Si 18000 ou 13000 est déjà utilisé, dites-le-moi : il suffit de changer ces numéros dans `docker-compose.prod.yml`, `deploy.sh` et les deux fichiers nginx.

    cd /opt/izilens/infrastructure/deployment/production
    sudo cp nginx-izilens-dashboard.conf  /etc/nginx/sites-available/izilens-app
    sudo cp nginx-izilens.conf            /etc/nginx/sites-available/izilens-api
    sudo nano /etc/nginx/sites-available/izilens-app    # remplacer VOTRE-DOMAINE.com
    sudo nano /etc/nginx/sites-available/izilens-api    # idem
    sudo ln -s /etc/nginx/sites-available/izilens-app /etc/nginx/sites-enabled/
    sudo ln -s /etc/nginx/sites-available/izilens-api /etc/nginx/sites-enabled/
    sudo nginx -t && sudo systemctl reload nginx
    sudo certbot --nginx -d app.VOTRE-DOMAINE.com -d api.VOTRE-DOMAINE.com

`nginx -t` doit répondre « successful » avant tout rechargement : sinon, ne rechargez pas et corrigez.
Le rechargement ne coupe pas le site de l'autre développeur.

## 5. Premier déploiement
Soit en poussant sur `main` (GitHub Actions s'en charge), soit à la main la première fois pour voir les messages :

    bash /opt/izilens/infrastructure/deployment/production/deploy.sh

Le premier build télécharge PaddleOCR et ses dépendances : comptez plusieurs minutes. Ensuite :

    docker compose -f /opt/izilens/infrastructure/deployment/production/docker-compose.prod.yml ps
    curl -i https://api.VOTRE-DOMAINE.com/health/ready

Test de non-exposition (depuis votre PC, ces 3 doivent **échouer**, sans réponse) :

    curl -m 5 http://51.161.161.250:18000
    curl -m 5 http://51.161.161.250:13000
    curl -m 5 http://51.161.161.250:5432

## 6. Pare-feu et SSH (facultatif, à décider avec l'autre développeur)
Le pare-feu n'est **pas nécessaire** pour que IZI LENS soit privé (voir plus haut). Comme le serveur est partagé, n'activez
`ufw` qu'avec son accord : une règle trop stricte couperait son application. Si vous l'activez : autorisez d'abord
`OpenSSH`, `80/tcp`, `443/tcp` et tout port qu'il utilise (`sudo ss -tlnp`), et gardez une session SSH ouverte pendant le test.

Une fois la connexion par clé vérifiée, vous pouvez désactiver le mot de passe SSH de **votre** compte seulement
(un bloc `Match User izilenz` dans `/etc/ssh/sshd_config`), pour ne pas bloquer l'autre développeur.

## 7. Sauvegardes
    sudo cp /opt/izilens/infrastructure/deployment/production/izilens-backup.{service,timer} /etc/systemd/system/
    sudo systemctl daemon-reload && sudo systemctl enable --now izilens-backup.timer

## 8. Premier administrateur
Par l'inscription (`ADMIN_EMAILS` dans `backend.env`), ou par le script :

    docker exec -it izilens-backend python scripts/bootstrap.py --email admin@kafintech.com
    docker exec -it izilens-backend python scripts/reset_password.py --email admin@kafintech.com

## 9. Au quotidien
1. `git switch -c feature/xxx`, test local, commit, push (le CI tourne).
2. Pull request `feature/xxx` → `dev`, merge.
3. Pull request `dev` → `main`, merge : le déploiement part tout seul (onglet **Actions**).

Si `backend.env` ou `dashboard.env` changent (ces fichiers ne sont pas dans git), relancez le workflow à la main :
Actions → *Deploy (main → VPS)* → *Run workflow*.

Un déploiement qui échoue au health check revient seul à la version précédente (les migrations de base de données ne sont pas annulées :
écrivez-les de façon compatible avec l'ancienne version).

## Dépannage
    docker compose -f /opt/izilens/infrastructure/deployment/production/docker-compose.prod.yml logs --tail=100 backend
    docker compose -f ... ps
    cat /var/lib/izilens/.deployed_tag          # version actuellement en ligne
