"""Mise à niveau automatique au démarrage (idempotente) : le liveness fonctionne même si `alembic upgrade head`"""

import logging

from sqlalchemy import inspect, select

from app.core.database import get_engine, get_sessionmaker

logger = logging.getLogger("app.liveness")


def ensure_liveness_schema() -> None:
    from app.modules.biometrics.liveness.models import LivenessSession
    from app.modules.kyc import journeys
    from app.modules.kyc.models import KycJourney

    engine = get_engine()
    if not inspect(engine).has_table(LivenessSession.__tablename__):
        LivenessSession.__table__.create(bind=engine, checkfirst=True)
        logger.warning("Table %s créée automatiquement (pensez à `alembic upgrade head`)", LivenessSession.__tablename__)

    db = get_sessionmaker()()
    try:
        for row in db.scalars(select(KycJourney).where(KycJourney.code == "standard")):
            checks = list(row.required_checks or [])
            if "declared_match" in checks:
                row.required_checks = [c for c in checks if c != "declared_match"]
        journeys.ensure_platform_defaults(db)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
