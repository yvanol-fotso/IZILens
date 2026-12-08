"""Crédits et modules inclus dans chaque forfait."""

TRIAL_CREDITS = 20  # crédits de test offerts à l'inscription (clé sandbox)

COSTS = {"kyc": 1, "liveness": 1, "kyb": 3}

PLANS = [
    {"code": "starter", "credits": 500, "modules": ["kyc", "liveness", "api"]},
    {"code": "business", "credits": 2500, "modules": ["kyc", "liveness", "kyb", "api"]},
    {"code": "enterprise", "credits": 10000, "modules": ["kyc", "liveness", "kyb", "api"]},
]


def get_plan(code: str) -> dict | None:
    return next((p for p in PLANS if p["code"] == code), None)
