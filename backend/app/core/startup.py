"""Mises à niveau idempotentes exécutées au démarrage de l'API.

L'application fonctionne même si `alembic upgrade head` n'a pas été lancé :
- tables nouvelles (liveness, KYB) créées si absentes ;
- parcours KYC plateforme à jour ;
- une seule fois (marqueur en base) : activation des modules par défaut (DEFAULT_MODULES) sur les organisations
  existantes. Ensuite, seul le back-office décide (Admin → Organisations → Modules) : un module désactivé n'est
  jamais réactivé par un redémarrage.
"""

import logging

from sqlalchemy import Column, DateTime, MetaData, String, Table, inspect, select, text

from app.core.database import get_engine, get_sessionmaker
from app.core.time import utcnow

logger = logging.getLogger("app.startup")

_flags_metadata = MetaData()
platform_flags = Table(
    "platform_flags",
    _flags_metadata,
    Column("key", String(80), primary_key=True),
    Column("applied_at", DateTime(timezone=True), nullable=False),
)

MODULES_FLAG = "default_modules_v2"  # kyc + kyb + liveness + api


def _flag_applied(connection, key: str) -> bool:
    return connection.execute(select(platform_flags.c.key).where(platform_flags.c.key == key)).first() is not None


def _create_missing_tables() -> None:
    from app.modules.biometrics.liveness.models import LivenessSession
    from app.modules.credits.models import CreditTransaction
    from app.modules.kyb.models import KybCase, KybDocument
    from app.modules.platform_content.models import LegalDocument, PricingVersion

    engine = get_engine()
    existing = set(inspect(engine).get_table_names())
    platform_flags.create(bind=engine, checkfirst=True)
    for table in (LivenessSession.__table__, KybCase.__table__, KybDocument.__table__, CreditTransaction.__table__, PricingVersion.__table__, LegalDocument.__table__):
        if table.name not in existing:
            table.create(bind=engine, checkfirst=True)
            logger.warning("Table %s créée automatiquement (pensez à `alembic upgrade head`)", table.name)


_NEW_COLUMNS = [
    ("organizations", "credits_balance", "INTEGER NOT NULL DEFAULT 0"),
    ("organizations", "live_status", "VARCHAR(20) NOT NULL DEFAULT 'live'"),
    ("organizations", "plan_code", "VARCHAR(40)"),
    ("organizations", "onboarding_case_id", "VARCHAR(36)"),
    ("kyc_cases", "is_onboarding", "BOOLEAN NOT NULL DEFAULT FALSE"),
    ("users", "email_verified_at", "TIMESTAMP WITH TIME ZONE"),
    ("api_keys", "secret_enc", "TEXT"),
    ("organizations", "suspended_at", "TIMESTAMP WITH TIME ZONE"),
    ("organizations", "suspended_reason", "VARCHAR(300)"),
]
LEGACY_CREDITS = 100  # organisations déjà existantes : crédits de départ, accès Live conservé


def _ensure_columns() -> None:
    """Ajoute les colonnes apparues depuis la dernière version (équivalent de la migration Alembic 0006)."""
    engine = get_engine()
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    added: set[tuple[str, str]] = set()
    for table, column, ddl in _NEW_COLUMNS:
        if table not in tables or column in {c["name"] for c in inspector.get_columns(table)}:
            continue
        with engine.begin() as connection:
            connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
        added.add((table, column))
        logger.warning("Colonne %s.%s ajoutée automatiquement", table, column)
    if ("organizations", "live_status") in added:
        with engine.begin() as connection:
            connection.execute(text("UPDATE organizations SET live_status = 'sandbox' WHERE production_enabled = FALSE"))
    if ("users", "email_verified_at") in added:  # comptes existants : adresse considérée comme vérifiée
        with engine.begin() as connection:
            connection.execute(text("UPDATE users SET email_verified_at = CURRENT_TIMESTAMP"))
    if ("organizations", "credits_balance") in added:
        with engine.begin() as connection:
            connection.execute(text(f"UPDATE organizations SET credits_balance = {LEGACY_CREDITS}"))


def _enable_default_modules_once() -> None:
    from app.common.constants import default_modules
    from app.modules.organizations.models import Organization

    engine = get_engine()
    with engine.begin() as connection:
        if _flag_applied(connection, MODULES_FLAG):
            return
    wanted = default_modules()
    db = get_sessionmaker()()
    try:
        for organization in db.scalars(select(Organization)):
            current = list(organization.enabled_modules or [])
            merged = sorted(set(current) | set(wanted))
            if merged != sorted(current):
                organization.enabled_modules = merged
        db.execute(platform_flags.insert().values(key=MODULES_FLAG, applied_at=utcnow()))
        db.commit()
        logger.info("Modules par défaut activés sur les organisations existantes : %s", ", ".join(wanted))
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def run() -> None:
    from app.modules.biometrics.liveness.bootstrap import ensure_liveness_schema

    for step in (_create_missing_tables, _ensure_columns, ensure_liveness_schema, _enable_default_modules_once):
        try:
            step()
        except Exception:  # noqa: BLE001 - l'API démarre quand même ; l'erreur est dans les logs
            logger.exception("Étape de démarrage en échec : %s", step.__name__)
