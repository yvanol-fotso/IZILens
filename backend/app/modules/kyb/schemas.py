import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

DOC_TYPES = (
    "registration_certificate",  # extrait RCCM / Kbis / certificat d'immatriculation (obligatoire)
    "articles_of_association",  # statuts
    "proof_of_address",  # justificatif de siège
    "tax_certificate",  # attestation fiscale / NIU
    "director_id",  # pièce d'identité du dirigeant
    "ubo_declaration",  # déclaration des bénéficiaires effectifs
    "other",
)
REQUIRED_DOCS = ("registration_certificate",)
RECOMMENDED_DOCS = ("articles_of_association", "proof_of_address")


class Person(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    role: str | None = Field(default=None, max_length=60)
    nationality: str | None = Field(default=None, max_length=2)
    ownership_pct: float | None = Field(default=None, ge=0, le=100)

    @field_validator("nationality")
    @classmethod
    def _upper(cls, value: str | None) -> str | None:
        return value.upper() if value else value


class KybCheck(BaseModel):
    type: str
    status: str  # passed | failed | inconclusive | warning
    required: bool = False
    details: dict[str, Any] = {}


class KybFlag(BaseModel):
    code: str
    severity: str  # low | medium | high
    message: str


class KybDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    doc_type: str
    filename: str
    mime_type: str
    size_bytes: int
    created_at: datetime


class KybEvent(BaseModel):
    at: datetime
    type: str
    actor: str | None = None
    details: dict[str, Any] = {}


class KybCaseSummary(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    reference: str | None
    company_name: str
    registration_number: str
    country_code: str
    status: str
    status_reason: str | None
    risk_level: str | None
    risk_score: int | None
    documents_count: int
    created_at: datetime
    updated_at: datetime | None = None
    decided_at: datetime | None


class KybCaseDetail(KybCaseSummary):
    legal_form: str | None
    tax_id: str | None
    incorporation_date: str | None
    address: str | None
    website: str | None
    contact_email: str | None
    directors: list[Person]
    ubos: list[Person]
    checks: list[KybCheck]
    flags: list[KybFlag]
    documents: list[KybDocumentRead]
    events: list[KybEvent]
    extracted: dict[str, Any] | None
    created_by: str
    decision_reason: str | None
    allowed_actions: list[str]
    missing_documents: list[str]


class KybDecision(BaseModel):
    decision: Literal["approved", "rejected"]
    reason: str | None = Field(default=None, max_length=2000, description="Obligatoire pour un refus ; commentaire pour une validation")


class KybRequestInfo(BaseModel):
    message: str = Field(min_length=3, max_length=2000)


class KybStats(BaseModel):
    total: int
    processing: int
    manual_review: int
    action_required: int
    approved: int
    rejected: int
