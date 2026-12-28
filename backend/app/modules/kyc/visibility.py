from app.common.enums import PLATFORM_ROLES, CaseStatus, CheckType, DocumentSide, UserRole
from app.modules.kyc.models import KycCase
from app.modules.kyc.schemas import (
    AttemptQuota,
    AttemptRead,
    CaseDetail,
    CaseSummary,
    CheckRead,
    DocumentRead,
    ExtractedField,
    FlagRead,
    ScopeRead,
)
from app.modules.kyc.states import UPLOADABLE
from app.shared.i18n import messages as i18n

PERSONAL_DATA_ROLES = frozenset({UserRole.ADMIN, UserRole.REVIEWER, UserRole.INTEGRATION}) | PLATFORM_ROLES
# Les images déposées (pièces, portrait, visage capturé) ne sont relisibles que par Kafintech : jamais par le client.
DOCUMENT_ROLES = PLATFORM_ROLES
REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.REVIEWER}) | PLATFORM_ROLES
LIMITED_KINDS = ("recapture", "data_correction", "technical_retry")


def public_ref(case_id) -> str:
    """Référence d'affichage stable, sans lien avec l'identifiant de base de données."""
    import hashlib

    return "REF-" + hashlib.sha256(f"izilens-ref:{case_id}".encode()).hexdigest()[:6].upper()


def mask(value: str | None) -> str | None:
    """Masque une donnée personnelle pour les rôles en lecture seule."""
    if not value:
        return value
    return value[0] + "*" * min(len(value) - 1, 6)


def attempts_summary(case: KycCase) -> dict[str, AttemptQuota]:
    result = {}
    for kind in LIMITED_KINDS:
        used = sum(1 for a in case.attempts if a.kind == kind)
        result[kind] = AttemptQuota(used=used, max=case.journey.max_attempts.get(kind, 0) + case.attempt_grants.get(kind, 0))
    return result


def latest_checks(case: KycCase) -> dict[str, dict]:
    latest: dict[str, dict] = {}
    for check in case.checks:
        latest[check.check_type] = {"status": check.status, "details": check.details or {}, "required": check.is_required}
    return latest


def scope_of(case: KycCase, lang: str) -> ScopeRead:
    checks = latest_checks(case)
    executed = sorted(t for t, c in checks.items() if c["status"] not in ("not_run", "pending"))
    not_run = sorted(set(case.journey.required_checks) - set(executed))
    return ScopeRead(
        executed_checks=executed, not_run_checks=not_run, disclaimer=i18n.SCOPE_DISCLAIMER[i18n.normalize_lang(lang)]
    )


def summarize(case: KycCase, lang: str | None = None) -> CaseSummary:
    lang = i18n.normalize_lang(lang or case.language)
    return CaseSummary(
        id=case.id,
        ref=public_ref(case.id),
        is_onboarding=bool(case.is_onboarding),
        reference=case.reference,
        country_code=case.country_code,
        document_type=case.document_type,
        language=case.language,
        status=case.status,
        status_label=i18n.status_label(case.status.value, lang),
        status_reason=case.status_reason,
        status_message=i18n.reason_message(case.status_reason, lang),
        risk_level=case.risk_level,
        ocr_confidence=case.ocr_confidence,
        expires_at=case.expires_at,
        created_at=case.created_at,
        processed_at=case.processed_at,
        review_team=case.review_team,
        assigned_to_user_id=case.assigned_to_user_id,
    )


def allowed_actions(case: KycCase, role: UserRole) -> list[str]:
    actions: list[str] = []
    if role in DOCUMENT_ROLES:
        actions.append("view_documents")
    if role in REVIEW_ROLES | {UserRole.INTEGRATION} and case.status in UPLOADABLE:
        actions += ["upload_documents", "update_declared_identity"]
    processed = any(c.check_type == CheckType.OCR_EXTRACTION.value for c in case.checks)
    if role in REVIEW_ROLES | {UserRole.INTEGRATION} and processed and case.status in (
        CaseStatus.IN_PROGRESS,
        CaseStatus.MANUAL_REVIEW,
        CaseStatus.DONE,
    ):
        actions.append("start_liveness")
    if role in REVIEW_ROLES:
        if case.status == CaseStatus.MANUAL_REVIEW and case.is_onboarding:
            actions += ["assign", "decide", "request_action"]
        if case.status == CaseStatus.FAILED:
            actions.append("reprocess")
    if role in PLATFORM_ROLES:
        actions.append("grant_attempts")
    if role == UserRole.SUPER_ADMIN:
        actions.append("transition")
    return actions


