# IZILens – Backend

API FastAPI (monolithe modulaire) : authentification (mot de passe, Google OpenID Connect, MFA TOTP, inscription), organisations, clés API, **module KYC** complet (parcours API et hébergé, OCR PaddleOCR, extraction de la photo du document, **liveness par défi**, **comparaison faciale**, règles de décision, revue humaine, back-office, webhooks), et les modules de plateforme : demandes publiques, contenus éditoriaux, portail développeur Sandbox/Production, centre de sécurité et rapports, facturation multi-devises, e-mails. Base de données : PostgreSQL.

| Besoin | Document |
|---|---|
| Lancer en développement (Docker pour PostgreSQL) | `docs/deployment/development.md` |
| Déployer en production (sans Docker) | `docs/deployment/production.md` |
| Appels attendus du front-end | `docs/api/frontend-integration.md` |
| Exigences, règles et critères d'acceptation : preuve par test | `docs/specifications/kyc-v1.md` |
| Brancher un liveness certifié, ajouter le KYB | `docs/architecture/module-extension.md` |
| Demandes publiques, contenus, accès développeur, sécurité, facturation | `docs/specifications/platform-modules.md` |
| Licences et sources des composants, modèles et jeux de données | `THIRD_PARTY_LICENSES.md` |

## Démarrage rapide

```powershell
docker compose -f ../infrastructure/deployment/docker-compose.dev.yml up -d
pip install -r requirements.txt ; pip install -r requirements.additions.txt
copy .env.example .env ; python scripts/generate_secrets.py     # coller les 3 secrets dans .env
alembic upgrade head
python scripts/bootstrap.py --email admin@izilens.com --demo
uvicorn app.main:app --reload                                    # http://127.0.0.1:8000/docs
```

N'installez **pas** d'autre paquet OpenCV : celui de PaddleOCR (≥ 4.8) suffit, il contient YuNet et SFace.

## Modèles de visage (important)

Le liveness et la comparaison faciale utilisent deux modèles ONNX, déjà téléchargés dans le projet :

| Modèle | Rôle | Fichier | Licence |
|---|---|---|---|
| YuNet | Détection de visage | `face_detection_yunet_2023mar.onnx` | MIT |
| SFace | Empreinte et comparaison faciale | `face_recognition_sface_2021dec.onnx` | Apache-2.0 |

- **Emplacement** : `backend/var/models/` (variable `FACE_MODELS_DIR`). Poids total : environ 39 Mo.
- **Origine** : dépôt OpenCV Zoo (`opencv/opencv_zoo`, dossiers `models/face_detection_yunet` et `models/face_recognition_sface`), sur GitHub ou Hugging Face. Détails de licence dans `THIRD_PARTY_LICENSES.md`.
- **Téléchargement automatique** : `python scripts/download_face_models.py` (ou au démarrage si `FACE_MODELS_AUTO_DOWNLOAD=true`).
- **Sans accès à GitHub** ou en production sans Internet : récupérez les deux fichiers manuellement, copiez-les dans `var/models/`, puis mettez `FACE_MODELS_AUTO_DOWNLOAD=false` dans `.env`. Ne lancez pas le script dans ce cas.
- Les noms de fichiers doivent correspondre à ceux attendus par `app/shared/image_processing/faces.py`.
- Les modèles ne sont pas versionnés dans Git (poids binaires) : chaque environnement doit les avoir dans `var/models/`.

## Configuration

Toutes les variables sont documentées dans `.env.example`. Les groupes à connaître :

