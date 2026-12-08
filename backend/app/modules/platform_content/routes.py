import uuid

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.common.enums import UserRole
from app.core.database import get_db
from app.core.dependencies import require_access
from app.core.exceptions import NotFound
from app.core.principal import Principal
from app.modules.platform_content import service

public_router = APIRouter(prefix="/public", tags=["Public : tarifs et documents légaux"])
admin_router = APIRouter(prefix="/admin/content", tags=["Back-office : tarifs et documents légaux"])
super_only = require_access(UserRole.SUPER_ADMIN, tenant=False)
KIND = Query(..., pattern=r"^(terms|privacy|cookies)$")
LOCALE = Query("fr", pattern=r"^(fr|en)$")


class PricingSave(BaseModel):
    data: dict
    reason: str | None = Field(default=None, max_length=300)


class LegalSave(BaseModel):
    kind: str = Field(pattern=r"^(terms|privacy|cookies)$")
    locale: str = Field(pattern=r"^(fr|en)$")
    title: str = Field(min_length=2, max_length=200)
    body: str = Field(min_length=10, max_length=200_000)
    label: str | None = Field(default=None, max_length=120)


@public_router.get("/pricing", summary="Grille tarifaire en vigueur (site public et facturation de l'application)")
def public_pricing(response: Response, db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "public, max-age=30"
    return service.current_pricing(db)


@public_router.get("/legal/{kind}", summary="Document légal en vigueur (404 : le site utilise son texte d'origine)")
def public_legal(kind: str, response: Response, locale: str = LOCALE, db: Session = Depends(get_db)):
    if kind not in service.KINDS:
        raise NotFound("Document inconnu", code="LEGAL_NOT_FOUND")
    doc = service.current_legal(db, kind, locale)
    if doc is None:
        raise NotFound("Aucune version publiée", code="LEGAL_NOT_FOUND")
    response.headers["Cache-Control"] = "public, max-age=60"
    return service.legal_dict(doc)


@admin_router.get("/pricing", summary="Grille tarifaire en vigueur")
def admin_pricing(_: Principal = Depends(super_only), db: Session = Depends(get_db)):
    return service.current_pricing(db)


@admin_router.get("/pricing/history", summary="Historique des versions de la grille")
def admin_pricing_history(_: Principal = Depends(super_only), db: Session = Depends(get_db)):
    return service.pricing_history(db)


@admin_router.put("/pricing", summary="Enregistrer une nouvelle version de la grille (la précédente est conservée)")
def admin_pricing_save(payload: PricingSave, principal: Principal = Depends(super_only), db: Session = Depends(get_db)):
    return service.save_pricing(db, principal, payload.data, payload.reason)


@admin_router.get("/legal", summary="Version en vigueur + historique d'un document")
def admin_legal(kind: str = KIND, locale: str = LOCALE, _: Principal = Depends(super_only), db: Session = Depends(get_db)):
    current = service.current_legal(db, kind, locale)
    return {
        "current": service.legal_dict(current) if current else None,
        "history": [service.legal_dict(d, with_body=False) for d in service.legal_history(db, kind, locale)],
    }


@admin_router.get("/legal/versions/{doc_id}", summary="Contenu d'une version précise")
def admin_legal_version(doc_id: uuid.UUID, _: Principal = Depends(super_only), db: Session = Depends(get_db)):
    from app.modules.platform_content.models import LegalDocument

    doc = db.get(LegalDocument, doc_id)
    if doc is None:
        raise NotFound("Version introuvable", code="LEGAL_VERSION_NOT_FOUND")
    return service.legal_dict(doc)


@admin_router.post("/legal", status_code=201, summary="Publier une nouvelle version (l'ancienne est archivée)")
def admin_legal_save(payload: LegalSave, principal: Principal = Depends(super_only), db: Session = Depends(get_db)):
    return service.legal_dict(
        service.save_legal(db, principal, kind=payload.kind, locale=payload.locale, title=payload.title, body=payload.body, label=payload.label)
    )


@admin_router.post("/legal/versions/{doc_id}/restore", status_code=201, summary="Republier une ancienne version")
def admin_legal_restore(doc_id: uuid.UUID, principal: Principal = Depends(super_only), db: Session = Depends(get_db)):
    return service.legal_dict(service.restore_legal(db, principal, doc_id))
