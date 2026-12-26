"""Pilotage de la plateforme par l'équipe Kafintech : synthèse, files de traitement, abonnements, membres, développeurs."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.common.enums import PLATFORM_ROLES, UserRole
from app.core.database import get_db
from app.core.dependencies import require_access
from app.core.exceptions import Forbidden, NotFound, ValidationFailed
from app.core.principal import Principal
from app.core.time import utcnow
from pydantic import BaseModel, Field
from app.modules.api_keys.models import ApiKey
from app.modules.billing.models import Subscription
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
    orgs = db.scalars(select(Organization)).all()
    by_live: dict[str, int] = {}
    by_plan: dict[str, int] = {}
    for o in orgs:
        by_live[o.live_status] = by_live.get(o.live_status, 0) + 1
        if o.plan_code:
            by_plan[o.plan_code] = by_plan.get(o.plan_code, 0) + 1
    members = _count(db, select(func.count()).select_from(User).where(User.organization_id.is_not(None)))
    staff = _count(db, select(func.count()).select_from(User).where(User.organization_id.is_(None)))
    onboarding = {str(getattr(s, "value", s)): n for s, n in db.execute(
        select(KycCase.status, func.count()).where(KycCase.is_onboarding.is_(True)).group_by(KycCase.status)
    )}
    return {
        "organizations": {"total": len(orgs), "active": sum(1 for o in orgs if o.is_active), "suspended": sum(1 for o in orgs if not o.is_active)},
        "members": members,
        "staff": staff,
        "live_status": by_live,
        "plans": by_plan,
        "credits_outstanding": sum(o.credits_balance for o in orgs),
        "verifications": {
            "received": sum(onboarding.values()),
            "pending": onboarding.get("manual_review", 0) + onboarding.get("processing", 0) + onboarding.get("pending", 0),
            "approved": onboarding.get("verified", 0),
            "rejected": onboarding.get("rejected", 0),
        },
    }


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


@router.get("/subscriptions", summary="Vue 360° des abonnements de toutes les organisations")
def subscriptions(_: Principal = Depends(platform), db: Session = Depends(get_db)):
    from app.modules.billing.models import Invoice

    subs: dict[uuid.UUID, Subscription] = {}
    for sub in db.scalars(select(Subscription).where(Subscription.status == "active").order_by(Subscription.started_at)):
        subs[sub.organization_id] = sub
    paid = dict(
        db.execute(
            select(Invoice.organization_id, func.count()).where(Invoice.status == "paid").group_by(Invoice.organization_id)
        ).all()
    )
    kyc_n = dict(
        db.execute(
            select(KycCase.organization_id, func.count()).where(KycCase.is_onboarding.is_(False)).group_by(KycCase.organization_id)
        ).all()
    )
    kyb_n = dict(db.execute(select(KybCase.organization_id, func.count()).group_by(KybCase.organization_id)).all())
    items = []
    for org in db.scalars(select(Organization).order_by(Organization.name)):
        sub = subs.get(org.id)
        items.append(
            {
                "organization_id": str(org.id),
                "organization": org.name,
                "is_active": org.is_active,
                "live_status": org.live_status,
                "plan": org.plan_code,
                "currency": sub.currency if sub else None,
                "started_at": sub.started_at.isoformat() if sub else None,
                "credits_balance": org.credits_balance,
                "invoices_paid": paid.get(org.id, 0),
                "modules": org.enabled_modules or [],
                "kyc_cases": kyc_n.get(org.id, 0),
                "kyb_cases": kyb_n.get(org.id, 0),
            }
        )
    plans: dict[str, int] = {}
    for i in items:
        if i["plan"]:
            plans[i["plan"]] = plans.get(i["plan"], 0) + 1
    return {"items": items, "total": len(items), "by_plan": plans, "subscribed": sum(1 for i in items if i["plan"])}


@router.get("/developers/usage", summary="Intégrations API par organisation : clés, webhooks, activité")
def developers_usage(_: Principal = Depends(platform), db: Session = Depends(get_db)):
    keys = db.execute(
        select(ApiKey.organization_id, ApiKey.environment, func.count(), func.max(ApiKey.last_used_at))
        .where(ApiKey.revoked_at.is_(None))
        .group_by(ApiKey.organization_id, ApiKey.environment)
    ).all()
    hooks = dict(
        db.execute(
            select(WebhookEndpoint.organization_id, func.count()).where(WebhookEndpoint.is_active.is_(True)).group_by(WebhookEndpoint.organization_id)
        ).all()
    )
    cases = dict(
        db.execute(
            select(KycCase.organization_id, func.count()).where(KycCase.is_onboarding.is_(False)).group_by(KycCase.organization_id)
        ).all()
    )
    per: dict[uuid.UUID, dict] = {}
    for org_id, env, _n, last in keys:
        row = per.setdefault(org_id, {"sandbox_key": False, "live_key": False, "last_used_at": None})
        row["sandbox_key" if env == "sandbox" else "live_key"] = True
        if last and (row["last_used_at"] is None or last.isoformat() > row["last_used_at"]):
            row["last_used_at"] = last.isoformat()
    items = []
    for org in db.scalars(select(Organization).order_by(Organization.name)):
        row = per.get(org.id, {"sandbox_key": False, "live_key": False, "last_used_at": None})
        items.append(
            {
                "organization_id": str(org.id),
                "organization": org.name,
                "live_status": org.live_status,
                "credits_balance": org.credits_balance,
                "webhooks": hooks.get(org.id, 0),
                "cases": cases.get(org.id, 0),
                **row,
            }
        )
    totals = {
        "sandbox_keys": sum(1 for i in items if i["sandbox_key"]),
        "live_keys": sum(1 for i in items if i["live_key"]),
        "webhooks": sum(i["webhooks"] for i in items),
        "active_last_7d": 0,
    }
    return {"items": items, "total": len(items), "totals": totals}


def _creator_id(case: KycCase):
    """created_by vaut « user:<uuid> » pour une action faite depuis le tableau de bord."""
    import uuid as _uuid

    label = case.created_by or ""
    if label.startswith("user:"):
        try:
            return _uuid.UUID(label.split(":", 1)[1])
        except ValueError:
            return None
    return None


def requester_of(db: Session, case: KycCase) -> dict:
    """Qui a soumis le dossier : nom, e-mail et organisation saisis à l'inscription (jamais le mot de passe)."""
    creator = _creator_id(case)
    user = db.get(User, creator) if creator else None
    org = db.get(Organization, case.organization_id)
    owner = user or db.scalar(select(User).where(User.organization_id == case.organization_id).order_by(User.created_at))
    return {
        "full_name": owner.full_name if owner else None,
        "email": owner.email if owner else None,
        "organization": org.name if org else None,
    }


