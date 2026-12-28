"""Liveness actif (tête de face, puis vers la gauche et la droite dans un ordre aléatoire) et comparaison faciale.

Déroulé :
1. l'analyste (ou l'API) génère un lien pour un dossier dont le document a été lu ;
2. la personne ouvre le lien (ordinateur ou téléphone), suit les consignes, les captures sont envoyées ;
3. chaque capture doit contenir un seul visage ; l'orientation de la tête doit suivre l'ordre demandé ;
4. le visage de face est comparé à la photo extraite du document (similarité SFace, seuils configurables) ;
5. les résultats deviennent des contrôles du dossier (`liveness`, `face_match`) et le dossier est réévalué.

Limite assumée : ce liveness « à défi » écarte une photo imprimée ou un écran figé, mais n'est pas certifié
(ISO 30107-3 / iBeta). Un fournisseur certifié peut le remplacer sans changer le reste du dossier.
"""

import base64
import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import urlsplit

import numpy as np
from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.kyc.visibility import public_ref
from app.common.enums import CaseStatus, CheckStatus, CheckType, DocumentSide
from app.core.config import get_settings
from app.core.exceptions import Conflict, NotFound, Unauthorized, ValidationFailed
from app.core.principal import Principal
from app.core.security import keyed_digest
from app.core.time import as_utc, utcnow
from app.modules.audit import service as audit
from app.modules.biometrics.liveness.models import LivenessSession
from app.modules.kyc import service as kyc
from app.modules.kyc.analysis import CheckResult
from app.modules.kyc.models import KycCase
from app.shared.image_processing import faces
from app.shared.storage.base import StorageError
from app.shared.storage.local import get_storage
from app.shared.validation.files import normalize_image, read_upload

logger = logging.getLogger("app.liveness")
TOKEN_PREFIX = "izl_"
STARTABLE = (CaseStatus.IN_PROGRESS, CaseStatus.MANUAL_REVIEW)
MIN_FRAME_LONG_SIDE = 480
MIN_FRAME_SHORT_SIDE = 360
MIN_FACE_PX = 70
CENTER_TOLERANCE = 0.18  # visage « de face » : nez proche du milieu des yeux
CONSISTENCY_FLOOR = 0.22  # même personne entre la capture de face et les captures de profil (angle → score plus bas)

MESSAGES = {
    "passed": {"fr": "Vérification terminée. Merci !", "en": "Verification complete. Thank you!"},
    "review": {
        "fr": "Vérification terminée. Votre dossier sera examiné par notre équipe.",
        "en": "Verification complete. Your file will be reviewed by our team.",
    },
    "failed": {
        "fr": "La vérification n'a pas pu être validée. L'organisation qui vous l'a demandée vous recontactera.",
        "en": "The verification could not be validated. The organization that requested it will contact you.",
    },
    "NO_FACE": {"fr": "Aucun visage détecté. Placez votre visage dans le cadre, bien éclairé.", "en": "No face detected. Place your face in the frame, in good light."},
    "MULTIPLE_FACES": {"fr": "Plusieurs visages détectés. Vous devez être seul(e) devant la caméra.", "en": "Several faces detected. You must be alone in front of the camera."},
    "FACE_TOO_SMALL": {"fr": "Visage trop loin : rapprochez-vous de la caméra.", "en": "Face too far: move closer to the camera."},
    "NOT_FRONTAL": {"fr": "Regardez bien la caméra de face lors de la première étape.", "en": "Look straight at the camera during the first step."},
    "TURN_NOT_DETECTED": {"fr": "Rotation de la tête non détectée : tournez franchement la tête du côté demandé.", "en": "Head turn not detected: clearly turn your head to the requested side."},
    "DIFFERENT_PERSON": {"fr": "Les captures ne semblent pas montrer la même personne.", "en": "The captures do not seem to show the same person."},
    "INVALID_FRAME": {"fr": "Image illisible. Réessayez.", "en": "Unreadable image. Please try again."},
}


def _msg(code: str, lang: str) -> str:
    entry = MESSAGES.get(code) or MESSAGES["failed"]
    return entry.get(lang, entry["fr"])


# ----------------------------------------------------------------------------- création du lien


def _new_token() -> tuple[str, str]:
    token = TOKEN_PREFIX + secrets.token_urlsafe(32)
    return token, keyed_digest(token)


