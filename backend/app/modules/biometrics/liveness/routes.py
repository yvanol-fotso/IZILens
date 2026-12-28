import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Header, Query, Request, UploadFile
from sqlalchemy.orm import Session

from app.common.enums import PLATFORM_ROLES, UserRole
from app.common.schemas import Page
from app.core import tasks
from app.core.database import get_db
from app.core.dependencies import client_ip, require_access
from app.core.principal import Principal
from app.core.rate_limit import limiter
from app.modules.biometrics.liveness import service
from app.modules.biometrics.liveness.schemas import (
    LivenessLink,
    LivenessListItem,
    LivenessPublicView,
    LivenessStart,
    LivenessStats,
    LivenessSubmitResult,
    LivenessSummary,
)
from app.modules.kyc import service as kyc
from app.modules.kyc.visibility import DOCUMENT_ROLES

LIVENESS_HEADER = "X-Liveness-Token"

router = APIRouter(tags=["Liveness"])

start_access = require_access(UserRole.ADMIN, UserRole.REVIEWER, UserRole.INTEGRATION, module="liveness")
read_access = require_access(UserRole.ADMIN, UserRole.REVIEWER, UserRole.VIEWER, UserRole.INTEGRATION, module="kyc")


@router.post(
    "/kyc/cases/{case_id}/liveness",
    response_model=LivenessLink,
    status_code=201,
    summary="Générer le lien de liveness (QR code, e-mail facultatif) pour un dossier dont le document est lu",
)
def start(
    case_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    payload: LivenessStart | None = None,
    principal: Principal = Depends(start_access),
    db: Session = Depends(get_db),
):
    payload = payload or LivenessStart()
    case = kyc.scoped_case(db, principal, case_id, allow_onboarding=True)
    base_url = service.resolve_base_url(payload.base_url)
    session, token = service.start_session(
        db, principal, case, email=payload.email, language=payload.language, base_url=base_url
    )
    if session.sent_by_email:
        tasks.enqueue(background_tasks, "emails.dispatch")
    url = service.liveness_url(token, base_url)
    return LivenessLink(
        session_id=session.id,
        token=token,
        url=url,
        qr_svg=service.qr_svg(url),
        expires_at=session.expires_at,
        challenge=session.challenge,
        email_sent=session.sent_by_email,
    )


@router.post(
    "/kyc/cases/{case_id}/liveness/video",
    response_model=LivenessSummary,
    status_code=201,
    summary="Liveness par vidéo : 1 vidéo obligatoire (+1 facultative) où la personne regarde la caméra puis tourne la tête",
)
def start_video(
    case_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    video: UploadFile = File(..., description="MP4, MOV, WebM ou AVI, 80 Mo max"),
    video_2: UploadFile | None = File(None, description="Seconde vidéo facultative (ex. rotation de la tête)"),
    principal: Principal = Depends(start_access),
    db: Session = Depends(get_db),
):
    case = kyc.scoped_case(db, principal, case_id, allow_onboarding=True)
    session = service.analyze_videos(db, principal, case, [video, video_2])
    tasks.enqueue(background_tasks, "webhooks.dispatch")
    return service.summarize(session, with_images=principal.role in DOCUMENT_ROLES)


@router.get(
    "/kyc/cases/{case_id}/liveness",
    response_model=list[LivenessSummary],
    summary="Sessions de liveness du dossier (résultats, score de similarité, visage capturé)",
)
def list_sessions(case_id: uuid.UUID, principal: Principal = Depends(read_access), db: Session = Depends(get_db)):
    case = kyc.scoped_case(db, principal, case_id)
    with_images = principal.role in DOCUMENT_ROLES
    return [service.summarize(s, with_images=with_images) for s in reversed(getattr(case, "liveness_sessions", []))]


def _org_scope(principal: Principal):
    return None if principal.role in PLATFORM_ROLES else principal.organization_id


def _list(
    principal: Principal,
    db: Session,
    page: int,
    page_size: int,
    status: str | None,
    search: str | None,
    completed_only: bool,
):
    rows, total = service.list_sessions(
        db,
        _org_scope(principal),
        page=page,
        page_size=page_size,
        status=status or None,
        search=search or None,
        completed_only=completed_only,
    )
    return Page(items=[service.list_item(s) for s in rows], total=total, page=page, page_size=page_size)


@router.get(
    "/liveness/sessions",
    response_model=Page[LivenessListItem],
    summary="Toutes les sessions de liveness de l'organisation (liens en attente compris)",
)
def all_sessions(
    status: str | None = Query(None, pattern=r"^(pending|passed|failed|review|expired|cancelled)$"),
    search: str | None = Query(None, max_length=64, description="Référence du dossier"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    principal: Principal = Depends(read_access),
    db: Session = Depends(get_db),
):
    return _list(principal, db, page, page_size, status, search, completed_only=False)


@router.get(
    "/liveness/stats",
    response_model=LivenessStats,
    summary="Compteurs par statut, seuil de comparaison et état des modèles de visage",
)
def liveness_stats(principal: Principal = Depends(read_access), db: Session = Depends(get_db)):
    return service.stats(db, _org_scope(principal))


@router.get(
    "/biometrics/sessions",
    response_model=Page[LivenessListItem],
    tags=["Biométrie"],
    summary="Résultats de comparaison faciale (sessions terminées : liveness + visage vs photo du document)",
)
def biometric_sessions(
    status: str | None = Query(None, pattern=r"^(passed|failed|review)$"),
    search: str | None = Query(None, max_length=64),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    principal: Principal = Depends(read_access),
    db: Session = Depends(get_db),
):
    return _list(principal, db, page, page_size, status, search, completed_only=True)


# ----------------------------------------------------------------------------- parcours public (la personne vérifiée)


def _session(request: Request, token: str | None, db: Session):
    limiter.check(f"liveness:{client_ip(request)}", 60, 60)
    return service.session_from_token(db, token)


@router.get(
    "/liveness/session",
    response_model=LivenessPublicView,
    tags=["Parcours hébergé"],
    summary="État du lien de liveness et consignes (en-tête X-Liveness-Token)",
)
def public_view(
    request: Request, token: str | None = Header(None, alias=LIVENESS_HEADER), db: Session = Depends(get_db)
):
    session = _session(request, token, db)
    case = kyc.scoped_case_by_id(db, session.case_id)
    lang = case.language if case.language in ("fr", "en") else "fr"
    left = max(session.max_submissions - session.submissions, 0)
    message = None if session.status == "pending" else service._msg(
        {"passed": "passed", "failed": "failed", "review": "review"}.get(session.status, "failed"), lang
    )
    return LivenessPublicView(
        status=session.status,
        language=lang,
        reference=case.reference,
        challenge=session.challenge,
        expires_at=session.expires_at,
        submissions_left=left,
        can_submit=session.status == "pending" and left > 0,
        message=message,
    )


@router.post(
    "/liveness/session/frames",
    response_model=LivenessSubmitResult,
    tags=["Parcours hébergé"],
    summary="Envoyer les captures dans l'ordre du défi (champ multipart « frames » répété)",
)
def public_submit(
    request: Request,
    background_tasks: BackgroundTasks,
    frames: list[UploadFile] = File(...),
    token: str | None = Header(None, alias=LIVENESS_HEADER),
    db: Session = Depends(get_db),
):
    session = _session(request, token, db)
    outcome = service.submit(db, session, frames)
    if outcome["final"]:
        tasks.enqueue(background_tasks, "webhooks.dispatch")
    return LivenessSubmitResult(**outcome)
