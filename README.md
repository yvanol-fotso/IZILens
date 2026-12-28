# IZI LENS

Vérification d'identité (KYC / KYB). Backend Python/FastAPI, frontend SvelteKit.

## Structure

- `backend/` : API, OCR, liveness, comparaison faciale.
- `dashboard/` : site vitrine, espace client et back-office Kafintech.
- `infrastructure/` : déploiement.
- `tests/` : tests backend.
- `docs/` : documentation.

## Comptes

- **Client** : un utilisateur = un compte. Il teste avec ses crédits et reçoit les résultats, sans rien valider.
- **Kafintech** (super admin, conformité) : valide l'identité des clients depuis le back-office.

## Go live

1. Le client dépose sa pièce d'identité.
2. Il réussit le liveness.
3. Kafintech valide son dossier.
4. Il choisit un forfait et obtient sa clé Live.

## Démarrage

Voir `backend/README.md` et `dashboard/README.md`.
