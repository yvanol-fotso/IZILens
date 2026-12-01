# Déploiement production IZI LENS (sans Docker, PostgreSQL natif)

Serveur Ubuntu 22.04/24.04. Backend : uvicorn + systemd + Nginx. Front : Vercel (ou node + systemd).

Dans les commandes ci-dessous, `INFRA` désigne le dossier `infrastructure/deployment` copié sur le serveur,
par exemple `/opt/izilens/infrastructure/deployment`.

## 1. PostgreSQL
    sudo apt install -y postgresql
    # éditer le mot de passe dans INFRA/production/postgres-setup.sql
    sudo -u postgres psql -f INFRA/production/postgres-setup.sql

## 2. Backend
    sudo useradd -r -m -d /opt/izilens izilens
    sudo mkdir -p /etc/izilens /var/lib/izilens/{storage,models}
    sudo chown -R izilens:izilens /opt/izilens /var/lib/izilens
    # déposer le code dans /opt/izilens/backend (git clone ou scp)
    cd /opt/izilens/backend
    sudo -u izilens python3.12 -m venv .venv
    sudo -u izilens .venv/bin/pip install -r requirements.lock.txt
    sudo -u izilens .venv/bin/python scripts/generate_secrets.py    # recopier les valeurs dans backend.env
    sudo cp INFRA/backend.env.production.example /etc/izilens/backend.env    # puis remplir
    sudo chown root:izilens /etc/izilens/backend.env && sudo chmod 640 /etc/izilens/backend.env

Vérifier que `DATABASE_URL` pointe vers PostgreSQL (jamais sqlite) et que les secrets ne valent pas « change-me ».

## 3. Service + Nginx + HTTPS
    sudo cp INFRA/production/izilens-backend.service /etc/systemd/system/
    sudo systemctl daemon-reload && sudo systemctl enable --now izilens-backend
    sudo cp INFRA/production/nginx-izilens.conf /etc/nginx/sites-available/izilens-api
    sudo ln -s /etc/nginx/sites-available/izilens-api /etc/nginx/sites-enabled/
    sudo nginx -t && sudo systemctl reload nginx
    sudo certbot --nginx -d api.VOTRE-DOMAINE.com

Note : la création des tables et les migrations dépendent du projet. Si le backend ne crée pas les tables
au démarrage, lancer la commande de migration du projet avant de passer à l'étape 5.

## 4. Front (Vercel)
Renseigner les variables de INFRA/frontend.env.production.example dans Vercel, puis redéployer
(les variables ne s'appliquent qu'aux NOUVEAUX déploiements).

Points d'attention :
- `BACKEND_SERVICE_URL` doit être l'URL publique HTTPS du backend, jamais 127.0.0.1.
- `BODY_SIZE_LIMIT` n'a d'effet qu'avec adapter-node. Sur Vercel, les fonctions serverless limitent la taille
  des requêtes (environ 4,5 Mo, à vérifier dans la documentation Vercel) : les envois d'images KYC peuvent être refusés.
- `GOOGLE_REDIRECT_URI` (front), `OIDC_ALLOWED_REDIRECT_URIS` (backend) et Google Cloud Console
  doivent contenir exactement la même URL.

## 5. Premier administrateur
Deux méthodes, au choix.

A. Par l'inscription : `ADMIN_EMAILS` est lu au démarrage. Après toute modification de /etc/izilens/backend.env :
    sudo systemctl restart izilens-backend
puis s'inscrire avec admin@kafintech.com sur la page d'inscription.

B. Par le script (invite le mot de passe, 12 caractères minimum, saisie invisible) :
    sudo -u izilens bash -c 'set -a; . /etc/izilens/backend.env; cd /opt/izilens/backend; .venv/bin/python scripts/bootstrap.py --email admin@kafintech.com'

Attention : bootstrap.py ne modifie JAMAIS un compte existant (il affiche « existe déjà, ignoré »).
Il ne sert donc pas à changer un mot de passe.

## 6. Mot de passe oublié ou saisi de travers
Utiliser scripts/reset_password.py (saisie demandée deux fois) :
    sudo -u izilens bash -c 'set -a; . /etc/izilens/backend.env; cd /opt/izilens/backend; .venv/bin/python scripts/reset_password.py --email admin@kafintech.com'

Conserver les mots de passe de production dans un gestionnaire de mots de passe, distincts de ceux du développement.

## 7. Vérifications
    sudo systemctl status izilens-backend
    journalctl -u izilens-backend -n 100 --no-pager
    curl -i https://api.VOTRE-DOMAINE.com/docs    # 404 attendu si DOCS_ENABLED=false

## 8. Mises à jour
    cd /opt/izilens/backend && sudo -u izilens git pull
    sudo -u izilens .venv/bin/pip install -r requirements.lock.txt
    # migrations du projet si nécessaire
    sudo systemctl restart izilens-backend