def detail(case: KycCase, role: UserRole, lang: str | None = None) -> CaseDetail:
    """Projection d'un dossier selon le rôle : les lecteurs seuls voient des données personnelles masquées."""
    lang = i18n.normalize_lang(lang or case.language)
    full = role in PERSONAL_DATA_ROLES
    extracted = None
    if case.extracted_data:
        extracted = {}
        for name, data in case.extracted_data["fields"].items():
            item = dict(data)
            if not full:
                item["value"], item["normalized"] = mask(item["value"]), mask(item["normalized"])
            extracted[name] = ExtractedField(**item)
    declared = case.declared_identity
    if declared and not full:
        declared = {k: (mask(v) if isinstance(v, str) else v) for k, v in declared.items()}
    flags = [
        FlagRead(
            **{k: v for k, v in f.items() if k in FlagRead.model_fields and k != "message"}, message=i18n.flag_message(f, lang)
        )
        for f in case.flags or []
    ]
    current_attempt = {}
    uploaded = [d for d in case.documents if d.side != DocumentSide.PORTRAIT]  # la photo recadrée est exposée à part
    for document in sorted(uploaded, key=lambda d: next((a.number for a in case.attempts if a.id == d.attempt_id), 0)):
        current_attempt[document.side] = document.id
    documents = [
        DocumentRead.model_validate(d).model_copy(update={"is_current": current_attempt.get(d.side) == d.id})
        for d in uploaded
    ]
    base = summarize(case, lang).model_dump()
    decided_by_name = None
    if case.decided_by_user_id is not None:
        from sqlalchemy.orm import object_session

        from app.modules.users.models import User

        session = object_session(case)
        user = session.get(User, case.decided_by_user_id) if session else None
        decided_by_name = user.full_name if user else None
    return CaseDetail(
        **base,
        decided_by_name=decided_by_name,
        journey_code=case.journey.code,
        failure_kind=case.failure_kind,
        flags=flags,
        declared_identity=declared,
        extracted=extracted,
        extracted_data={k: (v.normalized or v.value) for k, v in extracted.items() if (v.normalized or v.value)}
        if extracted
        else None,
        other_data=_other_data(case, full),
        failure_reason=case.status_reason if case.status.value == "failed" else None,
        checks=[
            CheckRead(
                check_type=c.check_type,
                status=c.status,
                is_required=c.is_required,
                details=c.details or {},
                created_at=c.created_at,
            )
            for c in case.checks
        ],
        attempts=[AttemptRead.model_validate(a) for a in case.attempts],
        attempts_summary=attempts_summary(case),
        documents=documents,
        scope=scope_of(case, lang),
        allowed_actions=allowed_actions(case, role),
        decided_by_user_id=case.decided_by_user_id,
        decided_at=case.decided_at,
        decision_reason=case.decision_reason,
        portrait=_portrait(case, role),
        biometrics_required=any(t in case.journey.required_checks for t in ("liveness", "face_match")),
        liveness=_liveness(case, role),
    )


def _other_data(case: KycCase, full: bool) -> dict | None:
    data = (case.extracted_data or {}).get("other_data")
    if not data or full:
        return data
    return {
        "fields": {k: {**v, "value": mask(v.get("value"))} for k, v in (data.get("fields") or {}).items()},
        "mrz": None,
        "lines": [{**ln, "text": mask(ln.get("text"))} for ln in data.get("lines") or []],
    }


def _portrait(case: KycCase, role: UserRole) -> dict | None:
    from app.modules.biometrics.liveness import service as liveness

    portrait = (case.extracted_data or {}).get("portrait")
    if not portrait:
        return None
    return {
        "status": portrait.get("status"),
        "score": portrait.get("score"),
        "image": liveness.portrait_image(case) if role in DOCUMENT_ROLES and portrait.get("status") == "found" else None,
    }


def _liveness(case: KycCase, role: UserRole) -> dict | None:
    from app.modules.biometrics.liveness import service as liveness

    sessions = getattr(case, "liveness_sessions", None) or []
    if not sessions:
        return None
    return liveness.summarize(sessions[-1], with_images=role in DOCUMENT_ROLES)


def biometric_unsatisfied(case: KycCase) -> list[str]:
    checks = latest_checks(case)
    return [
        t.value
        for t in (CheckType.FACE_MATCH, CheckType.LIVENESS)
        if t.value in case.journey.required_checks and checks.get(t.value, {}).get("status") != "passed"
    ]


def result_json(detail: CaseDetail) -> dict:
    """Sortie JSON stable pour les intégrateurs : valeurs normalisées, sans images ni empreinte biométrique."""
    data = detail.model_dump(mode="json")
    fields = data.get("extracted") or {}
    latest: dict[str, dict] = {}
    for check in data.get("checks") or []:
        latest[check.get("check_type")] = check
    liveness = data.get("liveness") or None
    portrait = data.get("portrait") or None
    return {
        "case_id": data["id"],
        "ref": data.get("ref"),
        "reference": data.get("reference"),
        "status": data.get("status"),
        "status_reason": data.get("status_reason"),
        "risk": {"level": data.get("risk_level"), "score": data.get("risk_score")},
        "document": {
            "country": data.get("country_code"),
            "type": data.get("document_type"),
            "ocr_confidence": data.get("ocr_confidence"),
        },
        "identity": {name: (f.get("normalized") or f.get("value")) for name, f in fields.items()},
        "fields": {
            name: {
                "value": f.get("value"),
                "normalized": f.get("normalized"),
                "confidence": f.get("score"),
                "valid": f.get("valid"),
            }
            for name, f in fields.items()
        },
        "other_data": data.get("other_data"),
        "portrait": {"status": portrait.get("status"), "score": portrait.get("score")} if portrait else None,
        "checks": {name: {"status": c.get("status"), "required": c.get("is_required")} for name, c in latest.items()},
        "flags": [{"code": f.get("code"), "severity": f.get("severity"), "message": f.get("message")} for f in data.get("flags") or []],
        "liveness": {
            "status": liveness.get("status"),
            "source": liveness.get("source"),
            "liveness": liveness.get("liveness_status"),
            "face_match": liveness.get("face_match_status"),
            "similarity": liveness.get("similarity"),
            "threshold": liveness.get("threshold"),
            "completed_at": liveness.get("completed_at"),
        }
        if liveness
        else None,
        "decision": {
            "decided_at": data.get("decided_at"),
            "reason": data.get("decision_reason"),
        }
        if data.get("decided_at")
        else None,
        "created_at": data.get("created_at"),
    }
