# IZI LENS : Backend

API FastAPI modulaire avec PostgreSQL : authentification, KYC, KYB, OCR (PaddleOCR), liveness, comparaison faciale, crédits, facturation et webhooks.

## Démarrage

```powershell
docker compose -f ../infrastructure/deployment/docker-compose.dev.yml up -d
pip install -r requirements.txt ; pip install -r requirements.additions.txt
copy .env.example .env ; python scripts/generate_secrets.py
alembic upgrade head
python scripts/bootstrap.py --email admin@izilens.com --demo
uvicorn app.main:app --reload    # http://127.0.0.1:8000/docs
```

## Modèles de visage

YuNet et SFace (fichiers ONNX) dans `var/models/` (`FACE_MODELS_DIR`), hors Git.
Téléchargement : `python scripts/download_face_models.py`.

## KYC

- Un dossier de test renvoie les données et les images, sans revue manuelle.
- Le dossier « Go live » est validé par Kafintech, après un liveness réussi.
- Liveness par lien/QR code ou par vidéo (5 Mo maximum).
- Les clés Sandbox ne sont pas facturées ; les clés Live le sont.

## Configuration

Variables documentées dans `.env.example`.

- Stockage chiffré : disque (`STORAGE_DIR`) ou S3/R2 (`S3_*`).
- Traitement : `TASK_QUEUE=inline`, ou `redis` avec `python -m app.worker`.

## Migrations

Alembic, `0001` à `0010`. Sauvegarder la base avant `alembic upgrade head` en production.
Ne pas réécrire les migrations déjà appliquées : en ajouter une nouvelle.

## Tests

```powershell
pytest
```

État actuel : 190 réussis, 38 désactivés à réécrire.

## Limites

- Le liveness à défi n'est pas certifié (ISO 30107-3).
- L'authenticité visuelle des documents n'est pas analysée.