def _origin(url: str) -> str | None:
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    return f"{parts.scheme}://{parts.netloc}".lower()


def resolve_base_url(candidate: str | None) -> str:
    """Adresse de la page de capture à mettre dans le lien et le QR code.

    Le dashboard envoie l'adresse sous laquelle il est réellement ouvert (IP du réseau local, tunnel, domaine) :
    le téléphone peut alors ouvrir le lien, ce qui est impossible avec « localhost ». Pour éviter qu'un appelant
    fabrique des liens vers un site tiers, l'adresse n'est acceptée en production que si son origine est déclarée
    (FRONTEND_URL, CORS_ORIGINS ou LIVENESS_BASE_URL). Sinon on garde LIVENESS_BASE_URL.
    """
    settings = get_settings()
    default = settings.liveness_base_url.rstrip("/")
    if not candidate:
        return default
    origin = _origin(candidate)
    if origin is None:
        return default
    allowed = {o for o in (_origin(u) for u in [settings.frontend_url, default, *settings.cors_origins]) if o}
    if origin in allowed or not settings.is_production:
        path = urlsplit(candidate.strip()).path.rstrip("/") or "/liveness"
        return f"{origin}{path}"
    logger.warning("base_url de liveness refusée (origine non déclarée) : %s", origin)
    return default


def liveness_url(token: str, base_url: str | None = None) -> str:
    return f"{(base_url or get_settings().liveness_base_url).rstrip('/')}/{token}"


def qr_svg(url: str) -> str | None:
    try:
        import segno
    except ImportError:
        return None
    return segno.make(url, error="m").svg_inline(scale=5, dark="#071b35", light="#ffffff", border=2)


def _challenge() -> list[str]:
    turns = ["left", "right"]
    secrets.SystemRandom().shuffle(turns)
    return ["center", *turns]


def _expire_if_due(session: LivenessSession) -> bool:
    if session.status == "pending" and as_utc(session.expires_at) <= utcnow():
        session.status = "expired"
        return True
    return False


def start_session(
    db: Session,
    principal: Principal,
    case: KycCase,
    *,
    email: str | None = None,
    language: str | None = None,
    base_url: str | None = None,
) -> tuple[LivenessSession, str]:
    if case.status == CaseStatus.PROCESSING:
        raise Conflict("The document is still being analyzed, try again in a few seconds", code="CASE_PROCESSING")
    if case.status not in STARTABLE:
        raise Conflict("Liveness is not possible in this status", code="INVALID_STATE")
    from app.modules.credits import service as credits

    credits.consume(db, principal, "liveness", case=case)
    settings = get_settings()
    for previous in getattr(case, "liveness_sessions", []):
        if previous.status == "pending":
            previous.status = "cancelled"
    token, token_hash = _new_token()
    session = LivenessSession(
        case_id=case.id,
        organization_id=case.organization_id,
        token_hash=token_hash,
        status="pending",
        challenge=_challenge(),
        expires_at=utcnow() + timedelta(minutes=settings.liveness_session_minutes),
        submissions=0,
        max_submissions=settings.liveness_max_submissions,
        created_by=principal.label,
        sent_by_email=False,
        frame_keys=[],
    )
    db.add(session)
    db.flush()
    lang = language or case.language
    if email and settings.liveness_email_enabled:
        from app.modules.notifications import service as notifications

        notifications.queue_email(
            db,
            to=email,
            template="liveness_link",
            locale=lang,
            params={"url": liveness_url(token, base_url), "minutes": settings.liveness_session_minutes},
            related_id=case.id,
        )
        session.sent_by_email = True
    kyc.record_event(
        db,
        case,
        "liveness_link_created",
        actor=kyc.Actor.of(principal),
        details={"session_id": str(session.id), "by_email": session.sent_by_email},
    )
    audit.record(
        db,
        action="kyc.liveness.link_created",
        resource_type="kyc_case",
        resource_id=case.id,
        principal=principal,
        organization_id=case.organization_id,
        details={"session_id": str(session.id), "by_email": session.sent_by_email},
    )
    db.commit()
    return session, token


# ----------------------------------------------------------------------------- accès public par jeton


