import uuid
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import Forbidden, Unauthorized, ValidationFailed
from app.core.principal import Principal
from app.core.security import (
    create_token,
    decode_token,
    hash_password,
    password_needs_rehash,
    verify_password,
)
from app.core.time import as_utc, utcnow
from app.modules.audit import service as audit
from app.modules.auth.schemas import TokenPair
from app.modules.organizations.models import Organization
from app.modules.users.models import User

_INVALID = "Identifiants invalides"


def _invalid_credentials() -> Unauthorized:
    return Unauthorized(_INVALID, code="INVALID_CREDENTIALS")


def _organization_usable(db: Session, user: User) -> bool:
    if user.organization_id is None:
        return True
    organization = db.get(Organization, user.organization_id)
    return organization is not None and organization.is_active


def issue_tokens(user: User) -> TokenPair:
    common = {"user_id": user.id, "organization_id": user.organization_id, "role": user.role, "token_version": user.token_version}
    access, expires_in = create_token(token_type="access", **common)
    refresh, _ = create_token(token_type="refresh", **common)
    return TokenPair(access_token=access, refresh_token=refresh, expires_in=expires_in)


def authenticate(db: Session, email: str, password: str, ip: str | None, mfa_code: str | None = None) -> TokenPair:
    settings = get_settings()
    user = db.scalar(select(User).where(User.email == email.lower()))
    now = utcnow()
    locked = user is not None and user.locked_until is not None and as_utc(user.locked_until) > now
    password_ok = verify_password(password, user.password_hash if user else None)

    if user is None or locked or not password_ok or not user.is_active or not _organization_usable(db, user):
        if user is not None and not locked:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= settings.login_max_attempts:
                user.locked_until = now + timedelta(minutes=settings.login_lockout_minutes)
                user.failed_login_attempts = 0
        audit.record(
            db,
            action="auth.login_failed",
            resource_type="user",
            resource_id=user.id if user else None,
            organization_id=user.organization_id if user else None,
            details={"ip": ip, "locked": bool(locked)},
        )
        db.commit()
        raise _invalid_credentials()

    if user.email_verified_at is None:
        db.rollback()
        raise Forbidden("Confirmez votre adresse e-mail avant de vous connecter.", code="EMAIL_NOT_VERIFIED")

    from app.modules.auth import mfa

    if mfa.is_enabled(db, user.id):
        if not mfa_code:
            raise Unauthorized("Code d'authentification requis", code="MFA_REQUIRED")
        if not mfa.check_login_code(db, user, mfa_code):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= settings.login_max_attempts:
                user.locked_until = now + timedelta(minutes=settings.login_lockout_minutes)
                user.failed_login_attempts = 0
            audit.record(
                db,
                action="auth.mfa_failed",
                resource_type="user",
                resource_id=user.id,
                organization_id=user.organization_id,
                details={"ip": ip},
            )
            db.commit()
            raise Unauthorized("Code d'authentification invalide", code="INVALID_MFA_CODE")
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    _promote_platform_admin(db, user)
    ensure_organization(db, user)
    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    audit.record(
        db,
        action="auth.login_succeeded",
        resource_type="user",
        resource_id=user.id,
        organization_id=user.organization_id,
        details={"ip": ip},
    )
    db.commit()
    return issue_tokens(user)


def refresh_tokens(db: Session, refresh_token: str) -> TokenPair:
    claims = decode_token(refresh_token, "refresh")
    user = db.get(User, uuid.UUID(claims["sub"]))
    if user is None or not user.is_active or claims.get("ver", 0) != user.token_version or not _organization_usable(db, user):
        raise Unauthorized("Session invalide", code="INVALID_TOKEN")
    return issue_tokens(user)


def change_password(db: Session, principal: Principal, current_password: str, new_password: str) -> None:
    user = db.get(User, principal.actor_id)
    if user is None or not verify_password(current_password, user.password_hash):
        raise ValidationFailed("Mot de passe actuel incorrect", code="WRONG_PASSWORD")
    if current_password == new_password:
        raise ValidationFailed("Le nouveau mot de passe doit être différent", code="PASSWORD_UNCHANGED")
    user.password_hash = hash_password(new_password)
    user.token_version += 1  # invalide les autres sessions
    audit.record(db, action="auth.password_changed", resource_type="user", resource_id=user.id, principal=principal)
    db.commit()


def _promote_platform_admin(db: Session, user: User) -> None:
    """E-mail listé dans ADMIN_EMAILS / ADMIN_EMAIL_DOMAINS : accès à l'espace d'administration Kafintech."""
    from app.common.enums import PLATFORM_ROLES, UserRole

    if not get_settings().is_platform_admin_email(user.email) or user.role in PLATFORM_ROLES:
        return
    previous = user.role
    user.role = UserRole.SUPER_ADMIN
    user.organization_id = None
    user.token_version += 1
    audit.record(
        db,
        action="auth.promoted_platform_admin",
        resource_type="user",
        resource_id=user.id,
        details={"from": str(previous), "reason": "ADMIN_EMAILS"},
    )


