"""Catalogue des forfaits et coût des vérifications, en crédits.

Un seul endroit à modifier : les prix ci-dessous sont des valeurs indicatives à valider commercialement.
Aucune passerelle de paiement n'est branchée : la souscription active le forfait immédiatement.
"""

TRIAL_CREDITS = 20  # crédits de test offerts à l'inscription (clé sandbox)

COSTS = {"kyc": 1, "liveness": 1, "kyb": 3}

PLANS = [
    {
        "code": "kyc",
        "name": "KYC",
        "description": "Vérification d'identité (pièce recto/verso). Liveness en option, au crédit.",
        "credits": 500,
        "modules": ["kyc", "liveness", "api"],
        "price": 25000,
        "currency": "XOF",
    },
    {
        "code": "growth",
        "name": "Croissance",
        "description": "KYC + liveness pour un volume régulier.",
        "credits": 2500,
        "modules": ["kyc", "liveness", "api"],
        "price": 100000,
        "currency": "XOF",
    },
    {
        "code": "business",
        "name": "Entreprise",
        "description": "KYC, liveness et KYB (vérification d'entreprises).",
        "credits": 10000,
        "modules": ["kyc", "liveness", "kyb", "api"],
        "price": 350000,
        "currency": "XOF",
    },
]


def get_plan(code: str) -> dict | None:
    return next((p for p in PLANS if p["code"] == code), None)