def session_from_token(db: Session, token: str | None) -> LivenessSession:
    if not token or not token.startswith(TOKEN_PREFIX):
        raise Unauthorized("Lien invalide", code="INVALID_LIVENESS_SESSION")
    session = db.scalar(select(LivenessSession).where(LivenessSession.token_hash == keyed_digest(token)))
    if session is None:
        raise Unauthorized("Lien invalide", code="INVALID_LIVENESS_SESSION")
    if _expire_if_due(session):
        db.commit()
    return session


# ----------------------------------------------------------------------------- analyse des captures


@dataclass
class FrameAnalysis:
    step: str
    faces: int
    yaw: float | None = None
    face_width: float | None = None
    ok: bool = False
    reason: str | None = None


@dataclass
class Evaluation:
    liveness: CheckStatus
    liveness_reason: str | None
    face_match: CheckStatus
    face_match_reason: str | None
    similarity: float | None
    consistency: float | None
    frames: list[FrameAnalysis]
    selfie: bytes | None


def _portrait_embedding(case: KycCase) -> np.ndarray | None:
    portrait = (case.extracted_data or {}).get("portrait") or {}
    vector = portrait.get("embedding")
    if not vector:
        return None
    return np.asarray(vector, dtype=np.float32).reshape(1, -1)


def evaluate_frames(case: KycCase, challenge: list[str], frames: list[bytes]) -> Evaluation:
    settings = get_settings()
    engine = faces.get_face_engine()
    turn = settings.liveness_turn_ratio
    analyses: list[FrameAnalysis] = []
    decoded: list[tuple[np.ndarray, faces.Face | None]] = []
    for step, data in zip(challenge, frames, strict=True):
        image = faces.decode(data)
        found = engine.detect(image)
        analysis = FrameAnalysis(step=step, faces=len(found))
        face = None
        if not found:
            analysis.reason = "NO_FACE"
        elif len(found) > 1 and found[1].area > found[0].area * 0.25:  # second visage net : pas un reflet ou un fond flou
            analysis.reason = "MULTIPLE_FACES"
        else:
            face = found[0]
            analysis.faces = 1
            analysis.yaw = round(face.yaw_ratio, 3)
            analysis.face_width = round(face.box[2], 1)
            if face.box[2] < MIN_FACE_PX:
                analysis.reason = "FACE_TOO_SMALL"
        analyses.append(analysis)
        decoded.append((image, face))

    # Les rotations sont mesurées par rapport à la capture de face de la même personne (morphologie, caméra).
    center_yaw = next((a.yaw for a in analyses if a.step == "center" and a.yaw is not None), None)
    for analysis in analyses:
        if analysis.reason or analysis.yaw is None:
            continue
        if analysis.step == "center":
            if abs(analysis.yaw) > CENTER_TOLERANCE:
                analysis.reason = "NOT_FRONTAL"
        elif center_yaw is None:
            analysis.reason = "NOT_FRONTAL"
        elif analysis.step == "left" and analysis.yaw - center_yaw < turn:
            analysis.reason = "TURN_NOT_DETECTED"
        elif analysis.step == "right" and center_yaw - analysis.yaw < turn:
            analysis.reason = "TURN_NOT_DETECTED"
        analysis.ok = analysis.reason is None

    center_index = challenge.index("center")
    center_image, center_face = decoded[center_index]
    center_vector = engine.embedding(center_image, center_face) if center_face is not None else None
    selfie = faces.encode_jpeg(faces.crop_face(center_image, center_face)) if center_face is not None else None

    consistency = None
    if center_vector is not None:
        scores = [
            engine.similarity(center_vector, engine.embedding(image, face))
            for index, (image, face) in enumerate(decoded)
            if index != center_index and face is not None
        ]
        consistency = round(min(scores), 4) if scores else None

    failed = next((a for a in analyses if not a.ok), None)
    if failed is not None:
        liveness, liveness_reason = CheckStatus.FAILED, failed.reason
    elif consistency is not None and consistency < CONSISTENCY_FLOOR:
        liveness, liveness_reason = CheckStatus.INCONCLUSIVE, "DIFFERENT_PERSON"
    else:
        liveness, liveness_reason = CheckStatus.PASSED, None

    similarity = None
    reference = _portrait_embedding(case)
    if reference is None:
        face_match, face_match_reason = CheckStatus.INCONCLUSIVE, "NO_DOCUMENT_FACE"
    elif center_vector is None:
        face_match, face_match_reason = CheckStatus.INCONCLUSIVE, "NO_SELFIE_FACE"
    else:
        similarity = round(engine.similarity(center_vector, reference), 4)
        threshold, margin = settings.face_match_threshold, settings.face_match_review_margin
        if similarity >= threshold:
            face_match, face_match_reason = CheckStatus.PASSED, None
        elif similarity >= threshold - margin:
            face_match, face_match_reason = CheckStatus.INCONCLUSIVE, "SIMILARITY_UNCERTAIN"
        else:
            face_match, face_match_reason = CheckStatus.FAILED, "FACES_DIFFER"
    return Evaluation(liveness, liveness_reason, face_match, face_match_reason, similarity, consistency, analyses, selfie)


