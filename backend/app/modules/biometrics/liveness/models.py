"""Session de liveness : lien à usage limité envoyé à la personne pour un dossier KYC."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, backref, mapped_column, relationship

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.core.types import EncryptedJSON, JsonType
from app.modules.kyc.models import KycCase


class LivenessSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "kyc_liveness_sessions"
    __table_args__ = (Index("ix_kyc_liveness_case_created", "case_id", "created_at"),)

    case_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("kyc_cases.id", ondelete="CASCADE"))
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id", ondelete="RESTRICT"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    # pending → passed | failed | review | expired | cancelled
    status: Mapped[str] = mapped_column(String(12), default="pending")
    challenge: Mapped[list] = mapped_column(JsonType, default=list)  # ex. ["center", "left", "right"]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    submissions: Mapped[int] = mapped_column(Integer, default=0)
    max_submissions: Mapped[int] = mapped_column(Integer, default=3)
    created_by: Mapped[str] = mapped_column(String(80))
    sent_by_email: Mapped[bool] = mapped_column(default=False)
    result: Mapped[dict | None] = mapped_column(EncryptedJSON)  # scores, angles, motifs (données biométriques chiffrées)
    selfie_key: Mapped[str | None] = mapped_column(String(200))  # visage recadré de la capture de face
    frame_keys: Mapped[list] = mapped_column(JsonType, default=list)  # captures complètes (preuves, chiffrées)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    case: Mapped[KycCase] = relationship(
        backref=backref("liveness_sessions", order_by="LivenessSession.created_at", cascade="all, delete-orphan")
    )
