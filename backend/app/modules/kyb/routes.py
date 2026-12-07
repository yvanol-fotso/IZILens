import json
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.common.enums import PLATFORM_ROLES, UserRole
from app.common.schemas import Page
from app.core import tasks
from app.core.database import get_db
from app.core.dependencies import require_access
from app.core.exceptions import ValidationFailed
from app.core.principal import Principal
from app.modules.kyb import service
from app.modules.kyb.schemas import KybCaseDetail, KybCaseSummary, KybDecision, KybRequestInfo, KybStats

router = APIRouter(prefix="/kyb", tags=["KYB"])
admin_router = APIRouter(prefix="/admin/kyb", tags=["Back-office KYB"])

read_access = require_access(UserRole.ADMIN, UserRole.REVIEWER, UserRole.VIEWER, UserRole.INTEGRATION, module="kyb")
write_access = require_access(UserRole.ADMIN, UserRole.REVIEWER, UserRole.INTEGRATION, module="kyb")
# Le client valide lui-même les dossiers KYB de ses propres clients ; Kafintech garde la main depuis le back-office.
decide_access = require_access(UserRole.ADMIN, UserRole.REVIEWER, *PLATFORM_ROLES, module="kyb")
platform = require_access(*PLATFORM_ROLES, tenant=False)

STATUS_PATTERN = r"^(processing|manual_review|action_required|approved|rejected)$"


def _people(raw: str | None, field: str) -> list[dict]:
    if not raw:
        return []
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValidationFailed(f"{field} : JSON invalide", code="INVALID_JSON") from exc
    if not isinstance(value, list):
        raise ValidationFailed(f"{field} : une liste est attendue", code="INVALID_JSON")
    return value


def _files(**named: UploadFile | list[UploadFile] | None) -> list[tuple[str, UploadFile]]:
    out: list[tuple[str, UploadFile]] = []
    for doc_type, value in named.items():
        for upload in value if isinstance(value, list) else [value]:
            if upload is not None and upload.filename:
                out.append((doc_type, upload))
    return out


def _detail(case, principal: Principal) -> KybCaseDetail:
    return KybCaseDetail(**service.detail(case, principal.role))


@router.post(
    "/cases",
    response_model=KybCaseDetail,
    status_code=201,
    summary="Créer un dossier KYB (multipart) : informations de l'entreprise et documents ; l'analyse démarre aussitôt",
)
def create_case(
    background_tasks: BackgroundTasks,
    company_name: str = Form(..., max_length=200),
    registration_number: str = Form(..., max_length=64),
    country_code: str = Form(..., min_length=2, max_length=2),
    legal_form: str | None = Form(None, max_length=60),
    tax_id: str | None = Form(None, max_length=64),
    incorporation_date: str | None = Form(None, max_length=10),
    address: str | None = Form(None, max_length=300),
    website: str | None = Form(None, max_length=200),
    contact_email: str | None = Form(None, max_length=200),
    reference: str | None = Form(None, max_length=64),
    directors: str | None = Form(None, description='JSON : [{"full_name": "...", "role": "Gérant", "nationality": "CM"}]'),
    ubos: str | None = Form(None, description='JSON : [{"full_name": "...", "ownership_pct": 60}]'),
    registration_certificate: UploadFile = File(..., description="Extrait RCCM / Kbis / registre (PDF, JPEG, PNG)"),
    articles_of_association: UploadFile | None = File(None),
    proof_of_address: UploadFile | None = File(None),
    tax_certificate: UploadFile | None = File(None),
    director_id: UploadFile | None = File(None),
    ubo_declaration: UploadFile | None = File(None),
    other: list[UploadFile] | None = File(None),
    principal: Principal = Depends(write_access),
    db: Session = Depends(get_db),
):
    case = service.create_case(
        db,
        principal,
        company_name=company_name,
        registration_number=registration_number,
        country_code=country_code,
        legal_form=legal_form,
        tax_id=tax_id,
        incorporation_date=incorporation_date,
        address=address,
        website=website,
        contact_email=contact_email,
        reference=reference,
        directors=_people(directors, "directors"),
        ubos=_people(ubos, "ubos"),
        files=_files(
            registration_certificate=registration_certificate,
            articles_of_association=articles_of_association,
            proof_of_address=proof_of_address,
            tax_certificate=tax_certificate,
            director_id=director_id,
            ubo_declaration=ubo_declaration,
            other=other,
        ),
    )
    tasks.enqueue(background_tasks, "kyb.analyze", case_id=str(case.id))
    return _detail(case, principal)