# ----------------------------------------------------------------------------- soumission


def _read_frames(uploads: list[UploadFile], expected: int) -> list[bytes]:
    if len(uploads) != expected:
        raise ValidationFailed(f"{expected} captures attendues", code="FRAME_COUNT_INVALID")
    max_bytes = get_settings().max_upload_mb * 1024 * 1024
    return [
        normalize_image(
            read_upload(upload, max_bytes), min_long_side=MIN_FRAME_LONG_SIDE, min_short_side=MIN_FRAME_SHORT_SIDE
        ).data
        for upload in uploads
    ]


def submit(db: Session, session: LivenessSession, uploads: list[UploadFile]) -> dict:
    case = kyc.scoped_case_by_id(db, session.case_id)
    lang = case.language if case.language in ("fr", "en") else "fr"
    if session.status != "pending":
        raise Conflict("This link is no longer active", code="LIVENESS_SESSION_CLOSED")
    if session.submissions >= session.max_submissions:
        raise Conflict("Nombre maximal d'essais atteint", code="ATTEMPTS_EXHAUSTED")
    if case.status not in kyc.BIOMETRIC_OPEN_STATUSES:
        session.status = "cancelled"
        db.commit()
        raise Conflict("The case no longer expects a face check", code="INVALID_STATE")

    frames = _read_frames(uploads, len(session.challenge))
    session.submissions += 1
    try:
        evaluation = evaluate_frames(case, session.challenge, frames)
    except faces.FaceEngineUnavailable:
        session.submissions -= 1
        db.commit()
        logger.error("Moteur facial indisponible pendant un liveness")
        raise
    except ValueError as exc:
        db.commit()
        raise ValidationFailed(_msg("INVALID_FRAME", lang), code="INVALID_FRAME") from exc

    remaining = session.max_submissions - session.submissions
    retryable = evaluation.liveness == CheckStatus.FAILED and remaining > 0
    frame_details = [a.__dict__ for a in evaluation.frames]
    if retryable:
        session.result = {"last_reason": evaluation.liveness_reason, "frames": frame_details}
        db.commit()
        return {
            "status": "retry",
            "final": False,
            "reason": evaluation.liveness_reason,
            "message": _msg(evaluation.liveness_reason or "failed", lang),
            "submissions_left": remaining,
            "details": {"frames": frame_details},
        }

    _finalize(db, case, session, evaluation, frames, frame_details)
    final_message = {"passed": "passed", "failed": "failed"}.get(session.status, "review")
    return {
        "status": session.status,
        "final": True,
        "reason": evaluation.liveness_reason or evaluation.face_match_reason,
        "message": _msg(final_message, lang),
        "submissions_left": remaining,
        "details": {},
    }


