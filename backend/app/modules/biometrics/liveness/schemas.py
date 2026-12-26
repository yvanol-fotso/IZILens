import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class LivenessStart(BaseModel):
    email: EmailStr | None = Field(default=None, description="Envoie le lien par e-mail (LIVENESS_EMAIL_ENABLED=true)")
    language: str | None = Field(default=None, pattern=r"^(fr|en)$")
    base_url: str | None = Field(
        default=None,
        max_length=300,
        description="Adresse de la page de capture (ex. https://192.168.1.20:5173/liveness). "
        "Acceptée si elle correspond à FRONTEND_URL / CORS_ORIGINS / LIVENESS_BASE_URL, ou hors production.",
    )


class LivenessLink(BaseModel):
    session_id: uuid.UUID
    token: str = Field(description="Affiché une seule fois")
    url: str
    qr_svg: str | None = Field(default=None, description="QR code SVG du lien, à scanner avec un téléphone")
    expires_at: datetime
    challenge: list[str]
    email_sent: bool


class LivenessSummary(BaseModel):
    id: uuid.UUID
    status: str
    challenge: list[str]
    created_at: datetime
    expires_at: datetime
    completed_at: datetime | None
    submissions: int
    max_submissions: int
    sent_by_email: bool
    liveness_status: str | None = None
    face_match_status: str | None = None
    similarity: float | None = None
    threshold: float | None = None
    reason: str | None = None
    selfie_image: str | None = Field(default=None, description="data:image/jpeg;base64,… (rôles autorisés uniquement)")
    source: str = Field(default="link", description="link (lien / QR code) ou video (vidéo déposée)")


class LivenessPublicView(BaseModel):
    status: str
    language: str
    reference: str | None
    challenge: list[str]
    expires_at: datetime
    submissions_left: int
    can_submit: bool
    message: str | None = None


class LivenessSubmitResult(BaseModel):
    status: str  # passed | failed | review | retry
    final: bool
    reason: str | None
    message: str
    submissions_left: int
    details: dict[str, Any] = {}


class LivenessListItem(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    case_reference: str | None
    case_ref: str | None = None
    case_status: str
    status: str
    created_at: datetime
    expires_at: datetime
    completed_at: datetime | None
    submissions: int
    max_submissions: int
    sent_by_email: bool
    created_by: str
    liveness_result: str | None = None
    match_result: str | None = None
    match_score: float | None = None
    threshold: float | None = None
    final_result: str
    failure_reason: str | None = None
    engine: str | None = None
    source: str = "link"


class LivenessStats(BaseModel):
    total: int
    pending: int
    passed: int
    review: int
    failed: int
    expired: int
    threshold: float
    review_margin: float
    engine: str
    models_ready: bool
