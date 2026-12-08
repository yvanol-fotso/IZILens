from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.core.types import JsonType


def _default_modules() -> list[str]:
    from app.common.constants import default_modules

    return default_modules()


class Organization(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(120))
    slug: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    enabled_modules: Mapped[list[str]] = mapped_column(JsonType, default=_default_modules)
    production_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    # Crédits : solde unique (test à l'inscription, puis recharge par forfait).
    credits_balance: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # sandbox -> identity_pending -> identity_approved | identity_rejected -> live
    live_status: Mapped[str] = mapped_column(String(20), default="live", server_default="live")
    suspended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suspended_reason: Mapped[str | None] = mapped_column(String(300))
    plan_code: Mapped[str | None] = mapped_column(String(40))
    onboarding_case_id: Mapped[str | None] = mapped_column(String(36))
