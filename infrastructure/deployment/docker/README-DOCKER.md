# Production IZI LENS avec Docker

Disposition attendue du dépôt (celle de `deploy.sh`) :

```
mon-depot/
├── backend/          (app/, migrations/, scripts/, requirements.lock.txt, alembic.ini…)
├── dashboard/        (le projet SvelteKit : src/, package.json…)
└── infrastructure/deployment/docker/   (ce dossier)
```
Si votre dossier front ne s'appelle pas `dashboard`, renommez-le ou changez `dashboard/` dans `dashboard.Dockerfile`.

## Mise en route (≈ 10 minutes)

1. Sur le serveur : installer Docker (`curl -fsSL https://get.docker.com | sh`), ouvrir les ports 80 et 443, pointer les DNS `APP_DOMAIN` et `API_DOMAIN` vers le serveur.
2. Copier `docker/.dockerignore.example` à la racine du dépôt sous le nom `.dockerignore`.
3. `cd infrastructure/deployment/docker && cp .env.docker.example .env`
4. Générer les secrets : `docker compose -f docker-compose.prod.yml run --rm --no-deps backend python scripts/generate_secrets.py` (le build se fait au premier appel) et recopier `JWT_SECRET`, `API_KEY_PEPPER`, `DATA_ENCRYPTION_KEYS` dans `.env`. Remplir aussi `APP_DOMAIN`, `API_DOMAIN`, `POSTGRES_PASSWORD`, `ADMIN_EMAILS`.
5. `bash up.sh`
6. Créer le premier administrateur : `docker compose -f docker-compose.prod.yml exec backend python scripts/bootstrap.py --email admin@kafintech.com`

## Deux modes de base de données

| Mode | Réglage dans `.env` |
|---|---|
| **A. PostgreSQL dans Docker** | `COMPOSE_PROFILES=db` et `POSTGRES_PASSWORD=…` (défaut) |
| **B. PostgreSQL du serveur / managé** | `COMPOSE_PROFILES=` (vide) et `DATABASE_URL=postgresql+psycopg://izilens:MDP@host.docker.internal:5432/izilens` (pour un PostgreSQL sur l'hôte : `listen_addresses` et `pg_hba.conf` doivent accepter le réseau Docker) |

Le backend n'accepte que PostgreSQL. Les tables et colonnes manquantes sont ajoutées au démarrage ; `alembic upgrade head` est lancé aussi (une erreur Alembic n'empêche pas le démarrage).

## Exploitation

- Mise à jour : `git pull && bash up.sh`
- Logs : `docker compose -f docker-compose.prod.yml logs -f backend`
- Sauvegarde : `bash backup-docker.sh` (cron quotidien). **Gardez `DATA_ENCRYPTION_KEYS` hors du serveur.**
- Variables du front : toutes dans le même `.env` (`BODY_SIZE_LIMIT`, `ORIGIN` sont calculés).
- Première inscription impossible ? Vérifier `docker compose ... logs backend` : l'API refuse de démarrer si un secret vaut `GENERER`/`change-me`.

## E-mails

L'**inscription n'envoie aucun e-mail** (ni confirmation, ni lien de vérification). `EMAIL_BACKEND=disabled` suffit pour que vos testeurs créent un compte. Les e-mails ne servent qu'aux invitations d'équipe, au formulaire de contact et à l'envoi du lien de liveness. Pour les activer : `EMAIL_BACKEND=smtp` et `SMTP_*` (Brevo : 300 e-mails/jour gratuits, `smtp-relay.brevo.com:587` ; Resend : `smtp.resend.com:587`, utilisateur `resend`, mot de passe = clé API ; Gmail : `smtp.gmail.com:587` avec un mot de passe d'application). L'expéditeur `EMAIL_FROM` doit appartenir à un domaine vérifié chez le fournisseur.
