from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from cryptography.fernet import Fernet
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_PLACEHOLDER_MARKERS = ("change-me", "changeme", "example")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "IZILens API"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "production"] = "development"
    docs_enabled: bool = True
    log_level: str = "INFO"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]

    database_url: str
    db_pool_size: int = Field(default=10, ge=1, le=100)
    db_echo: bool = False

    jwt_secret: str = Field(min_length=32)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_minutes: int = Field(default=30, ge=1, le=240)
    refresh_token_days: int = Field(default=7, ge=1, le=30)
    api_key_pepper: str = Field(min_length=32)
    data_encryption_keys: str
    login_max_attempts: int = Field(default=5, ge=3, le=20)
    login_lockout_minutes: int = Field(default=15, ge=1, le=1440)

    rate_limit_enabled: bool = True
    rate_limit_login_per_minute: int = 10
    rate_limit_cases_per_minute: int = 60
    max_request_mb: int = Field(default=20, ge=1, le=100)

    # Stockage des fichiers (toujours chiffrés avant écriture).
    # "auto" : stockage objet S3 si S3_BUCKET est renseigné, sinon disque local (STORAGE_DIR).
    # Compatible AWS S3, Cloudflare R2, Backblaze B2, MinIO, Scaleway… via S3_ENDPOINT_URL.
    storage_backend: Literal["auto", "local", "s3"] = "auto"
    storage_dir: Path = Path("./var/storage")
    s3_bucket: str | None = None
    s3_endpoint_url: str | None = None  # ex. https://<account_id>.r2.cloudflarestorage.com
    s3_region: str = "auto"
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_prefix: str = "izilens"

    # File de traitement : "inline" = tâche de fond dans le processus API (développement),
    # "redis" = file Redis consommée par un ou plusieurs workers (`python -m app.worker`).
    task_queue: Literal["inline", "redis"] = "inline"
    redis_url: str = "redis://localhost:6379/0"
    task_queue_name: str = "izilens:tasks"

    # Biométrie : extraction de la photo du document, comparaison faciale, liveness actif.
    face_models_dir: Path = Path("./var/models")
    face_models_auto_download: bool = True
    face_match_threshold: float = Field(default=0.363, ge=0.0, le=1.0)  # similarité cosinus SFace
    face_match_review_margin: float = Field(default=0.06, ge=0.0, le=0.3)  # zone grise → revue humaine
    liveness_base_url: str = "http://localhost:5173/liveness"
    liveness_session_minutes: int = Field(default=30, ge=5, le=1440)
    liveness_max_submissions: int = Field(default=3, ge=1, le=10)
    liveness_turn_ratio: float = Field(default=0.10, ge=0.03, le=0.4)  # amplitude minimale de rotation
    liveness_email_enabled: bool = False  # envoi du lien par e-mail (nécessite EMAIL_BACKEND=smtp en production)

    max_upload_mb: int = Field(default=8, ge=1, le=25)
    min_image_long_side: int = 800
    min_image_short_side: int = 450

    hosted_journey_base_url: str = "http://localhost:5173/verify"
    terms_version: str = "2026-11"
    webhook_allow_http: bool = False
    webhook_timeout_seconds: float = Field(default=5.0, ge=1.0, le=30.0)
    webhook_max_attempts: int = Field(default=6, ge=1, le=12)

    email_backend: Literal["console", "smtp", "disabled"] = "console"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_starttls: bool = True
    email_from: str = "IZI LENS <no-reply@izilens.com>"
    sales_email: str | None = None
    partnerships_email: str | None = None
    support_email: str | None = None
    frontend_url: str = "http://localhost:5173"
    public_api_url: str | None = None  # adresse publique de l'API (https://api.domaine/api/v1) donnée aux intégrateurs
    mfa_issuer: str = "IZI LENS"
    public_request_limit_per_10min: int = Field(default=10, ge=1, le=1000)

    # Modules activés à la création d'une organisation (inscription ou back-office). Le back-office peut ensuite
    # activer / désactiver chaque module par organisation (Admin → Organisations).
    default_modules: Annotated[list[str], NoDecode] = ["kyc", "kyb", "liveness", "api"]
    # Accès à l'espace d'administration Kafintech par e-mail, sans passer par la base de données :
    # toute personne connectée avec une adresse listée (ou du domaine listé) devient super administrateur.
    # Ex. ADMIN_EMAILS=admin@kafintech.com,admin1@kafintech.com   ADMIN_EMAIL_DOMAINS=kafintech.com
    admin_emails: Annotated[list[str], NoDecode] = []
    admin_email_domains: Annotated[list[str], NoDecode] = []
    # Inscription libre : l'organisation est créée immédiatement et la personne en devient administratrice.
    self_signup_enabled: bool = True

    oidc_enabled: bool = False
    oidc_auto_signup: bool = True  # première connexion Google : création du compte et de l'organisation
    google_client_id: str | None = None
    google_client_secret: str | None = None
    oidc_allowed_redirect_uris: Annotated[list[str], NoDecode] = []

    ocr_lang: str = "fr"
    ocr_preload: bool = False
    ocr_review_threshold: float = Field(default=0.90, ge=0.0, le=1.0)
    ocr_min_line_score: float = Field(default=0.30, ge=0.0, le=1.0)

    @field_validator("cors_origins", "oidc_allowed_redirect_uris", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("admin_emails", "admin_email_domains", "default_modules", mode="before")
    @classmethod
    def _split_lower(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.split(",")
        if isinstance(value, list):
            return [str(item).strip().lower().lstrip("@") for item in value if str(item).strip()]
        return value

    def is_platform_admin_email(self, email: str | None) -> bool:
        if not email:
            return False
        email = email.strip().lower()
        domain = email.rsplit("@", 1)[-1]
        return email in self.admin_emails or domain in self.admin_email_domains

    @property
    def encryption_keys(self) -> list[str]:
        return [key.strip() for key in self.data_encryption_keys.split(",") if key.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def uses_object_storage(self) -> bool:
        return self.storage_backend == "s3" or (self.storage_backend == "auto" and bool(self.s3_bucket))

    @model_validator(mode="after")
    def _derive_public_links(self) -> "Settings":
        """FRONTEND_URL suffit : les liens envoyés aux personnes ne restent pas sur localhost en production."""
        base = self.frontend_url.rstrip("/")
        for name, path in (("liveness_base_url", "liveness"), ("hosted_journey_base_url", "verify")):
            if getattr(self, name) == f"http://localhost:5173/{path}":
                setattr(self, name, f"{base}/{path}")
        return self

    @model_validator(mode="after")
    def _check_consistency(self) -> "Settings":
        keys = self.encryption_keys
        if not keys:
            raise ValueError("DATA_ENCRYPTION_KEYS doit contenir au moins une clé Fernet")
        for key in keys:
            try:
                Fernet(key.encode())
            except ValueError as exc:
                raise ValueError("DATA_ENCRYPTION_KEYS contient une clé Fernet invalide") from exc
        if self.environment != "test" and not self.database_url.startswith("postgresql"):
            raise ValueError("DATABASE_URL doit pointer vers PostgreSQL")
        if self.is_production:
            secrets_in_use = (self.jwt_secret, self.api_key_pepper, self.data_encryption_keys)
            if any(marker in secret.lower() for secret in secrets_in_use for marker in _PLACEHOLDER_MARKERS):
                raise ValueError("Secrets de démonstration interdits en production")
            if "*" in self.cors_origins:
                raise ValueError("CORS_ORIGINS ne peut pas contenir '*' en production")
            if self.webhook_allow_http:
                raise ValueError("WEBHOOK_ALLOW_HTTP est interdit en production")
        if self.is_production and self.email_backend == "console":
            raise ValueError("EMAIL_BACKEND=console est interdit en production (smtp ou disabled)")
        if self.email_backend == "smtp" and not self.smtp_host:
            raise ValueError("SMTP_HOST est requis avec EMAIL_BACKEND=smtp")
        if self.storage_backend == "s3" and not self.s3_bucket:
            raise ValueError("S3_BUCKET est requis avec STORAGE_BACKEND=s3")
        if self.s3_bucket and not (self.s3_access_key_id and self.s3_secret_access_key):
            raise ValueError("S3_ACCESS_KEY_ID et S3_SECRET_ACCESS_KEY sont requis avec S3_BUCKET")
        if self.oidc_enabled and not self.google_client_id:
            raise ValueError("GOOGLE_CLIENT_ID est requis lorsque OIDC_ENABLED=true")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