- **Stockage** : `STORAGE_BACKEND=auto`. Si `S3_BUCKET` est vide, les fichiers vont dans `STORAGE_DIR` (`./var/storage`). Sinon ils vont sur S3 / Cloudflare R2 / B2 / MinIO (`S3_ENDPOINT_URL`, `S3_REGION`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_PREFIX`). Dans les deux cas, les fichiers sont chiffrés avant écriture.
- **File de traitement** : `TASK_QUEUE=inline` (développement, traitement dans le processus de l'API) ou `TASK_QUEUE=redis` (charge / production, avec `REDIS_URL` et `TASK_QUEUE_NAME`). En mode Redis, lancez un ou plusieurs workers : `python -m app.worker`.
- **Biométrie** : `FACE_MODELS_DIR`, `FACE_MODELS_AUTO_DOWNLOAD`, `FACE_MATCH_THRESHOLD` (0,363, seuil SFace), `FACE_MATCH_REVIEW_MARGIN` (0,06, zone « non concluante »), `LIVENESS_BASE_URL`, `LIVENESS_SESSION_MINUTES` (30), `LIVENESS_MAX_SUBMISSIONS` (3), `LIVENESS_TURN_RATIO`, `LIVENESS_EMAIL_ENABLED`.

## Parcours liveness

1. Le dossier est créé avec le recto du document (et le verso si besoin). L'OCR lit les champs et le pipeline extrait la photo d'identité imprimée, recadrée, chiffrée et stockée avec son empreinte faciale.
2. Le reviewer génère un lien de liveness (30 min, 3 essais, QR code, envoi e-mail facultatif). Le module `liveness` doit être activé pour l'organisation (Admin → Tenants).
3. La personne se place de face, puis tourne la tête à gauche et à droite dans un ordre aléatoire tiré par le serveur.
4. Le serveur vérifie : un seul visage par capture, rotations dans le bon ordre, même personne sur toutes les captures. Il compare ensuite le visage de face à la photo du document : au-dessus du seuil, validé ; dans la zone grise, non concluant ; en dessous, échec.
5. Le dossier part toujours en revue humaine. La décision automatique reste désactivée.

Sur téléphone, la caméra exige **https** : en local, utilisez un tunnel (cloudflared, ngrok) et renseignez `LIVENESS_BASE_URL`.

## Architecture

| Dossier | Rôle |
|---|---|
| `app/core` | Configuration, base, sécurité, exceptions, middleware, dépendances d'accès |
| `app/modules/kyc` | Dossiers, tentatives, contrôles, règles, parcours, couverture, session hébergée, liveness |
| `app/modules/backoffice` | Endpoints d'administration IZI LENS |
| `app/modules/{auth,users,organizations,api_keys,audit,webhooks}` | Identité, MFA, clients, traçabilité, notifications |
| `app/modules/{public_requests,cms,developers,security,billing,notifications}` | Demandes publiques, contenus, accès développeur, sécurité et rapports, facturation, e-mails |
| `app/shared` | OCR, validation de fichiers, traitement d'images et visages, stockage chiffré (disque ou S3/R2), libellés FR/EN |
| `app/worker` | Worker de la file Redis (`python -m app.worker`) |
| `migrations` | Alembic (0001 base, 0002 KYC V1 complet, 0003 extensions de plateforme, 0004 liveness) |
| `scripts` | `bootstrap`, `generate_secrets`, `maintenance`, `download_face_models` |
| `var/models` | Modèles de visage ONNX (YuNet, SFace), hors Git |

Si Alembic signale une révision inconnue lors de `alembic upgrade head`, copiez la valeur `revision` de `migrations/versions/0003_*.py` dans `down_revision` de `0004_liveness.py`.

## Qualité

```powershell
pytest                       # SQLite temporaire
$env:TEST_DATABASE_URL="postgresql+psycopg://izilens:izilens_dev@localhost:5432/izilens_test"; pytest
ruff check app tests scripts
```

Les tests qui supposent l'identité déclarée obligatoire (`DECLARED_IDENTITY_REQUIRED`) doivent être adaptés à la nouvelle règle (identité déclarée facultative).

## Sécurité

Argon2id, verrouillage de compte, JWT court + refresh, Google OIDC (jeton vérifié : signature, émetteur, audience, e-mail vérifié, nonce), clés API hachées (HMAC + poivre), isolation par organisation sur chaque requête, rôles et modules souscrits, jeton de session limité à un dossier, images validées sur le contenu réel et ré-encodées sans métadonnées, fichiers, photos d'identité et données personnelles chiffrés au repos (rotation de clés, y compris sur S3/R2), webhooks signés avec protection SSRF, audit en ajout seul sans donnée personnelle, limitation de débit, en-têtes de sécurité, secrets de démonstration refusés en production.

## Limites connues

Voir la section 6 de `docs/specifications/kyc-v1.md`, et en particulier :

- **Liveness à défi** (rotation de la tête dans un ordre aléatoire) : il écarte une photo imprimée ou une image figée, mais il **n'est pas certifié** (ISO 30107-3 / iBeta). Un fournisseur certifié pourra être branché sans changer le reste.
- Pas d'analyse d'authenticité visuelle du document.
- Seul le recto de la CNI camerounaise est lu par l'OCR ; les autres documents demandent un extracteur et une entrée dans la matrice de couverture.
- Sans identité déclarée, les données lues ne sont comparées à rien : le reviewer fait ce contrôle.
- Module 2 non implémenté, conservation des données à définir, limiteur de débit et OCR par processus.