def _case_row(c: KycCase, names: dict, users: dict) -> dict:
    from app.modules.kyc.visibility import public_ref

    owner = users.get(_creator_id(c)) or users.get(("org", c.organization_id)) or {}
    return {
        "id": str(c.id),
        "ref": public_ref(c.id),
        "requester_name": owner.get("full_name"),
        "requester_email": owner.get("email"),
        "organization_id": str(c.organization_id),
        "organization": names.get(c.organization_id),
        "status": getattr(c.status, "value", c.status),
        "country_code": c.country_code,
        "document_type": c.document_type,
        "created_at": c.created_at.isoformat(),
        "decided_at": c.decided_at.isoformat() if c.decided_at else None,
        "decided_by": (users.get(c.decided_by_user_id) or {}).get("full_name"),
        "decision_reason": c.decision_reason,
    }


@router.get("/verifications", summary="Vérifications d'identité des organisations clientes (passage en Live)")
def verifications(_: Principal = Depends(platform), db: Session = Depends(get_db)):
    names = _org_names(db)
    users: dict = {}
    for u in db.scalars(select(User).order_by(User.created_at)):
        info = {"full_name": u.full_name, "email": u.email}
        users[u.id] = info
        if u.organization_id is not None:
            users.setdefault(("org", u.organization_id), info)
    cases = db.scalars(select(KycCase).where(KycCase.is_onboarding.is_(True)).order_by(KycCase.created_at.desc())).all()
    rows = [_case_row(c, names, users) for c in cases]
    done = {"verified", "rejected"}
    counts = {
        "received": len(rows),
        "approved": sum(1 for r in rows if r["status"] == "verified"),
        "rejected": sum(1 for r in rows if r["status"] == "rejected"),
        "to_process": sum(1 for r in rows if r["status"] not in done),
    }
    tenants = [
        {
            "organization_id": str(o.id),
            "organization": o.name,
            "live_status": o.live_status,
            "identity_validated": o.live_status in ("identity_approved", "live"),
            "created_at": o.created_at.isoformat() if getattr(o, "created_at", None) else None,
        }
        for o in db.scalars(select(Organization).order_by(Organization.name))
    ]
    tenants.sort(key=lambda t: (t["identity_validated"], t["organization"] or ""))  # non validées en premier
    return {"counts": counts, "queue": [r for r in rows if r["status"] not in done], "history": [r for r in rows if r["status"] in done], "tenants": tenants}




class SuspendRequest(BaseModel):
    confirm_email: str = Field(min_length=3, max_length=254)
    reason: str | None = Field(default=None, max_length=300)


def _confirm_admin(db: Session, principal: Principal, confirm_email: str) -> None:
    actor = db.get(User, principal.actor_id)
    if actor is None or confirm_email.strip().lower() != actor.email.lower():
        raise ValidationFailed("Enter your own e-mail address to confirm", code="CONFIRMATION_MISMATCH")


