"""Grille tarifaire et documents légaux : lecture publique, écriture réservée à Kafintech, historique conservé."""

import copy
import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import NotFound, ValidationFailed
from app.core.principal import Principal
from app.modules.audit import service as audit
from app.modules.platform_content.models import LegalDocument, PricingVersion

_CUR = ("CAD", "USD", "EUR", "XOF", "XAF")


def _money(cad, usd, eur, xof):
    return {"CAD": cad, "USD": usd, "EUR": eur, "XOF": xof, "XAF": xof}


DEFAULT_PRICING = {
    "plans": {
        "starter": {"monthly": _money(99, 79, 69, 49000), "annual": _money(990, 790, 690, 490000), "minimum_commitment": _money(0, 0, 0, 0)},
        "business": {"monthly": _money(299, 239, 209, 149000), "annual": _money(2990, 2390, 2090, 1490000), "minimum_commitment": _money(0, 0, 0, 0)},
        "enterprise": {"monthly": _money(999, 799, 699, 499000), "annual": _money(9990, 7990, 6990, 4990000), "minimum_commitment": _money(1500, 1200, 1100, 750000)},
    },
    "usage": {"kyc": _money(1.5, 1.2, 1.1, 750), "kyb": _money(4.5, 3.6, 3.3, 2250), "biometrics": _money(0.8, 0.65, 0.6, 400)},
    "options": {"monitoring_monthly": _money(49, 39, 35, 24000)},
    "integration_fee": {"enabled": True, "amounts": _money(2500, 2000, 1800, 1200000)},
}


def validate_pricing(data: dict) -> dict:
    """Vérifie la forme de la grille (plans × devises) ; refuse tout montant négatif."""
    if not isinstance(data, dict) or "plans" not in data:
        raise ValidationFailed("Grille tarifaire invalide", code="INVALID_PRICING")

    def walk(node):
        if isinstance(node, dict):
            for v in node.values():
                walk(v)
        elif isinstance(node, (int, float)) and not isinstance(node, bool):
            if node < 0:
                raise ValidationFailed("Un montant ne peut pas être négatif", code="INVALID_PRICING")

    walk(data)
    merged = copy.deepcopy(DEFAULT_PRICING)
    for key in ("plans", "usage", "options"):
        for name, value in (data.get(key) or {}).items():
            if key == "plans":
                merged["plans"].setdefault(name, {}).update(value)
            else:
                merged[key].setdefault(name, {}).update(value)
    if isinstance(data.get("integration_fee"), dict):
        merged["integration_fee"].update(data["integration_fee"])
    return merged


def current_pricing(db: Session) -> dict:
    row = db.scalar(select(PricingVersion).order_by(PricingVersion.version.desc()).limit(1))
    return {"version": row.version if row else 0, "data": row.data if row else DEFAULT_PRICING, "published_at": row.created_at if row else None}


def pricing_history(db: Session) -> list[dict]:
    rows = db.scalars(select(PricingVersion).order_by(PricingVersion.version.desc()).limit(50)).all()
    return [{"id": r.id, "version": r.version, "reason": r.reason, "created_at": r.created_at, "data": r.data} for r in rows]


def save_pricing(db: Session, principal: Principal, data: dict, reason: str | None) -> dict:
    """Crée une nouvelle version (la précédente reste consultable)."""
    merged = validate_pricing(data)
    last = db.scalar(select(func.max(PricingVersion.version))) or 0
    if last == 0:  # première modification : on conserve d'abord la grille d'origine comme version 1
        db.add(PricingVersion(version=1, data=DEFAULT_PRICING, reason="Grille d'origine"))
        last = 1
    row = PricingVersion(version=last + 1, data=merged, reason=reason, created_by_user_id=principal.actor_id)
    db.add(row)
    audit.record(db, action="pricing.saved", resource_type="pricing", principal=principal, details={"version": last + 1})
    db.commit()
    return current_pricing(db)


# ----------------------------------------------------------------------------- documents légaux

KINDS = ("terms", "privacy", "cookies")


def current_legal(db: Session, kind: str, locale: str) -> LegalDocument | None:
    return db.scalar(
        select(LegalDocument).where(LegalDocument.kind == kind, LegalDocument.locale == locale, LegalDocument.is_current.is_(True))
    )


def legal_history(db: Session, kind: str, locale: str) -> list[LegalDocument]:
    return list(
        db.scalars(
            select(LegalDocument).where(LegalDocument.kind == kind, LegalDocument.locale == locale).order_by(LegalDocument.version.desc())
        ).all()
    )


def save_legal(
    db: Session, principal: Principal, *, kind: str, locale: str, title: str, body: str, label: str | None
) -> LegalDocument:
    """Publie une nouvelle version ; la version en vigueur devient une archive (jamais écrasée)."""
    last = db.scalar(
        select(func.max(LegalDocument.version)).where(LegalDocument.kind == kind, LegalDocument.locale == locale)
    ) or 0
    db.execute(
        update(LegalDocument).where(LegalDocument.kind == kind, LegalDocument.locale == locale).values(is_current=False)
    )
    doc = LegalDocument(
        kind=kind, locale=locale, version=last + 1, title=title, body=body, label=label, is_current=True,
        created_by_user_id=principal.actor_id,
    )
    db.add(doc)
    db.flush()
    audit.record(
        db, action="legal.saved", resource_type="legal_document", resource_id=doc.id, principal=principal,
        details={"kind": kind, "locale": locale, "version": doc.version},
    )
    db.commit()
    return doc


def restore_legal(db: Session, principal: Principal, doc_id: uuid.UUID) -> LegalDocument:
    source = db.get(LegalDocument, doc_id)
    if source is None:
        raise NotFound("Version introuvable", code="LEGAL_VERSION_NOT_FOUND")
    return save_legal(
        db, principal, kind=source.kind, locale=source.locale, title=source.title, body=source.body,
        label=f"Restauration v{source.version}",
    )


def legal_dict(doc: LegalDocument, with_body: bool = True) -> dict:
    out = {
        "id": doc.id, "kind": doc.kind, "locale": doc.locale, "version": doc.version, "title": doc.title,
        "label": doc.label, "is_current": doc.is_current, "created_at": doc.created_at,
    }
    if with_body:
        out["body"] = doc.body
    return out