def _finalize(
    db: Session,
    case: KycCase,
    session: LivenessSession,
    evaluation: Evaluation,
    frames: list[bytes],
    frame_details: list[dict],
    *,
    source: str = "link",
    extra: dict | None = None,
) -> None:
    """Enregistre captures, résultat de session et contrôles `liveness` / `face_match` du dossier."""
    storage = get_storage()
    saved: list[str] = []
    try:
        for data in frames:
            saved.append(storage.save(organization_id=case.organization_id, case_id=case.id, data=data))
        if evaluation.selfie is not None:
            session.selfie_key = storage.save(organization_id=case.organization_id, case_id=case.id, data=evaluation.selfie)
            saved.append(session.selfie_key)
        session.frame_keys = saved[: len(frames)]
        settings = get_settings()
        session.result = {
            "liveness": evaluation.liveness.value,
            "liveness_reason": evaluation.liveness_reason,
            "face_match": evaluation.face_match.value,
            "face_match_reason": evaluation.face_match_reason,
            "similarity": evaluation.similarity,
            "threshold": settings.face_match_threshold,
            "consistency": evaluation.consistency,
            "frames": frame_details,
            "source": source,
            **(extra or {}),
        }
        session.completed_at = utcnow()
        if evaluation.liveness == CheckStatus.PASSED and evaluation.face_match == CheckStatus.PASSED:
            session.status = "passed"
        elif evaluation.liveness == CheckStatus.FAILED or evaluation.face_match == CheckStatus.FAILED:
            session.status = "failed"
        else:
            session.status = "review"
        common = {"session_id": str(session.id), "engine": faces.ENGINE, "source": source}
        results = [
            CheckResult(
                CheckType.LIVENESS,
                evaluation.liveness,
                {
                    **common,
                    "reason": evaluation.liveness_reason,
                    "challenge": session.challenge,
                    "consistency": evaluation.consistency,
                    "frames": frame_details,
                    "submissions": session.submissions,
                },
            ),
            CheckResult(
                CheckType.FACE_MATCH,
                evaluation.face_match,
                {
                    **common,
                    "reason": evaluation.face_match_reason,
                    "similarity": evaluation.similarity,
                    "threshold": settings.face_match_threshold,
                    "review_margin": settings.face_match_review_margin,
                },
            ),
        ]
        kyc.record_biometric_results(db, case, kyc.PERSON, results, engine=faces.ENGINE, version=faces.ENGINE_VERSION)
        audit.record(
            db,
            action="kyc.liveness.completed",
            resource_type="kyc_case",
            resource_id=case.id,
            organization_id=case.organization_id,
            details={"session_id": str(session.id), "status": session.status},
        )
        db.commit()
    except Exception:
        db.rollback()
        kyc.discard_files(saved)
        raise


# ----------------------------------------------------------------------------- liveness par vidéo (upload)

VIDEO_SIGNATURES = (
    (4, b"ftyp", ".mp4"),  # MP4 / MOV / 3GP
    (0, b"\x1a\x45\xdf\xa3", ".webm"),  # WebM / MKV
    (0, b"RIFF", ".avi"),
)
MAX_VIDEO_MB = 80
VIDEO_SAMPLES = 36
MAX_FRAME_SIDE = 960


def _video_suffix(data: bytes) -> str:
    for offset, signature, suffix in VIDEO_SIGNATURES:
        if data[offset : offset + len(signature)] == signature:
            return suffix
    raise ValidationFailed("Unsupported video format (MP4, MOV, WebM or AVI)", code="UNSUPPORTED_VIDEO_FORMAT")


