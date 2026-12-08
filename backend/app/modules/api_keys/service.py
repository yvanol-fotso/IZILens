import uuid
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.enums import UserRole
from app.core.exceptions import Forbidden, NotFound, Unauthorized
from app.core.principal import Principal
from app.core.security import digests_match, generate_api_key, keyed_digest, parse_api_key_prefix
from app.core.time import as_utc, utcnow
from app.modules.api_keys.models import ApiKey
from app.modules.audit import service as audit
from app.modules.organizations.models import Organization

_LAST_USED_REFRESH = timedelta(minutes=1)


ENVIRONMENTS = ("sandbox", "production")


def _active(db: Session, organization_id: uuid.UUID, environment: str) -> ApiKey | None:
    return db.scalar(
        select(ApiKey)
        .where(ApiKey.organization_id == organization_id, ApiKey.environment == environment, ApiKey.revoked_at.is_(None))
        .order_by(ApiKey.created_at.desc())
    )


def _issue(db: Session, organization: Organization, environment: str, actor_id: uuid.UUID | None) -> tuple[ApiKey, str]:
    """Crée une clé et conserve une copie chiffrée pour pouvoir la ré-afficher."""
    from app.core.crypto import get_cipher

    full_key, prefix, key_hash = generate_api_key(environment)
    api_key = ApiKey(
        environment=environment,
        organization_id=organization.id,
        created_by_user_id=actor_id,
        name="Sandbox" if environment == "sandbox" else "Live",
        prefix=prefix,
        key_hash=key_hash,
        secret_enc=get_cipher().encrypt(full_key.encode()).decode(),
    )
    db.add(api_key)
    db.flush()
    return api_key, full_key


def _reveal(api_key: ApiKey) -> str | None:
    from app.core.crypto import DecryptionError, get_cipher

    if not api_key.secret_enc:
        return None
    try:
        return get_cipher().decrypt(api_key.secret_enc.encode()).decode()
    except DecryptionError:
        return None


def ensure_key(db: Session, organization: Organization, environment: str, actor_id: uuid.UUID | None = None) -> tuple[ApiKey, str]:
    """Renvoie la clé active (copiable) de l'environnement ; la crée si elle n'existe pas ou n'est plus récupérable."""
    current = _active(db, organization.id, environment)
    if current is not None:
        raw = _reveal(current)
        if raw is not None:
            return current, raw
        current.is_active, current.revoked_at = False, utcnow()  # ancienne clé non récupérable : remplacée
    api_key, raw = _issue(db, organization, environment, actor_id)
    audit.record(
        db,
        action="api_key.created",
        resource_type="api_key",
        resource_id=api_key.id,
        organization_id=organization.id,
        details={"prefix": api_key.prefix, "environment": environment},
    )
    return api_key, raw


def _view(api_key: ApiKey | None, raw: str | None) -> dict | None:
    if api_key is None:
        return None
    return {
        "id": str(api_key.id),
        "prefix": api_key.prefix,
        "environment": api_key.environment,
        "key": raw,
        "created_at": api_key.created_at.isoformat() if api_key.created_at else None,
        "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None,
    }


def overview(db: Session, principal: Principal) -> dict:
    """Clés de l'organisation : sandbox toujours disponible et copiable ; Live une fois l'abonnement validé."""
    if principal.organization_id is None:
        raise Forbidden("Une organisation est requise", code="ORGANIZATION_REQUIRED")
    organization = db.get(Organization, principal.organization_id)
    sandbox, raw = ensure_key(db, organization, "sandbox", principal.actor_id)
    live = _active(db, organization.id, "production") if organization.live_status == "live" else None
    db.commit()
    return {
        "sandbox": _view(sandbox, raw),
        "live": _view(live, _reveal(live) if live else None),
        "live_status": organization.live_status,
        "plan_code": organization.plan_code,
        "credits_balance": organization.credits_balance,
    }


def rotate(db: Session, principal: Principal, environment: str) -> dict:
    """Remplace la clé d'un environnement (l'ancienne cesse de fonctionner) — à utiliser en cas de fuite."""
    if environment not in ENVIRONMENTS:
        raise NotFound("Environnement inconnu", code="ENVIRONMENT_NOT_FOUND")
    organization = db.get(Organization, principal.organization_id)
    if environment == "production" and organization.live_status != "live":
        raise Forbidden("Passez en Live pour obtenir une clé de production", code="PRODUCTION_ACCESS_REQUIRED")
    current = _active(db, organization.id, environment)
    if current is not None:
        current.is_active, current.revoked_at = False, utcnow()
    api_key, _ = _issue(db, organization, environment, principal.actor_id)
    audit.record(
        db,
        action="api_key.rotated",
        resource_type="api_key",
        resource_id=api_key.id,
        principal=principal,
        details={"prefix": api_key.prefix, "environment": environment},
    )
    db.commit()
    return overview(db, principal)


def list_api_keys(db: Session, principal: Principal) -> list[ApiKey]:
    return list(
        db.scalars(
            select(ApiKey).where(ApiKey.organization_id == principal.organization_id).order_by(ApiKey.created_at.desc())
        ).all()
    )


def authenticate_api_key(db: Session, raw_key: str, ip: str | None) -> Principal:
    """Résout une clé API en identité ; toute anomalie renvoie le même message pour ne rien révéler."""
    invalid = Unauthorized("Clé API invalide", code="INVALID_API_KEY")
    prefix = parse_api_key_prefix(raw_key)
    if prefix is None:
        raise invalid
    row = db.execute(
        select(ApiKey, Organization).join(Organization, Organization.id == ApiKey.organization_id).where(ApiKey.prefix == prefix)
    ).first()
    if row is None:
        raise invalid
    api_key, organization = row
    if not digests_match(keyed_digest(raw_key), api_key.key_hash):
        raise invalid
    now = utcnow()
    expired = api_key.expires_at is not None and as_utc(api_key.expires_at) <= now
    if not api_key.is_active or api_key.revoked_at is not None or expired or not organization.is_active:
        raise invalid
    if api_key.last_used_at is None or now - as_utc(api_key.last_used_at) > _LAST_USED_REFRESH:
        api_key.last_used_at = now
        db.commit()
    return Principal(
        kind="api_key",
        actor_id=api_key.id,
        organization_id=organization.id,
        role=UserRole.INTEGRATION,
        enabled_modules=frozenset(organization.enabled_modules),
        ip=ip,
        sandbox=api_key.environment == "sandbox" or not organization.production_enabled,
    )
