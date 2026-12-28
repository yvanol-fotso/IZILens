import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.enums import PLATFORM_ROLES, UserRole
from app.core.database import get_db
from app.core.dependencies import require_access
from app.core.principal import Principal
from app.modules.api_keys.models import ApiKey
from app.modules.credits import service
from app.modules.credits.plans import COSTS, TRIAL_CREDITS
from app.modules.kyc import journeys, service as kyc, visibility
from app.modules.kyc.models import KycCase
from app.modules.kyc.routes import notify
from app.modules.kyc.schemas import CaseCreated, SessionInfo
from app.modules.organizations.models import Organization
from app.core.rate_limit import limiter
from app.core.config import get_settings

router = APIRouter(prefix="/credits", tags=["Crédits et passage en Live"])
admin_router = APIRouter(prefix="/admin/credits", tags=["Back-office : crédits"])
tenant = require_access(UserRole.ADMIN)
tenant_read = require_access(UserRole.ADMIN, UserRole.REVIEWER, UserRole.VIEWER)
platform = require_access(*PLATFORM_ROLES, tenant=False)


class Subscribe(BaseModel):
    plan_code: str = Field(min_length=2, max_length=40)
    currency: str = Field(default="XOF", pattern=r"^[A-Z]{3}$")
    cycle: str = Field(default="monthly", pattern=r"^(monthly|annual)$")


class Grant(BaseModel):
    amount: int = Field(ge=-1_000_000, le=1_000_000)
    note: str | None = Field(default=None, max_length=200)


def _overview(db: Session, organization: Organization) -> dict:
    case = None
    if organization.onboarding_case_id:
        case = db.get(KycCase, uuid.UUID(organization.onboarding_case_id))
    keys = db.scalars(select(ApiKey).where(ApiKey.organization_id == organization.id, ApiKey.revoked_at.is_(None))).all()
    return {
        "credits_balance": organization.credits_balance,
        "live_status": organization.live_status,
        "production_enabled": organization.production_enabled,
        "plan_code": organization.plan_code,
        "trial_credits": TRIAL_CREDITS,
        "costs": COSTS,
        "onboarding": None
        if case is None
        else {
            "case_id": case.id,
            "status": case.status.value,
            "decision_reason": case.decision_reason,
            "needs_resubmit": organization.live_status == "identity_pending" and service.onboarding_needs_resubmit(db, organization),
            # Liveness transmis (réussi ou à examiner) : il ne reste que la décision de Kafintech.
            "liveness_done": any(getattr(s, "status", "") in ("passed", "review") for s in getattr(case, "liveness_sessions", []) or []),
        },
        "sandbox_key": any(k.environment == "sandbox" for k in keys),
        "live_key": any(k.environment == "production" for k in keys),
        "enabled_modules": organization.enabled_modules,
    }


@router.get("/overview", summary="Solde de crédits, statut Live, dossier d'identité du go-live")
def overview(principal: Principal = Depends(tenant_read), db: Session = Depends(get_db)):
    return _overview(db, db.get(Organization, principal.organization_id))


@router.get("/plans", summary="Forfaits disponibles")
def plans(_: Principal = Depends(tenant_read)):
    return service.all_plans()


@router.get("/history", summary="Journal des crédits")
def history(principal: Principal = Depends(tenant_read), db: Session = Depends(get_db)):
    return [
        {"id": t.id, "delta": t.delta, "balance_after": t.balance_after, "kind": t.kind, "note": t.note, "created_at": t.created_at}
        for t in service.history(db, principal.organization_id)
    ]


@router.post("/go-live/identity", status_code=202, response_model=CaseCreated, summary="Go-live : déposer sa propre pièce d'identité (recto/verso)")
def go_live_identity(
    background_tasks: BackgroundTasks,
    document_type: str = Form(..., pattern=r"^[a-z0-9_]{2,32}$"),
    country_code: str | None = Form(None, pattern=r"^[A-Za-z]{2}$"),
    language: str = Form("en", pattern=r"^(fr|en)$"),
    front: UploadFile = File(...),
    back: UploadFile | None = File(None),
    principal: Principal = Depends(tenant),
    db: Session = Depends(get_db),
):
    limiter.check(f"golive:{principal.organization_id}", get_settings().rate_limit_cases_per_minute, 60)
    service.require_can_start_onboarding(db, principal)
    params = kyc.CaseParams(
        reference=None,
        country_code=journeys.resolve_country(db, country_code, document_type),
        document_type=document_type,
        language=language,
        onboarding=True,
    )
    case, token, attempt = kyc.create_case(db, principal, params, front, back)
    service.register_onboarding_case(db, principal.organization_id, case.id)
    db.commit()
    notify(background_tasks, case.id, attempt.id if attempt else None)
    return CaseCreated(
        **visibility.summarize(case).model_dump(),
        session=SessionInfo(token=token, hosted_url=kyc.hosted_url(token), expires_at=case.expires_at),
    )


@router.post("/subscribe", summary="Valider un forfait : crédits ajoutés et accès Live (identité validée requise)")
def subscribe(payload: Subscribe, principal: Principal = Depends(tenant), db: Session = Depends(get_db)):
    organization = service.subscribe(db, principal, payload.plan_code, payload.currency, payload.cycle)
    return _overview(db, organization)


@admin_router.post("/{organization_id}", summary="Ajouter ou retirer des crédits à une organisation")
def grant(organization_id: uuid.UUID, payload: Grant, principal: Principal = Depends(platform), db: Session = Depends(get_db)):
    organization = service.grant(db, principal, organization_id, payload.amount, payload.note)
    return _overview(db, organization)
