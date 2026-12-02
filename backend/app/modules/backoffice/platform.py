"""Pilotage de la plateforme par l'équipe Kafintech : synthèse, files de traitement, abonnements, membres, développeurs."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.common.enums import PLATFORM_ROLES, CaseStatus
from app.common.schemas import Page
from app.core.database import get_db
from app.core.dependencies import require_access
from app.core.principal import Principal
from app.modules.api_keys.models import ApiKey
from app.modules.audit.models import AuditLog
from app.modules.audit.schemas import AuditLogRead
from app.modules.billing.models import BillingPlan, Subscription
from app.modules.biometrics.liveness import service as liveness
from app.modules.biometrics.liveness.models import LivenessSession
from app.modules.kyb import service as kyb
from app.modules.kyb.models import KybCase
from app.modules.kyc.models import KycCase
from app.modules.organizations.models import Organization
from app.modules.users.models import User
from app.modules.webhooks.models import WebhookEndpoint

router = APIRouter(prefix="/admin", tags=["Back-office Kafintech"])
platform = require_access(*PLATFORM_ROLES, tenant=False)


def _count(db: Session, stmt) -> int:
    return db.scalar(stmt) or 0


def _org_names(db: Session) -> dict[uuid.UUID, str]:
    return {o.id: o.name for o in db.scalars(select(Organization))}


@router.get("/summary", summary="Synthèse de la plateforme (tableau de bord Kafintech)")
def summary(_: Principal = Depends(platform), db: Session = Depends(get_db)):
    kyc_counts = {str(getattr(s, "value", s)): n for s, n in db.execute(select(KycCase.status, func.count()).group_by(KycCase.status))}
    live = liveness.stats(db, None)
    kyb_stats = kyb.stats(db, None)
    orgs = db.scalars(select(Organization)).all()
    members = _count(db, select(func.count()).select_from(User).where(User.organization_id.is_not(None)))
    staff = _count(db, select(func.count()).select_from(User).where(User.organization_id.is_(None)))
    names = {o.id: o.name for o in orgs}
    recent = db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(8)).scalars().all()
    top = db.execute(
        select(KycCase.organization_id, func.count()).group_by(KycCase.organization_id).order_by(func.count().desc()).limit(5)
    ).all()
    return {
        "organizations": {"total": len(orgs), "active": sum(1 for o in orgs if o.is_active)},
        "members": members,
        "staff": staff,
        "kyc": {"total": sum(kyc_counts.values()), "by_status": kyc_counts, "to_review": kyc_counts.get("manual_review", 0)},
        "kyb": kyb_stats,
        "liveness": live,
        "pending": {
            "kyc": kyc_counts.get("manual_review", 0),
            "kyb": kyb_stats.get("manual_review", 0),
            "liveness": live.get("review", 0),
        },
        "top_organizations": [{"id": str(i), "name": names.get(i, "—"), "cases": n} for i, n in top],
        "recent": [AuditLogRead.model_validate(r).model_dump(mode="json") for r in recent],
    }


@router.get("/notifications", summary="Demandes en attente de traitement par l'équipe")
def notifications(limit: int = Query(30, ge=1, le=100), _: Principal = Depends(platform), db: Session = Depends(get_db)):
    names = _org_names(db)
    items: list[dict] = []
    for c in db.scalars(
        select(KycCase).where(KycCase.status == CaseStatus.MANUAL_REVIEW).order_by(KycCase.created_at.desc()).limit(limit)
    ):
        items.append({"kind": "kyc", "id": str(c.id), "title": c.reference or str(c.id)[:8], "organization": names.get(c.organization_id), "at": c.created_at.isoformat(), "href": f"/app/admin/kyc/{c.id}"})
    for c in db.scalars(
        select(KybCase).where(KybCase.status == "manual_review").order_by(KybCase.created_at.desc()).limit(limit)
    ):
        items.append({"kind": "kyb", "id": str(c.id), "title": c.company_name, "organization": names.get(c.organization_id), "at": c.created_at.isoformat(), "href": f"/app/admin/kyb/{c.id}"})
    for s in db.scalars(
        select(LivenessSession).where(LivenessSession.status == "review").order_by(LivenessSession.created_at.desc()).limit(limit)
    ):
        items.append({"kind": "liveness", "id": str(s.id), "title": (s.case.reference if s.case else None) or str(s.case_id)[:8], "organization": names.get(s.organization_id), "at": s.created_at.isoformat(), "href": f"/app/admin/kyc/{s.case_id}"})
    items.sort(key=lambda i: i["at"], reverse=True)
    return {"total": len(items), "items": items[:limit]}


@router.get("/liveness/sessions", summary="Sessions de liveness, toutes organisations")
def liveness_sessions(
    organization_id: uuid.UUID | None = None,
    status: str | None = Query(None, pattern=r"^(pending|passed|failed|review|expired|cancelled)$"),
    search: str | None = Query(None, max_length=64),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _: Principal = Depends(platform),
    db: Session = Depends(get_db),
):
    rows, total = liveness.list_sessions(db, organization_id, page=page, page_size=page_size, status=status, search=search)
    names = _org_names(db)
    items = [{**liveness.list_item(s), "organization": names.get(s.organization_id)} for s in rows]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/liveness/stats", summary="Compteurs liveness (plateforme)")
def liveness_stats(_: Principal = Depends(platform), db: Session = Depends(get_db)):
    return liveness.stats(db, None)


@router.get("/members", summary="Membres de l'équipe Kafintech (comptes plateforme)")
def staff_members(_: Principal = Depends(platform), db: Session = Depends(get_db)):
    rows = db.scalars(select(User).where(User.organization_id.is_(None)).order_by(User.created_at.desc())).all()
    items = [
        {
            "id": str(u.id), "email": u.email, "full_name": u.full_name, "role": getattr(u.role, "value", u.role),
            "is_active": u.is_active, "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "created_at": u.created_at.isoformat() if getattr(u, "created_at", None) else None,
        }
        for u in rows
    ]
    return {"items": items, "total": len(items), "page": 1, "page_size": max(len(items), 1)}


@router.get("/subscriptions", summary="Abonnements de toutes les organisations")
def subscriptions(_: Principal = Depends(platform), db: Session = Depends(get_db)):
    plans = {p.id: p for p in db.scalars(select(BillingPlan))}
    by_org: dict[uuid.UUID, Subscription] = {}
    for s in db.scalars(select(Subscription).order_by(Subscription.started_at)):
        by_org[s.organization_id] = s
    kyc_n = dict(db.execute(select(KycCase.organization_id, func.count()).group_by(KycCase.organization_id)).all())
    kyb_n = dict(db.execute(select(KybCase.organization_id, func.count()).group_by(KybCase.organization_id)).all())
    items = []
    for org in db.scalars(select(Organization).order_by(Organization.name)):
        sub = by_org.get(org.id)
        plan = plans.get(sub.plan_id) if sub else None
        items.append({
            "organization_id": str(org.id), "organization": org.name, "is_active": org.is_active,
            "modules": org.enabled_modules or [],
            "plan": plan.name if plan else None, "currency": sub.currency if sub else None,
            "status": sub.status if sub else "none",
            "started_at": sub.started_at.isoformat() if sub else None,
            "kyc_cases": kyc_n.get(org.id, 0), "kyb_cases": kyb_n.get(org.id, 0),
        })
    return {"items": items, "total": len(items), "plans": [{"id": str(p.id), "code": p.code, "name": p.name, "is_active": p.is_active} for p in plans.values()]}


@router.get("/developers/usage", summary="Utilisation de l'API par organisation (clés, webhooks)")
def developers_usage(_: Principal = Depends(platform), db: Session = Depends(get_db)):
    keys = db.execute(select(ApiKey.organization_id, ApiKey.is_active, func.count(), func.max(ApiKey.last_used_at)).group_by(ApiKey.organization_id, ApiKey.is_active)).all()
    hooks = dict(db.execute(select(WebhookEndpoint.organization_id, func.count()).where(WebhookEndpoint.is_active.is_(True)).group_by(WebhookEndpoint.organization_id)).all())
    per: dict[uuid.UUID, dict] = {}
    for org_id, active, n, last in keys:
        row = per.setdefault(org_id, {"keys_active": 0, "keys_revoked": 0, "last_used_at": None})
        row["keys_active" if active else "keys_revoked"] += n
        if last and (row["last_used_at"] is None or last.isoformat() > row["last_used_at"]):
            row["last_used_at"] = last.isoformat()
    items = []
    for org in db.scalars(select(Organization).order_by(Organization.name)):
        row = per.get(org.id, {"keys_active": 0, "keys_revoked": 0, "last_used_at": None})
        items.append({"organization_id": str(org.id), "organization": org.name, "production_enabled": org.production_enabled,
                      "webhooks": hooks.get(org.id, 0), **row})
    totals = {"organizations_with_keys": sum(1 for i in items if i["keys_active"]), "keys_active": sum(i["keys_active"] for i in items), "webhooks": sum(i["webhooks"] for i in items)}
    return {"items": items, "total": len(items), "totals": totals}


@router.get("/audit", response_model=Page[AuditLogRead], summary="Journal d'audit de la plateforme")
def audit(
    action: str | None = Query(None, max_length=64),
    organization_id: uuid.UUID | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    _: Principal = Depends(platform),
    db: Session = Depends(get_db),
):
    from app.modules.audit import service as audit_service

    items, total = audit_service.list_logs(db, organization_id=organization_id, action=action, resource_id=None, page=page, page_size=page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)
