# Backend IZI LENS (FastAPI). Contexte de build : la racine du dépôt (dossier qui contient backend/ et dashboard/).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 curl postgresql-client \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/backend
COPY backend/requirements*.txt ./
RUN pip install -r requirements.lock.txt \
    && if [ -f requirements.additions.txt ]; then pip install -r requirements.additions.txt; fi \
    && pip install pypdf

COPY backend/ ./
RUN useradd -r -u 10001 -m izilens \
    && mkdir -p /var/lib/izilens/storage /var/lib/izilens/models \
    && chown -R izilens:izilens /var/lib/izilens /srv/backend
USER izilens

COPY --chown=izilens:izilens infrastructure/deployment/docker/backend-entrypoint.sh /usr/local/bin/entrypoint.sh
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=5 CMD curl -fsS http://127.0.0.1:8000/health/ready || exit 1
ENTRYPOINT ["bash", "/usr/local/bin/entrypoint.sh"]
