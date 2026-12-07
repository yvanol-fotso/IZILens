"""KYB : création du dossier entreprise, analyse automatique des documents, revue humaine.

Contrôles automatiques (aucun refus automatique : la décision reste humaine) :
- documents_required    : extrait d'immatriculation (RCCM / Kbis / registre) fourni ;
- documents_recommended : statuts et justificatif de siège ;
- file_integrity        : fichiers réellement PDF / JPEG / PNG et lisibles ;
- registration_format   : numéro d'immatriculation plausible (format RCCM pour l'espace OHADA) ;
- name_in_documents     : raison sociale et numéro retrouvés dans le texte des documents (PDF texte, OCR images) ;
- representatives       : au moins un dirigeant déclaré ;
- duplicates            : même entreprise ou même fichier déjà soumis dans l'organisation.
"""

import hashlib
import io
import logging
import re
import unicodedata
import uuid
from typing import Any

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.common.enums import PLATFORM_ROLES, UserRole
from app.core.config import get_settings
from app.core.exceptions import Conflict, NotFound, ValidationFailed
from app.core.principal import Principal
from app.core.time import utcnow
from app.modules.audit import service as audit
from app.modules.kyb.models import KybCase, KybDocument
from app.modules.kyb.schemas import DOC_TYPES, RECOMMENDED_DOCS, REQUIRED_DOCS, Person
from app.shared.storage.base import StorageError
from app.shared.storage.local import get_storage
from app.shared.validation.files import read_upload

logger = logging.getLogger("app.kyb")

OHADA = {"CM", "CI", "SN", "BJ", "TG", "GA", "CD", "CG", "BF", "ML", "NE", "TD", "CF", "GN", "GQ", "KM", "GW"}
SIGNATURES = {b"%PDF": "application/pdf", b"\xff\xd8\xff": "image/jpeg", b"\x89PNG\r\n\x1a\n": "image/png"}
OPEN_STATUSES = ("processing", "manual_review", "action_required")
DECIDABLE = ("manual_review", "action_required")
MAX_DOC_MB = 15


# ----------------------------------------------------------------------------- utilitaires