@router.get("/cases", response_model=Page[KybCaseSummary], summary="Dossiers KYB de l'organisation")
def list_cases(
    status: str | None = Query(None, pattern=STATUS_PATTERN),
    search: str | None = Query(None, max_length=100, description="Raison sociale, numéro ou référence"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    principal: Principal = Depends(read_access),
    db: Session = Depends(get_db),
):
    rows, total = service.list_cases(
        db, principal.organization_id, page=page, page_size=page_size, status=status, search=search
    )
    return Page(items=[service.summary(c) for c in rows], total=total, page=page, page_size=page_size)


@router.get("/stats", response_model=KybStats, summary="Compteurs KYB par statut")
def stats(principal: Principal = Depends(read_access), db: Session = Depends(get_db)):
    return service.stats(db, principal.organization_id)


@router.get("/cases/{case_id}", response_model=KybCaseDetail, summary="Détail d'un dossier KYB")
def get_case(case_id: uuid.UUID, principal: Principal = Depends(read_access), db: Session = Depends(get_db)):
    return _detail(service.scoped_case(db, principal, case_id), principal)


@router.get("/cases/{case_id}/documents/{document_id}/content", summary="Contenu d'un document (déchiffré)")
def document_content(
    case_id: uuid.UUID, document_id: uuid.UUID, principal: Principal = Depends(write_access), db: Session = Depends(get_db)
):
    data, document = service.document_content(service.scoped_case(db, principal, case_id), document_id)
    return Response(
        content=data,
        media_type=document.mime_type,
        headers={"Cache-Control": "no-store", "Content-Disposition": f'inline; filename="{document.doc_type}"'},
    )


@router.post("/cases/{case_id}/documents", response_model=KybCaseDetail, summary="Compléter le dossier et relancer l'analyse")
def add_documents(
    case_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    registration_certificate: UploadFile | None = File(None),
    articles_of_association: UploadFile | None = File(None),
    proof_of_address: UploadFile | None = File(None),
    tax_certificate: UploadFile | None = File(None),
    director_id: UploadFile | None = File(None),
    ubo_declaration: UploadFile | None = File(None),
    other: list[UploadFile] | None = File(None),
    principal: Principal = Depends(write_access),
    db: Session = Depends(get_db),
):
    case = service.add_documents(
        db,
        principal,
        service.scoped_case(db, principal, case_id),
        _files(
            registration_certificate=registration_certificate,
            articles_of_association=articles_of_association,
            proof_of_address=proof_of_address,
            tax_certificate=tax_certificate,
            director_id=director_id,
            ubo_declaration=ubo_declaration,
            other=other,
        ),
    )
    tasks.enqueue(background_tasks, "kyb.analyze", case_id=str(case.id))
    return _detail(case, principal)


@router.post("/cases/{case_id}/reanalyze", response_model=KybCaseDetail, summary="Relancer l'analyse automatique")
def reanalyze(case_id: uuid.UUID, principal: Principal = Depends(write_access), db: Session = Depends(get_db)):
    case = service.scoped_case(db, principal, case_id)
    if case.status in service.OPEN_STATUSES:
        case.status = "processing"
        db.commit()
        service.analyze(db, case)
    return _detail(case, principal)


@router.post("/cases/{case_id}/decision", response_model=KybCaseDetail, summary="Valider ou refuser (motif obligatoire si refus)")
def decision(
    case_id: uuid.UUID,
    payload: KybDecision,
    background_tasks: BackgroundTasks,
    principal: Principal = Depends(decide_access),
    db: Session = Depends(get_db),
):
    case = service.decide(db, principal, service.scoped_case(db, principal, case_id), payload.decision, payload.reason)
    tasks.enqueue(background_tasks, "webhooks.dispatch")
    return _detail(case, principal)


@router.post("/cases/{case_id}/request-info", response_model=KybCaseDetail, summary="Demander un complément")
def request_info(
    case_id: uuid.UUID, payload: KybRequestInfo, principal: Principal = Depends(decide_access), db: Session = Depends(get_db)
):
    case = service.request_info(db, principal, service.scoped_case(db, principal, case_id), payload.message)
    return _detail(case, principal)


# ----------------------------------------------------------------------------- back-office Kafintech


@admin_router.get("/cases", response_model=Page[KybCaseSummary], summary="Tous les dossiers KYB (toutes organisations)")
def admin_list(
    status: str | None = Query(None, pattern=STATUS_PATTERN),
    search: str | None = Query(None, max_length=100),
    organization_id: uuid.UUID | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    principal: Principal = Depends(platform),
    db: Session = Depends(get_db),
):
    rows, total = service.list_cases(db, organization_id, page=page, page_size=page_size, status=status, search=search)
    return Page(items=[service.summary(c) for c in rows], total=total, page=page, page_size=page_size)


@admin_router.get("/stats", response_model=KybStats, summary="Compteurs KYB (plateforme)")
def admin_stats(principal: Principal = Depends(platform), db: Session = Depends(get_db)):
    return service.stats(db, None)


@admin_router.get("/cases/{case_id}", response_model=KybCaseDetail, summary="Détail d'un dossier KYB")
def admin_get(case_id: uuid.UUID, principal: Principal = Depends(platform), db: Session = Depends(get_db)):
    return _detail(service.scoped_case(db, principal, case_id), principal)


@admin_router.get("/cases/{case_id}/documents/{document_id}/content", summary="Contenu d'un document")
def admin_document(
    case_id: uuid.UUID, document_id: uuid.UUID, principal: Principal = Depends(platform), db: Session = Depends(get_db)
):
    data, document = service.document_content(service.scoped_case(db, principal, case_id), document_id)
    return Response(content=data, media_type=document.mime_type, headers={"Cache-Control": "no-store"})


@admin_router.post("/cases/{case_id}/decision", response_model=KybCaseDetail, summary="Décision Kafintech")
def admin_decision(
    case_id: uuid.UUID, payload: KybDecision, principal: Principal = Depends(platform), db: Session = Depends(get_db)
):
    case = service.decide(db, principal, service.scoped_case(db, principal, case_id), payload.decision, payload.reason)
    return _detail(case, principal)


@admin_router.post("/cases/{case_id}/request-info", response_model=KybCaseDetail, summary="Demander un complément")
def admin_request_info(
    case_id: uuid.UUID, payload: KybRequestInfo, principal: Principal = Depends(platform), db: Session = Depends(get_db)
):
    case = service.request_info(db, principal, service.scoped_case(db, principal, case_id), payload.message)
    return _detail(case, principal)


def _rows(items: list[dict]) -> dict:
    return {"items": items, "total": len(items), "page": 1, "page_size": max(len(items), 1)}


@admin_router.get("/cases/{case_id}/directors", summary="Dirigeants du dossier")
def admin_directors(case_id: uuid.UUID, principal: Principal = Depends(platform), db: Session = Depends(get_db)):
    case = service.scoped_case(db, principal, case_id)
    return _rows([{**p, "status": "declared"} for p in (case.directors or [])])


@admin_router.get("/cases/{case_id}/ubos", summary="Bénéficiaires effectifs du dossier")
def admin_ubos(case_id: uuid.UUID, principal: Principal = Depends(platform), db: Session = Depends(get_db)):
    case = service.scoped_case(db, principal, case_id)
    return _rows([{**p, "ownership_percent": p.get("ownership_pct"), "relationship": p.get("role")} for p in (case.ubos or [])])


@admin_router.get("/cases/{case_id}/documents", summary="Documents du dossier")
def admin_documents(case_id: uuid.UUID, principal: Principal = Depends(platform), db: Session = Depends(get_db)):
    case = service.scoped_case(db, principal, case_id)
    return _rows([
        {"id": str(d.id), "document_type": d.doc_type, "file_name": d.filename, "result": d.mime_type,
         "created_at": d.created_at.isoformat() if d.created_at else None}
        for d in case.documents
    ])


@admin_router.get("/cases/{case_id}/history", summary="Historique du dossier")
def admin_history(case_id: uuid.UUID, principal: Principal = Depends(platform), db: Session = Depends(get_db)):
    case = service.scoped_case(db, principal, case_id)
    events = list(reversed(case.events or []))
    return _rows([
        {"created_at": e.get("at"), "actor": e.get("actor"), "action": e.get("type"),
         "reason": (e.get("details") or {}).get("reason") or (e.get("details") or {}).get("message")}
        for e in events
    ])
