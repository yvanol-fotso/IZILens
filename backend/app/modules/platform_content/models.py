import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDPrimaryKeyMixin
from app.core.types import JsonType


class PricingVersion(UUIDPrimaryKeyMixin, Base):
    """Grille tarifaire versionnée : source unique du site public ET de la facturation de l'application.

    Chaque enregistrement crée une NOUVELLE version ; les précédentes sont conservées (historique).
    """

    __tablename__ = "pricing_versions"

    version: Mapped[int] = mapped_column(Integer, unique=True)
    data: Mapped[dict] = mapped_column(JsonType)
    reason: Mapped[str | None] = mapped_column(String(300))
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LegalDocument(UUIDPrimaryKeyMixin, Base):
    """Conditions d'utilisation, confidentialité, cookies : une ligne par version publiée, par langue."""

    __tablename__ = "legal_documents"
    __table_args__ = (Index("ix_legal_documents_kind_locale", "kind", "locale", "version"),)

    kind: Mapped[str] = mapped_column(String(12))  # terms | privacy | cookies
    locale: Mapped[str] = mapped_column(String(2))
    version: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    label: Mapped[str | None] = mapped_column(String(120))  # ex. « Version 2027 »
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