def _norm(text: str | None) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _compact(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", _norm(text))


def _event(case: KybCase, kind: str, actor: str | None, **details: Any) -> None:
    case.events = [*(case.events or []), {"at": utcnow().isoformat(), "type": kind, "actor": actor, "details": details}]


def _mime(data: bytes) -> str | None:
    return next((mime for sig, mime in SIGNATURES.items() if data.startswith(sig)), None)


def scoped_case(db: Session, principal: Principal, case_id: uuid.UUID) -> KybCase:
    case = db.get(KybCase, case_id)
    if case is None or (principal.role not in PLATFORM_ROLES and case.organization_id != principal.organization_id):
        raise NotFound("Dossier KYB introuvable", code="KYB_CASE_NOT_FOUND")
    return case


# ----------------------------------------------------------------------------- création


def _parse_people(raw: list[dict] | None) -> list[dict]:
    people = []
    for item in raw or []:
        if isinstance(item, dict) and str(item.get("full_name") or "").strip():
            people.append(Person(**item).model_dump(exclude_none=True))
    return people[:20]


def _store_document(db: Session, case: KybCase, doc_type: str, upload: UploadFile) -> KybDocument:
    if doc_type not in DOC_TYPES:
        raise ValidationFailed(f"Type de document inconnu : {doc_type}", code="UNKNOWN_DOCUMENT_TYPE")
    data = read_upload(upload, MAX_DOC_MB * 1024 * 1024)
    mime = _mime(data)
    if mime is None:
        raise ValidationFailed(
            f"{upload.filename or doc_type} : format non supporté (PDF, JPEG ou PNG)", code="UNSUPPORTED_DOCUMENT_FORMAT"
        )
    key = get_storage().save(organization_id=case.organization_id, case_id=case.id, data=data)
    document = KybDocument(
        case_id=case.id,
        organization_id=case.organization_id,
        doc_type=doc_type,
        filename=(upload.filename or f"{doc_type}.bin")[:200],
        mime_type=mime,
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        storage_key=key,
    )
    db.add(document)
    case.documents.append(document)
    return document


def create_case(
    db: Session,
    principal: Principal,
    *,
    company_name: str,
    registration_number: str,
    country_code: str,
    files: list[tuple[str, UploadFile]],
    legal_form: str | None = None,
    tax_id: str | None = None,
    incorporation_date: str | None = None,
    address: str | None = None,
    website: str | None = None,
    contact_email: str | None = None,
    reference: str | None = None,
    directors: list[dict] | None = None,
    ubos: list[dict] | None = None,
) -> KybCase:
    if len(company_name.strip()) < 2:
        raise ValidationFailed("Raison sociale requise", code="COMPANY_NAME_REQUIRED")
    if len(registration_number.strip()) < 3:
        raise ValidationFailed("Numéro d'immatriculation requis", code="REGISTRATION_NUMBER_REQUIRED")
    if not re.fullmatch(r"[A-Za-z]{2}", country_code or ""):
        raise ValidationFailed("Pays invalide (code ISO à 2 lettres)", code="INVALID_COUNTRY")
    if incorporation_date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", incorporation_date):
        raise ValidationFailed("Date de création au format AAAA-MM-JJ", code="INVALID_DATE")
    if not files:
        raise ValidationFailed("Ajoutez au moins l'extrait d'immatriculation", code="DOCUMENTS_REQUIRED")
    from app.modules.credits import service as credits

    credits.consume(db, principal, "kyb")
    if reference and db.scalar(
        select(KybCase.id).where(KybCase.organization_id == principal.organization_id, KybCase.reference == reference)
    ):
        raise Conflict("Cette référence est déjà utilisée", code="REFERENCE_ALREADY_USED")

    case = KybCase(
        organization_id=principal.organization_id,
        reference=(reference or None),
        company_name=company_name.strip()[:200],
        registration_number=registration_number.strip()[:64],
        country_code=country_code.upper(),
        legal_form=(legal_form or None),
        tax_id=(tax_id or None),
        incorporation_date=(incorporation_date or None),
        address=(address or None),
        website=(website or None),
        contact_email=(contact_email or None),
        directors=_parse_people(directors),
        ubos=_parse_people(ubos),
        status="processing",
        checks=[],
        flags=[],
        events=[],
        created_by=principal.label[:80],
    )
    db.add(case)
    db.flush()
    stored = []
    try:
        for doc_type, upload in files:
            stored.append(_store_document(db, case, doc_type, upload))
    except Exception:
        for document in stored:
            _safe_delete(document.storage_key)
        raise
    _event(case, "created", principal.label, documents=[d.doc_type for d in stored])
    audit.record(
        db,
        action="kyb.case_created",
        resource_type="kyb_case",
        resource_id=case.id,
        principal=principal,
        organization_id=case.organization_id,
        details={"documents": len(stored)},
    )
    db.commit()
    return case


def add_documents(db: Session, principal: Principal, case: KybCase, files: list[tuple[str, UploadFile]]) -> KybCase:
    if case.status not in OPEN_STATUSES:
        raise Conflict("Le dossier est clos", code="INVALID_STATE")
    if not files:
        raise ValidationFailed("Aucun document", code="DOCUMENTS_REQUIRED")
    for doc_type, upload in files:
        _store_document(db, case, doc_type, upload)
    case.status = "processing"
    _event(case, "documents_added", principal.label, documents=[t for t, _ in files])
    db.commit()
    return case


def _safe_delete(key: str) -> None:
    try:
        get_storage().delete(key)
    except Exception:  # noqa: BLE001
        logger.warning("Suppression du fichier %s impossible", key)


# ----------------------------------------------------------------------------- analyse


def _document_text(document: KybDocument, data: bytes) -> str:
    """Texte du document : couche texte des PDF (pypdf), OCR pour les images si le moteur est disponible."""
    try:
        if document.mime_type == "application/pdf":
            try:
                from pypdf import PdfReader
            except ImportError:
                return ""
            reader = PdfReader(io.BytesIO(data))
            return "\n".join((page.extract_text() or "") for page in reader.pages[:10])
        from app.shared.ocr.engine import get_engine

        return "\n".join(line.text for line in get_engine().read(data))
    except Exception:  # noqa: BLE001 - un document illisible n'interrompt pas l'analyse
        logger.info("Texte non extrait pour le document %s", document.id)
        return ""


def _integrity(document: KybDocument, data: bytes) -> str | None:
    if _mime(data) != document.mime_type:
        return "signature"
    if document.mime_type.startswith("image/"):
        try:
            with Image.open(io.BytesIO(data)) as image:
                image.verify()
        except (UnidentifiedImageError, OSError, SyntaxError):
            return "image"
    elif b"%%EOF" not in data[-2048:]:
        return "pdf_truncated"
    return None


def _registration_format(case: KybCase) -> tuple[str, dict]:
    number = case.registration_number.upper()
    if case.country_code in OHADA:
        # RCCM : ex. RC/DLA/2019/B/1234, CM-DLA-01-2019-B12-01234, RCCM CI-ABJ-2018-B-12345
        ok = bool(re.search(r"\bRC|RCCM|^[A-Z]{2}[-/ ]?[A-Z]{3}", number)) and bool(re.search(r"\d{3,}", number))
        return ("passed" if ok else "warning"), {"expected": "RCCM (OHADA)", "value": case.registration_number}
    ok = bool(re.fullmatch(r"[A-Z0-9][A-Z0-9 ./\-]{2,40}", number)) and bool(re.search(r"\d", number))
    return ("passed" if ok else "warning"), {"value": case.registration_number}


def analyze(db: Session, case: KybCase) -> KybCase:
    storage = get_storage()
    checks: list[dict] = []
    flags: list[dict] = []
    types = {d.doc_type for d in case.documents}

    missing = [t for t in REQUIRED_DOCS if t not in types]
    checks.append({"type": "documents_required", "status": "failed" if missing else "passed", "required": True,
                   "details": {"missing": missing}})
    recommended = [t for t in RECOMMENDED_DOCS if t not in types]
    checks.append({"type": "documents_recommended", "status": "warning" if recommended else "passed",
                   "required": False, "details": {"missing": recommended}})

    broken: list[dict] = []
    texts: list[str] = []
    for document in case.documents:
        try:
            data = storage.load(document.storage_key)
        except StorageError:
            broken.append({"document_id": str(document.id), "reason": "storage"})
            continue
        problem = _integrity(document, data)
        if problem:
            broken.append({"document_id": str(document.id), "doc_type": document.doc_type, "reason": problem})
            continue
        if document.doc_type in ("registration_certificate", "articles_of_association", "tax_certificate", "proof_of_address"):
            texts.append(_document_text(document, data))
    checks.append({"type": "file_integrity", "status": "failed" if broken else "passed", "required": True,
                   "details": {"problems": broken}})

    status, details = _registration_format(case)
    checks.append({"type": "registration_format", "status": status, "required": False, "details": details})

    corpus = _norm(" ".join(texts))
    if not corpus:
        checks.append({"type": "name_in_documents", "status": "inconclusive", "required": False,
                       "details": {"reason": "no_text", "hint": "PDF scanné sans texte ou OCR indisponible : contrôle visuel"}})
    else:
        name_tokens = [t for t in _norm(case.company_name).split() if len(t) > 2 and t not in {"sarl", "sas", "sa", "ltd", "inc", "suarl", "gie", "llc"}]
        found_tokens = [t for t in name_tokens if t in corpus.split()]
        name_ok = bool(name_tokens) and len(found_tokens) / len(name_tokens) >= 0.6
        number_ok = _compact(case.registration_number) in corpus.replace(" ", "")
        status = "passed" if name_ok and number_ok else "warning" if name_ok or number_ok else "failed"
        checks.append({"type": "name_in_documents", "status": status, "required": False,
                       "details": {"company_name_found": name_ok, "registration_number_found": number_ok,
                                   "tokens_found": found_tokens}})
        if status == "failed":
            flags.append({"code": "NAME_NOT_IN_DOCUMENTS", "severity": "high",
                          "message": "Ni la raison sociale ni le numéro d'immatriculation ne figurent dans les documents."})
        case.extracted = {"text_excerpt": corpus[:1500], "characters": len(corpus)}

    checks.append({"type": "representatives", "status": "passed" if case.directors else "warning", "required": False,
                   "details": {"directors": len(case.directors or []), "ubos": len(case.ubos or [])}})

    same_company = db.scalar(
        select(func.count()).select_from(KybCase).where(
            KybCase.organization_id == case.organization_id,
            KybCase.id != case.id,
            KybCase.country_code == case.country_code,
            func.lower(KybCase.registration_number) == case.registration_number.lower(),
        )
    ) or 0
    hashes = [d.sha256 for d in case.documents]
    reused = db.scalar(
        select(func.count()).select_from(KybDocument).where(
            KybDocument.organization_id == case.organization_id,
            KybDocument.case_id != case.id,
            KybDocument.sha256.in_(hashes),
        )
    ) or 0 if hashes else 0
    checks.append({"type": "duplicates", "status": "warning" if (same_company or reused) else "passed", "required": False,
                   "details": {"same_company_cases": same_company, "reused_files": reused}})
    if same_company:
        flags.append({"code": "COMPANY_ALREADY_SUBMITTED", "severity": "medium",
                      "message": "Cette entreprise a déjà un autre dossier dans votre organisation."})
    if reused:
        flags.append({"code": "DOCUMENT_REUSED", "severity": "high",
                      "message": "Un fichier identique a déjà été soumis dans un autre dossier."})
    if missing:
        flags.append({"code": "REGISTRATION_CERTIFICATE_MISSING", "severity": "high",
                      "message": "L'extrait d'immatriculation est obligatoire."})
    if broken:
        flags.append({"code": "UNREADABLE_DOCUMENT", "severity": "high", "message": "Au moins un document est illisible ou corrompu."})

    weights = {"failed": 30, "warning": 10, "inconclusive": 5}
    score = min(100, sum(weights.get(c["status"], 0) for c in checks) + sum(25 for f in flags if f["severity"] == "high"))
    case.checks, case.flags, case.risk_score = checks, flags, score
    case.risk_level = "high" if score >= 50 else "medium" if score >= 20 else "low"
    if missing or broken:
        case.status, case.status_reason = "action_required", "DOCUMENTS_INVALID" if broken else "DOCUMENTS_MISSING"
    else:
        case.status, case.status_reason = "manual_review", "AWAITING_REVIEW"
    _event(case, "analyzed", "system", status=case.status, risk_score=score)
    db.commit()
    return case


def run_analysis(case_id: uuid.UUID) -> None:
    """Point d'entrée de la tâche de fond (`kyb.analyze`)."""
    from app.core.database import get_sessionmaker

    db = get_sessionmaker()()
    try:
        case = db.get(KybCase, case_id)
        if case is not None and case.status == "processing":
            analyze(db, case)
    except Exception:
        db.rollback()
        logger.exception("Analyse KYB en échec pour %s", case_id)
        case = db.get(KybCase, case_id)
        if case is not None:
            case.status, case.status_reason = "manual_review", "ANALYSIS_ERROR"
            db.commit()
    finally:
        db.close()


# ----------------------------------------------------------------------------- revue


def decide(db: Session, principal: Principal, case: KybCase, decision: str, reason: str | None) -> KybCase:
    if case.status not in DECIDABLE:
        raise Conflict("Ce dossier ne peut pas être décidé dans son statut actuel", code="INVALID_STATE")
    reason = (reason or "").strip() or None
    if decision == "rejected" and not reason:
        raise ValidationFailed("Un motif est requis pour un refus", code="REASON_REQUIRED")
    case.status, case.status_reason = decision, None
    case.decision_reason = reason
    case.decided_at = utcnow()
    case.decided_by_user_id = principal.actor_id if principal.kind == "user" else None
    _event(case, decision, principal.label, reason=reason)
    audit.record(
        db,
        action=f"kyb.case_{decision}",
        resource_type="kyb_case",
        resource_id=case.id,
        principal=principal,
        organization_id=case.organization_id,
    )
    db.commit()
    return case


def request_info(db: Session, principal: Principal, case: KybCase, message: str) -> KybCase:
    if case.status not in DECIDABLE:
        raise Conflict("Ce dossier est clos", code="INVALID_STATE")
    case.status, case.status_reason = "action_required", "INFORMATION_REQUESTED"
    _event(case, "information_requested", principal.label, message=message)
    db.commit()
    return case


def allowed_actions(case: KybCase, role: UserRole) -> list[str]:
    actions = []
    if case.status in DECIDABLE and (role in PLATFORM_ROLES or role in (UserRole.ADMIN, UserRole.REVIEWER)):
        actions += ["approve", "reject", "request_info"]
    if case.status in OPEN_STATUSES and role in (UserRole.ADMIN, UserRole.REVIEWER, UserRole.INTEGRATION, *PLATFORM_ROLES):
        actions += ["add_documents", "reanalyze"]
    return actions


# ----------------------------------------------------------------------------- lecture


def summary(case: KybCase) -> dict:
    return {
        "id": case.id,
        "organization_id": case.organization_id,
        "reference": case.reference,
        "company_name": case.company_name,
        "registration_number": case.registration_number,
        "country_code": case.country_code,
        "status": case.status,
        "status_reason": case.status_reason,
        "risk_level": case.risk_level,
        "risk_score": case.risk_score,
        "documents_count": len(case.documents),
        "created_at": case.created_at,
        "updated_at": case.updated_at,
        "decided_at": case.decided_at,
    }


def detail(case: KybCase, role: UserRole) -> dict:
    types = {d.doc_type for d in case.documents}
    return {
        **summary(case),
        "legal_form": case.legal_form,
        "tax_id": case.tax_id,
        "incorporation_date": case.incorporation_date,
        "address": case.address,
        "website": case.website,
        "contact_email": case.contact_email,
        "directors": case.directors or [],
        "ubos": case.ubos or [],
        "checks": case.checks or [],
        "flags": case.flags or [],
        "documents": case.documents,
        "events": list(reversed(case.events or [])),
        "extracted": case.extracted if role != UserRole.VIEWER else None,
        "created_by": case.created_by,
        "decision_reason": case.decision_reason,
        "allowed_actions": allowed_actions(case, role),
        "missing_documents": [t for t in REQUIRED_DOCS if t not in types],
    }


def list_cases(
    db: Session, organization_id: uuid.UUID | None, *, page: int, page_size: int, status: str | None, search: str | None
) -> tuple[list[KybCase], int]:
    query = select(KybCase)
    if organization_id is not None:
        query = query.where(KybCase.organization_id == organization_id)
    if status:
        query = query.where(KybCase.status == status)
    if search:
        like = f"%{search.strip()}%"
        query = query.where(or_(KybCase.company_name.ilike(like), KybCase.registration_number.ilike(like),
                                KybCase.reference.ilike(like)))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(KybCase.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return list(rows), int(total)


def stats(db: Session, organization_id: uuid.UUID | None) -> dict:
    query = select(KybCase.status, func.count()).group_by(KybCase.status)
    if organization_id is not None:
        query = query.where(KybCase.organization_id == organization_id)
    counts = dict(db.execute(query).all())
    return {
        "total": sum(counts.values()),
        **{k: counts.get(k, 0) for k in ("processing", "manual_review", "action_required", "approved", "rejected")},
    }


def document_content(case: KybCase, document_id: uuid.UUID) -> tuple[bytes, KybDocument]:
    document = next((d for d in case.documents if d.id == document_id), None)
    if document is None:
        raise NotFound("Document introuvable", code="DOCUMENT_NOT_FOUND")
    try:
        return get_storage().load(document.storage_key), document
    except StorageError as exc:
        raise NotFound("Fichier indisponible", code="DOCUMENT_UNAVAILABLE") from exc


def max_upload_bytes() -> int:
    return max(get_settings().max_upload_mb, MAX_DOC_MB) * 1024 * 1024
