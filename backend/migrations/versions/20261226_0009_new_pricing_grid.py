"""Publie la nouvelle grille tarifaire si la base contient encore la grille d'origine.

Sans ligne dans pricing_versions, rien à faire : le code sert déjà la nouvelle grille.
Une grille modifiée depuis le back-office (Starter différent de 99 CAD) n'est pas touchée.

Revision ID: 0009_new_pricing_grid
Revises: 0008_simplify_test_cases
"""

import uuid

import sqlalchemy as sa
from alembic import op

revision = "0009_new_pricing_grid"
down_revision = "0008_simplify_test_cases"
branch_labels = None
depends_on = None

REASON = "Nouvelle grille commerciale (migration 0009)"
versions = sa.table(
    "pricing_versions",
    sa.column("id", sa.Uuid()),
    sa.column("version", sa.Integer()),
    sa.column("data", sa.JSON()),
    sa.column("reason", sa.String()),
)


def _money(cad, usd, eur, xof):
    return {"CAD": cad, "USD": usd, "EUR": eur, "XOF": xof, "XAF": xof}


DEFAULT_PRICING = {
    "plans": {
        "starter": {"monthly": _money(100, 79, 69, 49000), "annual": _money(1000, 790, 690, 490000), "minimum_commitment": _money(0, 0, 0, 0)},
        "business": {"monthly": _money(300, 239, 209, 149000), "annual": _money(3000, 2390, 2090, 1490000), "minimum_commitment": _money(0, 0, 0, 0)},
        "enterprise": {"monthly": _money(1000, 799, 699, 499000), "annual": _money(10000, 7990, 6990, 4990000), "minimum_commitment": _money(0, 0, 0, 0)},
    },
    "usage": {
        "kyc": _money(1.25, 1.00, 0.92, 625),
        "kyb": _money(8.00, 6.40, 5.85, 4000),
        "biometrics": _money(0.90, 0.73, 0.68, 450),
        "data_check": _money(0.04, 0.03, 0.03, 20),
    },
    "options": {"monitoring_monthly": _money(50, 40, 36, 24500)},
    "integration_fee": {"enabled": False, "amounts": _money(2500, 2000, 1800, 1200000)},
}


def upgrade() -> None:
    last = op.get_bind().execute(
        sa.select(versions.c.version, versions.c.data).order_by(versions.c.version.desc()).limit(1)
    ).first()
    if last is None:
        return
    if (((last.data or {}).get("plans") or {}).get("starter") or {}).get("monthly", {}).get("CAD") != 99:
        return
    op.execute(versions.insert().values(id=uuid.uuid4(), version=last.version + 1, data=DEFAULT_PRICING, reason=REASON))


def downgrade() -> None:
    op.execute(versions.delete().where(versions.c.reason == REASON))
