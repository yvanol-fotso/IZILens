import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.common.enums import CaseStatus
from app.core.exceptions import AppError, Conflict, Forbidden, NotFound, ValidationFailed
from app.core.principal import Principal
from app.modules.audit import service as audit
from app.modules.credits.models import CreditTransaction
from app.modules.credits.plans import COSTS, PLANS, TRIAL_CREDITS, get_plan
from app.modules.organizations.models import Organization


class InsufficientCredits(AppError):
    status_code = 402


def _ledger(db: Session, organization: Organization, delta: int, kind: str, note: str | None = None) -> None:
    db.add(
        CreditTransaction(
            organization_id=organization.id, delta=delta, balance_after=organization.credits_balance, kind=kind, note=note
        )
    )


def start_trial(db: Session, organization: Organization) -> None:
    """Organisation créée par inscription : sandbox, crédits de test, pas d'accès Live."""
    organization.production_enabled = False
    organization.live_status = "sandbox"
    organization.credits_balance = TRIAL_CREDITS
    db.flush()
    _ledger(db, organization, TRIAL_CREDITS, "trial", "Crédits de test")
    from app.modules.api_keys.service import ensure_key

    ensure_key(db, organization, "sandbox")  # clé de test créée dès l'inscription, copiable à tout moment


def consume(db: Session, principal: Principal, kind: str, *, case=None) -> None:
    """Débite le solde (UPDATE atomique). Les dossiers d'identité du go-live sont gratuits."""
    if principal.organization_id is None or (case is not None and getattr(case, "is_onboarding", False)):
        return
    cost = COSTS[kind]
    result = db.execute(
        update(Organization)
        .where(Organization.id == principal.organization_id, Organization.credits_balance >= cost)
        .values(credits_balance=Organization.credits_balance - cost)
    )
    if result.rowcount == 0:
        raise InsufficientCredits(
            "Insufficient credits: top up your account (Billing) to continue.", code="INSUFFICIENT_CREDITS"
        )
    organization = db.get(Organization, principal.organization_id)
    db.refresh(organization)
    _ledger(db, organization, -cost, kind)


def grant(db: Session, principal: Principal, organization_id: uuid.UUID, amount: int, note: str | None) -> Organization:
    organization = db.get(Organization, organization_id)
    if organization is None:
        raise NotFound("Organization not found", code="ORGANIZATION_NOT_FOUND")
    if amount == 0 or organization.credits_balance + amount < 0:
        raise ValidationFailed("Montant invalide", code="INVALID_AMOUNT")
    organization.credits_balance += amount
    _ledger(db, organization, amount, "grant", note)
    audit.record(
        db,
        action="credits.granted",
        resource_type="organization",
        resource_id=organization.id,
        principal=principal,
        organization_id=organization.id,
        details={"amount": amount, "note": note},
    )
    db.commit()
    return organization




def sync_onboarding(db: Session, case) -> None:
    """Appelé quand Kafintech décide du dossier d'identité du client : met à jour son statut Live."""
    organization = db.get(Organization, case.organization_id)
    if organization is None or organization.onboarding_case_id != str(case.id):
        return
    if organization.live_status in ("live",):
        return
    organization.live_status = "identity_approved" if case.status == CaseStatus.VERIFIED else "identity_rejected"


def register_onboarding_case(db: Session, organization_id: uuid.UUID, case_id: uuid.UUID) -> None:
    organization = db.get(Organization, organization_id)
    organization.onboarding_case_id = str(case_id)
    organization.live_status = "identity_pending"


def onboarding_needs_resubmit(db: Session, organization: Organization) -> bool:
    from app.modules.kyc.models import KycCase

    if not organization.onboarding_case_id:
        return False
    case = db.get(KycCase, uuid.UUID(organization.onboarding_case_id))
    return case is not None and case.status.value in ("action_required", "failed", "expired")


