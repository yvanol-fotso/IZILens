"""KYB : vérification d'une entreprise (identité légale, documents, dirigeants, bénéficiaires effectifs)."""

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.core.types import EncryptedJSON, JsonType


class KybCase(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "kyb_cases"
    __table_args__ = (
        Index("ix_kyb_cases_org_status_created", "organization_id", "status", "created_at"),
        Index("ix_kyb_cases_org_registration", "organization_id", "country_code", "registration_number"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id", ondelete="RESTRICT"))
    reference: Mapped[str | None] = mapped_column(String(64))
    company_name: Mapped[str] = mapped_column(String(200))
    registration_number: Mapped[str] = mapped_column(String(64))
    country_code: Mapped[str] = mapped_column(String(2))
    legal_form: Mapped[str | None] = mapped_column(String(60))
    tax_id: Mapped[str | None] = mapped_column(String(64))
    incorporation_date: Mapped[str | None] = mapped_column(String(10))  # AAAA-MM-JJ
    address: Mapped[str | None] = mapped_column(String(300))
    website: Mapped[str | None] = mapped_column(String(200))
    contact_email: Mapped[str | None] = mapped_column(String(200))
    # processing → manual_review | action_required → approved | rejected
    status: Mapped[str] = mapped_column(String(20), default="processing")
    status_reason: Mapped[str | None] = mapped_column(String(80))
    risk_level: Mapped[str | None] = mapped_column(String(10))
    risk_score: Mapped[int | None] = mapped_column(Integer)
    directors: Mapped[list] = mapped_column(EncryptedJSON, default=list)  # [{full_name, role, nationality}]
    ubos: Mapped[list] = mapped_column(EncryptedJSON, default=list)  # [{full_name, ownership_pct, nationality}]
    checks: Mapped[list] = mapped_column(JsonType, default=list)  # [{type, status, required, details}]
    flags: Mapped[list] = mapped_column(JsonType, default=list)  # [{code, severity, message}]
    extracted: Mapped[dict | None] = mapped_column(EncryptedJSON)  # texte repéré dans les documents (extraits)
    events: Mapped[list] = mapped_column(JsonType, default=list)  # historique [{at, type, actor, details}]
    created_by: Mapped[str] = mapped_column(String(80))
    decided_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_reason: Mapped[str | None] = mapped_column(Text)

    documents: Mapped[list["KybDocument"]] = relationship(
        back_populates="case", cascade="all, delete-orphan", order_by="KybDocument.created_at"
    )


class KybDocument(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "kyb_documents"
    __table_args__ = (Index("ix_kyb_documents_org_sha256", "organization_id", "sha256"),)

    case_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("kyb_cases.id", ondelete="CASCADE"), index=True)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id", ondelete="RESTRICT"))
    doc_type: Mapped[str] = mapped_column(String(40))
    filename: Mapped[str] = mapped_column(String(200))
    mime_type: Mapped[str] = mapped_column(String(60))
    size_bytes: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"))
    sha256: Mapped[str] = mapped_column(String(64))
    storage_key: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    case: Mapped[KybCase] = relationship(back_populates="documents")
