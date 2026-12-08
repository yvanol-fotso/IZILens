"""Confirmation de l'adresse e-mail : lien signé à durée limitée envoyé à l'inscription."""

from datetime import timedelta

import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import Unauthorized
from app.core.time import utcnow
from app.modules.users.models import User

TOKEN_HOURS = 48
_TYP = "verify_email"


def make_token(user: User) -> str:
    now = utcnow()
    claims = {"sub": str(user.id), "email": user.email, "typ": _TYP, "iat": now, "exp": now + timedelta(hours=TOKEN_HOURS)}
    settings = get_settings()
    return jwt.encode(claims, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def send_verification(db: Session, user: User, locale: str = "fr") -> None:
    from app.modules.notifications.service import queue_email

    settings = get_settings()
    url = f"{settings.frontend_url.rstrip('/')}/verify-email?token={make_token(user)}"
    queue_email(
        db,
        to=user.email,
        template="verify_email",
        locale=locale,
        params={"full_name": user.full_name, "url": url, "hours": TOKEN_HOURS},
        related_id=user.id,
    )


def dispatch_in_background() -> None:
    """Tente l'envoi immédiat ; en cas d'échec, la tâche périodique reprend."""
    from app.modules.notifications.service import dispatch_pending

    try:
        dispatch_pending()
    except Exception:  # noqa: BLE001
        pass


def confirm(db: Session, token: str) -> User:
    settings = get_settings()
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm], options={"require": ["sub", "exp", "typ"]})
    except jwt.PyJWTError as exc:
        raise Unauthorized("Lien invalide ou expiré. Demandez un nouveau lien.", code="INVALID_VERIFICATION_LINK") from exc
    if claims.get("typ") != _TYP:
        raise Unauthorized("Lien invalide", code="INVALID_VERIFICATION_LINK")
    import uuid

    user = db.get(User, uuid.UUID(claims["sub"]))
    if user is None or user.email != claims.get("email"):
        raise Unauthorized("Lien invalide", code="INVALID_VERIFICATION_LINK")
    if user.email_verified_at is None:
        user.email_verified_at = utcnow()
        db.commit()
    return user


def resend(db: Session, email: str, locale: str = "fr") -> None:
    """Renvoie le lien ; réponse identique que le compte existe ou non (pas d'énumération)."""
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is not None and user.email_verified_at is None and user.is_active:
        send_verification(db, user, locale)
        db.commit()
        dispatch_in_background()