def require_can_start_onboarding(db: Session, principal: Principal) -> Organization:
    organization = db.get(Organization, principal.organization_id)
    if organization is None:
        raise Forbidden("Une organisation est requise", code="ORGANIZATION_REQUIRED")
    if organization.live_status == "identity_pending" and onboarding_needs_resubmit(db, organization):
        return organization  # pièce illisible ou complément demandé : le client dépose à nouveau
    if organization.live_status in ("identity_pending", "identity_approved", "live"):
        raise Conflict("Your identity check is already in progress or validated", code="ONBOARDING_ALREADY_DONE")
    return organization


def subscribe(db: Session, principal: Principal, plan_code: str, currency: str = "XOF", cycle: str = "monthly") -> Organization:
    """Valide le forfait : crédits ajoutés, facture enregistrée, clé Live générée. Aucune passerelle de paiement n'est branchée."""
    from datetime import timedelta

    from app.core.numbering import next_value
    from app.core.time import utcnow
    from app.modules.api_keys.service import ensure_key
    from app.modules.billing.models import BillingPlan, Invoice, Subscription
    from app.modules.platform_content.service import current_pricing

    organization = db.get(Organization, principal.organization_id)
    plan = get_plan(plan_code)
    if plan is None:
        raise NotFound("Plan not found", code="PLAN_NOT_FOUND")
    if organization.live_status not in ("identity_approved", "live"):
        raise Forbidden(
            "Have your identity validated first (document + liveness) to go Live", code="IDENTITY_NOT_APPROVED"
        )
    grid = current_pricing(db)["data"]["plans"].get(plan_code) or {}
    price = (grid.get("annual" if cycle == "annual" else "monthly") or {}).get(currency)
    if price is None:
        raise ValidationFailed("This plan has no price in this currency", code="CURRENCY_NOT_IN_PLAN")

    billing_plan = db.scalar(select(BillingPlan).where(BillingPlan.code == plan_code))
    if billing_plan is None:
        billing_plan = BillingPlan(code=plan_code, name=plan_code.capitalize(), prices={})
        db.add(billing_plan)
        db.flush()
    today = utcnow().date()
    for previous in db.scalars(
        select(Subscription).where(Subscription.organization_id == organization.id, Subscription.status == "active")
    ).all():
        previous.status, previous.ended_at = "cancelled", today
    subscription = Subscription(
        organization_id=organization.id, plan_id=billing_plan.id, currency=currency, started_at=today
    )
    db.add(subscription)
    db.flush()
    period_end = today + timedelta(days=365 if cycle == "annual" else 30)
    year = today.year
    db.add(
        Invoice(
            number=f"INV-{year}-{next_value(db, f'INV-{year}'):06d}",
            organization_id=organization.id,
            subscription_id=subscription.id,
            period_start=today,
            period_end=period_end,
            currency=currency,
            status="paid",
            lines=[{"description": f"Forfait {plan_code} ({cycle})", "quantity": 1, "amount": str(price)}],
            subtotal=price,
            total=price,
            issued_at=utcnow(),
            paid_at=utcnow(),
            due_at=today,
        )
    )
    organization.credits_balance += plan["credits"]
    organization.plan_code = plan["code"]
    organization.production_enabled = True
    organization.live_status = "live"
    organization.enabled_modules = sorted(set(plan["modules"]))
    db.flush()
    _ledger(db, organization, plan["credits"], "plan", f"Forfait {plan_code}")
    ensure_key(db, organization, "production", principal.actor_id)
    audit.record(
        db,
        action="billing.plan_subscribed",
        resource_type="organization",
        resource_id=organization.id,
        principal=principal,
        organization_id=organization.id,
        details={"plan": plan["code"], "credits": plan["credits"], "currency": currency, "cycle": cycle},
    )
    db.commit()
    return organization


def history(db: Session, organization_id: uuid.UUID, limit: int = 50) -> list[CreditTransaction]:
    return list(
        db.scalars(
            select(CreditTransaction)
            .where(CreditTransaction.organization_id == organization_id)
            .order_by(CreditTransaction.created_at.desc())
            .limit(limit)
        ).all()
    )


def all_plans() -> list[dict]:
    return PLANS