def _sample_video(data: bytes) -> list[np.ndarray]:
    """Extrait jusqu'à VIDEO_SAMPLES images réparties sur toute la durée (orientation du téléphone respectée)."""
    import os
    import tempfile

    import cv2

    suffix = _video_suffix(data)
    handle, path = tempfile.mkstemp(suffix=suffix)  # Windows : fichier fermé avant lecture par OpenCV
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        capture = cv2.VideoCapture(path)
        if not capture.isOpened():
            raise ValidationFailed("Unreadable video", code="INVALID_VIDEO")
        total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        images: list[np.ndarray] = []
        if total > 0:
            for index in sorted({int(i * (total - 1) / max(VIDEO_SAMPLES - 1, 1)) for i in range(VIDEO_SAMPLES)}):
                capture.set(cv2.CAP_PROP_POS_FRAMES, index)
                ok, frame = capture.read()
                if ok and frame is not None:
                    images.append(frame)
        if len(images) < 3:  # conteneur sans index fiable (WebM de navigateur) : lecture séquentielle
            capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
            frames = []
            while len(frames) < 900:
                ok, frame = capture.read()
                if not ok:
                    break
                frames.append(frame)
            step = max(1, len(frames) // VIDEO_SAMPLES)
            images = frames[::step][:VIDEO_SAMPLES]
        capture.release()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    resized = []
    for image in images:
        height, width = image.shape[:2]
        scale = min(1.0, MAX_FRAME_SIDE / max(height, width))
        resized.append(cv2.resize(image, (round(width * scale), round(height * scale))) if scale < 1 else image)
    return resized


def _best_poses(images: list[np.ndarray]) -> tuple[list[bytes], dict]:
    """Choisit dans la vidéo l'image la plus de face et les deux rotations les plus marquées (gauche, droite)."""
    import cv2

    engine = faces.get_face_engine()
    candidates: list[tuple[float, np.ndarray]] = []
    multiple = 0
    for rotation in (None, cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE):
        for image in images:
            frame = image if rotation is None else cv2.rotate(image, rotation)
            found = engine.detect(frame)
            if not found:
                continue
            if len(found) > 1 and found[1].area > found[0].area * 0.25:
                multiple += 1
                continue
            if found[0].box[2] >= MIN_FACE_PX:
                candidates.append((found[0].yaw_ratio, frame))
        if candidates:
            break
    stats = {"sampled": len(images), "with_face": len(candidates), "multiple_faces": multiple}
    if not candidates:
        reason = "MULTIPLE_FACES" if multiple else "NO_FACE"
        raise ValidationFailed(_msg(reason, "fr"), code=reason)
    center = min(candidates, key=lambda c: abs(c[0]))
    left = max(candidates, key=lambda c: c[0])
    right = min(candidates, key=lambda c: c[0])
    yaws = [round(c[0], 3) for c in candidates]
    stats.update({"yaw_min": min(yaws), "yaw_max": max(yaws), "yaw_span": round(max(yaws) - min(yaws), 3)})
    return [faces.encode_jpeg(center[1]), faces.encode_jpeg(left[1]), faces.encode_jpeg(right[1])], stats


def analyze_videos(db: Session, principal: Principal, case: KycCase, uploads: list[UploadFile]) -> LivenessSession:
    """Liveness sans lien : l'opérateur dépose 1 ou 2 vidéos où la personne regarde la caméra puis tourne la tête.

    Mêmes contrôles que le parcours par lien : un seul visage, rotation gauche ET droite, même personne,
    puis comparaison du visage de face avec la photo du document.
    """
    if case.status == CaseStatus.PROCESSING:
        raise Conflict("The document is still being analyzed, try again in a few seconds", code="CASE_PROCESSING")
    if case.status not in STARTABLE:
        raise Conflict("Liveness is not possible in this status", code="INVALID_STATE")
    uploads = [u for u in uploads if u is not None and u.filename]
    if not uploads:
        raise ValidationFailed("Add at least one video", code="VIDEO_REQUIRED")
    from app.modules.credits import service as credits

    credits.consume(db, principal, "liveness", case=case)
    images: list[np.ndarray] = []
    for upload in uploads[:2]:
        images += _sample_video(read_upload(upload, MAX_VIDEO_MB * 1024 * 1024))
    if not images:
        raise ValidationFailed("No usable frame in the video", code="INVALID_VIDEO")
    frames, stats = _best_poses(images)
    challenge = ["center", "left", "right"]
    evaluation = evaluate_frames(case, challenge, frames)

    for previous in getattr(case, "liveness_sessions", []):
        if previous.status == "pending":
            previous.status = "cancelled"
    _, token_hash = _new_token()  # aucune URL publique : jeton jamais communiqué
    session = LivenessSession(
        case_id=case.id,
        organization_id=case.organization_id,
        token_hash=token_hash,
        status="pending",
        challenge=challenge,
        expires_at=utcnow(),
        submissions=1,
        max_submissions=1,
        created_by=principal.label[:80],
        sent_by_email=False,
        frame_keys=[],
    )
    db.add(session)
    db.flush()
    kyc.record_event(
        db, case, "liveness_video_uploaded", actor=kyc.Actor.of(principal), details={"session_id": str(session.id), "videos": len(uploads)}
    )
    _finalize(db, case, session, evaluation, frames, [a.__dict__ for a in evaluation.frames], source="video", extra={"video": stats})
    return session


# ----------------------------------------------------------------------------- lecture côté tableau de bord


def _data_url(key: str | None) -> str | None:
    if not key:
        return None
    try:
        return "data:image/jpeg;base64," + base64.b64encode(get_storage().load(key)).decode()
    except StorageError:
        return None


def summarize(session: LivenessSession, *, with_images: bool) -> dict:
    result = session.result or {}
    _expire_if_due(session)
    return {
        "id": session.id,
        "status": session.status,
        "challenge": session.challenge,
        "created_at": session.created_at,
        "expires_at": session.expires_at,
        "completed_at": session.completed_at,
        "submissions": session.submissions,
        "max_submissions": session.max_submissions,
        "sent_by_email": session.sent_by_email,
        "liveness_status": result.get("liveness"),
        "face_match_status": result.get("face_match"),
        "similarity": result.get("similarity"),
        "threshold": result.get("threshold"),
        "reason": result.get("liveness_reason") or result.get("face_match_reason") or result.get("last_reason"),
        "selfie_image": _data_url(session.selfie_key) if with_images else None,
        "source": result.get("source", "link"),
    }


def portrait_image(case: KycCase) -> str | None:
    portrait = (case.extracted_data or {}).get("portrait") or {}
    document_id = portrait.get("document_id")
    document = next(
        (d for d in case.documents if d.side == DocumentSide.PORTRAIT and str(d.id) == document_id),
        None,
    )
    return _data_url(document.storage_key) if document else None


def get_session_for_case(db: Session, case: KycCase, session_id: uuid.UUID) -> LivenessSession:
    session = db.get(LivenessSession, session_id)
    if session is None or session.case_id != case.id:
        raise NotFound("Session not found", code="LIVENESS_SESSION_NOT_FOUND")
    return session


# ----------------------------------------------------------------------------- listes (pages Liveness / Biométrie)

FINAL_RESULTS = {"passed": "approved", "failed": "rejected", "review": "manual_review"}


def list_item(session: LivenessSession) -> dict:
    result = session.result or {}
    _expire_if_due(session)
    case = session.case
    return {
        "id": session.id,
        "case_id": session.case_id,
        "case_reference": case.reference if case else None,
        "case_ref": public_ref(case.id) if case else None,
        "case_status": getattr(case.status, "value", str(case.status)) if case else "",
        "status": session.status,
        "created_at": session.created_at,
        "expires_at": session.expires_at,
        "completed_at": session.completed_at,
        "submissions": session.submissions,
        "max_submissions": session.max_submissions,
        "sent_by_email": session.sent_by_email,
        "created_by": session.created_by,
        "liveness_result": result.get("liveness"),
        "match_result": result.get("face_match"),
        "match_score": result.get("similarity"),
        "threshold": result.get("threshold"),
        "final_result": FINAL_RESULTS.get(session.status, session.status),
        "failure_reason": result.get("liveness_reason") or result.get("face_match_reason") or result.get("last_reason"),
        "engine": faces.ENGINE if result else None,
        "source": result.get("source", "link"),
    }


def list_sessions(
    db: Session,
    organization_id: uuid.UUID | None,
    *,
    page: int,
    page_size: int,
    status: str | None = None,
    search: str | None = None,
    completed_only: bool = False,
) -> tuple[list[LivenessSession], int]:
    query = select(LivenessSession)
    if organization_id is not None:
        onboarding = select(KycCase.id).where(KycCase.is_onboarding.is_(True))
        query = query.where(LivenessSession.organization_id == organization_id, LivenessSession.case_id.not_in(onboarding))
    if status:
        query = query.where(LivenessSession.status == status)
    if completed_only:
        query = query.where(LivenessSession.status.in_(("passed", "failed", "review")))
    if search:
        query = query.join(KycCase, KycCase.id == LivenessSession.case_id).where(KycCase.reference.ilike(f"%{search}%"))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(
        query.order_by(LivenessSession.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    # Expire à l'affichage les liens dépassés (persisté au prochain commit).
    if any(_expire_if_due(s) for s in rows):
        db.commit()
    return list(rows), int(total)


def stats(db: Session, organization_id: uuid.UUID | None) -> dict:
    query = select(LivenessSession.status, func.count()).group_by(LivenessSession.status)
    if organization_id is not None:
        onboarding = select(KycCase.id).where(KycCase.is_onboarding.is_(True))
        query = query.where(LivenessSession.organization_id == organization_id, LivenessSession.case_id.not_in(onboarding))
    counts = {status: count for status, count in db.execute(query)}
    settings = get_settings()
    try:
        ready = faces.get_face_engine().models_ready()
    except Exception:  # noqa: BLE001
        ready = False
    return {
        "total": sum(counts.values()),
        "pending": counts.get("pending", 0),
        "passed": counts.get("passed", 0),
        "review": counts.get("review", 0),
        "failed": counts.get("failed", 0),
        "expired": counts.get("expired", 0) + counts.get("cancelled", 0),
        "threshold": settings.face_match_threshold,
        "review_margin": settings.face_match_review_margin,
        "engine": faces.ENGINE,
        "models_ready": ready,
    }
