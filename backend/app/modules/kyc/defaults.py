from typing import Any

CHECK_TYPES_REQUIRABLE = (
    "document_quality",
    "document_recognition",
    "ocr_extraction",
    "declared_match",
    "face_match",
    "liveness",
)
ATTEMPT_KINDS_LIMITED = ("recapture", "data_correction", "technical_retry")
DECISION_RULE_KEYS = (
    "declared_mismatch",
    "declared_partial",
    "expired_document",
    "underage",
    "duplicate_image",
    "duplicate_identity",
    "low_confidence",
    "biometric_failure",
)
DECISION_RULE_VALUES = ("manual_review", "not_verified")
THRESHOLD_KEYS = ("ocr_review", "name_match", "name_partial")
BILLING_KEYS = ("case_created", "attempts", "manual_review", "extra_checks")

# Valeurs provisoires : à valider par Kafintech (parameters_validated reste faux tant que ce n'est pas fait).
DEFAULT_JOURNEY: dict[str, Any] = {
    "code": "standard",
    "name": "Parcours KYC standard",
    "is_default": True,
    # L'identité déclarée est facultative : si elle est fournie, elle est comparée (declared_match), sinon
    # l'analyste compare lui-même les données lues avec ses propres informations.
    "required_checks": ["document_quality", "document_recognition", "ocr_extraction"],
    "max_attempts": {"recapture": 3, "data_correction": 2, "technical_retry": 3},
    "expiry_hours": 72,
    "auto_decision_enabled": False,
    "review_team": "either",
    "thresholds": {"ocr_review": 0.90, "name_match": 0.90, "name_partial": 0.75},
    "decision_rules": {
        "declared_mismatch": "manual_review",
        "declared_partial": "manual_review",
        "expired_document": "manual_review",
        "underage": "not_verified",
        "duplicate_image": "manual_review",
        "duplicate_identity": "manual_review",
        "low_confidence": "manual_review",
        "biometric_failure": "manual_review",
    },
    "billing": {"case_created": True, "attempts": False, "manual_review": False, "extra_checks": False},
    "parameters_validated": False,
}

# Parcours plateforme « document + visage » : après la lecture du document, le dossier attend le liveness
# (lien envoyé à la personne) puis la comparaison entre son visage et la photo du document.
LIVENESS_JOURNEY: dict[str, Any] = {
    **DEFAULT_JOURNEY,
    "code": "kyc_liveness",
    "name": "KYC document + liveness et comparaison faciale",
    "is_default": False,
    "required_checks": ["document_quality", "document_recognition", "ocr_extraction", "liveness", "face_match"],
    "expiry_hours": 72,
}
PLATFORM_JOURNEYS: tuple[dict[str, Any], ...] = (DEFAULT_JOURNEY, LIVENESS_JOURNEY)

# Pays prioritaires (voir PRIORITY_COUNTRIES) : carte nationale d'identité, passeport et titre de séjour (3 documents par pays).
# Seule la CNI du Cameroun dispose d'une extraction OCR dédiée ; pour les autres documents, l'image est enregistrée,
# la reconnaissance automatique échoue et le dossier passe en revue manuelle (le client compare les images).
_COUNTRIES = {
    "CA": ("Canada", "Canada", "Carte d'identité", "ID card"),
    "CM": ("Cameroun", "Cameroon", "Carte nationale d'identité", "National identity card"),
    "CI": ("Côte d'Ivoire", "Côte d'Ivoire", "Carte nationale d'identité", "National identity card"),
    "SN": ("Sénégal", "Senegal", "Carte nationale d'identité", "National identity card"),
    "BJ": ("Bénin", "Benin", "Carte nationale d'identité", "National identity card"),
    "TG": ("Togo", "Togo", "Carte nationale d'identité", "National identity card"),
    "GA": ("Gabon", "Gabon", "Carte nationale d'identité", "National identity card"),
    "CD": ("RD Congo", "DR Congo", "Carte d'électeur / d'identité", "ID / voter card"),
    "NG": ("Nigeria", "Nigeria", "Carte nationale d'identité (NIN)", "National ID (NIN)"),
    "GH": ("Ghana", "Ghana", "Ghana Card", "Ghana Card"),
    "CG": ("Congo", "Congo", "Carte nationale d'identité", "National identity card"),
    "BF": ("Burkina Faso", "Burkina Faso", "Carte nationale d'identité", "National identity card"),
}


def _coverage() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for code, (fr, en, id_fr, id_en) in _COUNTRIES.items():
        rows.append(
            {
                "country_code": code,
                "document_type": "cni_cm" if code == "CM" else f"id_{code.lower()}",
                "label_fr": f"{id_fr} ({fr})",
                "label_en": f"{id_en} ({en})",
                "sides_required": ["front"],
                "status": "supported",
                "notes": "Lecture OCR dédiée." if code == "CM" else "Revue manuelle : pas d'extraction OCR dédiée à ce document.",
            }
        )
        rows.append(
            {
                "country_code": code,
                "document_type": f"passport_{code.lower()}",
                "label_fr": f"Passeport ({fr})",
                "label_en": f"Passport ({en})",
                "sides_required": ["front"],
                "status": "supported",
                "notes": "Revue manuelle : page d'identité à comparer au visage.",
            }
        )
        rows.append(
            {
                "country_code": code,
                "document_type": f"residence_{code.lower()}",
                "label_fr": f"Titre de séjour ({fr})",
                "label_en": f"Residence permit ({en})",
                "sides_required": ["front"],
                "status": "supported",
                "notes": "Revue manuelle : carte de séjour à comparer au visage.",
            }
        )
    return rows


DEFAULT_COVERAGE: list[dict[str, Any]] = _coverage()