def _org_or_404(db: Session, organization_id: uuid.UUID) -> Organization:
    org = db.get(Organization, organization_id)
    if org is None:
        raise NotFound("Organization not found", code="ORGANIZATION_NOT_FOUND")
    return org


@router.get("/organizations", summary="Client organizations: owner, plan, status, creation date (not validated first)")
def organizations(_: Principal = Depends(platform), db: Session = Depends(get_db)):
    owners: dict = {}
    for u in db.scalars(select(User).where(User.organization_id.is_not(None)).order_by(User.created_at)):
        owners.setdefault(u.organization_id, u)
    items = [
        {
            "id": str(o.id), "name": o.name, "is_active": o.is_active, "plan": o.plan_code, "live_status": o.live_status,
            "identity_validated": o.live_status in ("identity_approved", "live"),
            "owner_name": owners[o.id].full_name if o.id in owners else None,
            "owner_email": owners[o.id].email if o.id in owners else None,
            "created_at": o.created_at.isoformat() if getattr(o, "created_at", None) else None,
        }
        for o in db.scalars(select(Organization))
    ]
    items.sort(key=lambda i: i["created_at"] or "", reverse=True)
    items.sort(key=lambda i: i["identity_validated"])  # stable : non validées d'abord, les plus récentes en haut
    return {"items": items, "total": len(items)}


@router.get("/organizations/{organization_id}", summary="Organization profile: owner, plan, dates")
def organization_detail(organization_id: uuid.UUID, _: Principal = Depends(platform), db: Session = Depends(get_db)):
    org = _org_or_404(db, organization_id)
    owner = db.scalar(select(User).where(User.organization_id == org.id).order_by(User.created_at))
    sub = db.scalar(
        select(Subscription).where(Subscription.organization_id == org.id, Subscription.status == "active").order_by(Subscription.started_at.desc())
    )
    approved = db.scalar(
        select(KycCase.decided_at).where(KycCase.organization_id == org.id, KycCase.is_onboarding.is_(True), KycCase.decided_at.is_not(None)).order_by(KycCase.decided_at.desc())
    )
    return {
        "id": str(org.id),
        "name": org.name,
        "is_active": org.is_active,
        "suspended_at": org.suspended_at.isoformat() if org.suspended_at else None,
        "suspended_reason": org.suspended_reason,
        "created_at": org.created_at.isoformat() if getattr(org, "created_at", None) else None,
        "live_status": org.live_status,
        "identity_decided_at": approved.isoformat() if approved else None,
        "plan": org.plan_code,
        "subscribed_at": sub.started_at.isoformat() if sub else None,
        "credits_balance": org.credits_balance,
        "owner": {
            "full_name": owner.full_name,
            "email": owner.email,
            "email_verified": owner.email_verified_at is not None,
            "last_login_at": owner.last_login_at.isoformat() if owner.last_login_at else None,
        }
        if owner
        else None,
    }


@router.post("/organizations/{organization_id}/suspend", summary="Suspendre une organisation (confirmation par l'e-mail de l'administrateur)")
def suspend_organization(
    organization_id: uuid.UUID, payload: SuspendRequest, principal: Principal = Depends(platform), db: Session = Depends(get_db)
):
    if principal.role not in (UserRole.SUPER_ADMIN,):
        raise Forbidden("Restricted to the super administrator", code="INSUFFICIENT_ROLE")
    _confirm_admin(db, principal, payload.confirm_email)
    org = _org_or_404(db, organization_id)
    org.is_active, org.suspended_at, org.suspended_reason = False, utcnow(), payload.reason
    for user in db.scalars(select(User).where(User.organization_id == org.id)):
        user.token_version += 1  # ferme les sessions ouvertes
    audit_record(db, "organization.suspended", org, principal, payload.reason)
    db.commit()
    return {"id": str(org.id), "is_active": False}


@router.post("/organizations/{organization_id}/reactivate", summary="Réactiver une organisation suspendue")
def reactivate_organization(
    organization_id: uuid.UUID, payload: SuspendRequest, principal: Principal = Depends(platform), db: Session = Depends(get_db)
):
    if principal.role not in (UserRole.SUPER_ADMIN,):
        raise Forbidden("Restricted to the super administrator", code="INSUFFICIENT_ROLE")
    _confirm_admin(db, principal, payload.confirm_email)
    org = _org_or_404(db, organization_id)
    org.is_active, org.suspended_at, org.suspended_reason = True, None, None
    audit_record(db, "organization.reactivated", org, principal, None)
    db.commit()
    return {"id": str(org.id), "is_active": True}


def audit_record(db: Session, action: str, org: Organization, principal: Principal, reason: str | None) -> None:
    from app.modules.audit import service as audit

    audit.record(
        db, action=action, resource_type="organization", resource_id=org.id, principal=principal,
        organization_id=org.id, details={"reason": reason},
    )