def ensure_organization(db: Session, user: User) -> None:
    """Compte tenant sans organisation (anciennes inscriptions) : on la crée maintenant, active."""
    from app.common.constants import default_modules
    from app.common.enums import PLATFORM_ROLES, UserRole
    from app.modules.developers.service import _slug_for

    if user.organization_id is not None or user.role in PLATFORM_ROLES or user.role == UserRole.INTEGRATION:
        return
    name = _default_org_name(user.full_name, user.email)
    organization = Organization(name=name, slug=_slug_for(db, None, name), is_active=True, enabled_modules=default_modules())
    db.add(organization)
    db.flush()
    from app.modules.credits.service import start_trial

    start_trial(db, organization)
    user.organization_id, user.role = organization.id, UserRole.ADMIN
    user.token_version += 1
    audit.record(
        db,
        action="organization.created",
        resource_type="organization",
        resource_id=organization.id,
        organization_id=organization.id,
        details={"modules": organization.enabled_modules, "via": "login_without_organization"},
    )


def create_account(
    db: Session,
    *,
    full_name: str,
    email: str,
    password_hash: str | None,
    organization_name: str | None,
    ip: str | None,
    verified: bool = False,
) -> User:
    """Crée le compte ET son organisation (active, modules par défaut) ; la personne en devient administratrice.

    Une adresse de l'équipe Kafintech (ADMIN_EMAILS / ADMIN_EMAIL_DOMAINS) crée un super administrateur sans organisation.
    """
    from sqlalchemy.exc import IntegrityError

    from app.common.constants import default_modules
    from app.common.enums import UserRole
    from app.core.exceptions import Conflict
    from app.modules.developers.service import _slug_for

    email = email.strip().lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise Conflict("Un compte existe déjà avec cette adresse. Connectez-vous.", code="EMAIL_ALREADY_USED")
    organization = None
    if get_settings().is_platform_admin_email(email):
        role = UserRole.SUPER_ADMIN
    else:
        role = UserRole.ADMIN
        name = (organization_name or "").strip() or _default_org_name(full_name, email)
        organization = Organization(
            name=name[:120], slug=_slug_for(db, None, name), is_active=True, enabled_modules=default_modules()
        )
        db.add(organization)
        db.flush()
        from app.modules.credits.service import start_trial

        start_trial(db, organization)
    user = User(
        email=email,
        full_name=full_name.strip(),
        role=role,
        organization_id=organization.id if organization else None,
        password_hash=password_hash,
        email_verified_at=utcnow() if verified else None,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise Conflict("Un compte existe déjà avec cette adresse. Connectez-vous.", code="EMAIL_ALREADY_USED") from exc
    if organization is not None:
        audit.record(
            db,
            action="organization.created",
            resource_type="organization",
            resource_id=organization.id,
            organization_id=organization.id,
            details={"modules": organization.enabled_modules, "via": "self_signup"},
        )
    audit.record(
        db,
        action="auth.registered",
        resource_type="user",
        resource_id=user.id,
        organization_id=user.organization_id,
        details={"ip": ip, "role": str(role)},
    )
    return user


def _default_org_name(full_name: str, email: str) -> str:
    domain = email.rsplit("@", 1)[-1].split(".")[0]
    public = {"gmail", "yahoo", "hotmail", "outlook", "live", "icloud", "proton", "protonmail", "aol", "gmx", "yandex"}
    return domain.capitalize() if domain and domain not in public else f"Organisation de {full_name.strip()}"


def register(
    db: Session, *, full_name: str, email: str, password: str, ip: str | None, organization_name: str | None = None
) -> dict:
    """Inscription libre : compte + organisation créés ; un e-mail avec un lien à durée limitée confirme l'adresse."""
    from app.core.exceptions import Forbidden

    if not get_settings().self_signup_enabled and not get_settings().is_platform_admin_email(email):
        raise Forbidden("Les inscriptions sont fermées. Contactez Kafintech.", code="SIGNUP_DISABLED")
    user = create_account(
        db,
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        organization_name=organization_name,
        ip=ip,
    )
    from app.modules.auth import verification

    verification.send_verification(db, user)
    if get_settings().email_backend == "console":
        user.email_verified_at = utcnow()
        db.commit()
        verification.dispatch_in_background()
        return {"verification_required": False, "email": user.email}
    db.commit()
    verification.dispatch_in_background()
    return {"verification_required": True, "email": user.email}


def logout(db: Session, principal: Principal) -> None:
    if principal.kind == "user":
        audit.record(db, action="auth.logout", resource_type="user", resource_id=principal.actor_id, principal=principal)
        db.commit()
