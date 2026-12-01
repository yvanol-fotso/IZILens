"""Mises à niveau idempotentes exécutées au démarrage de l'API.

L'application fonctionne même si `alembic upgrade head` n'a pas été lancé :
- tables nouvelles (liveness, KYB) créées si absentes ;
- parcours KYC plateforme à jour ;
- une seule fois (marqueur en base) : activation des modules par défaut (DEFAULT_MODULES) sur les organisations
  existantes. Ensuite, seul le back-office décide (Admin → Organisations → Modules) : un module désactivé n'est
  jamais réactivé par un redémarrage.
"""

import logging

from sqlalchemy import Column, DateTime, MetaData, String, Table, inspect, select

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
    from app.modules.kyb.models import KybCase, KybDocument

    engine = get_engine()
    existing = set(inspect(engine).get_table_names())
    platform_flags.create(bind=engine, checkfirst=True)
    for table in (LivenessSession.__table__, KybCase.__table__, KybDocument.__table__):
        if table.name not in existing:
            table.create(bind=engine, checkfirst=True)
            logger.warning("Table %s créée automatiquement (pensez à `alembic upgrade head`)", table.name)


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

    for step in (_create_missing_tables, ensure_liveness_schema, _enable_default_modules_once):
        try:
            step()
        except Exception:  # noqa: BLE001 - l'API démarre quand même ; l'erreur est dans les logs
            logger.exception("Étape de démarrage en échec : %s", step.__name__)
