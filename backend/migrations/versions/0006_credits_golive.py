"""Crédits, statut Live, dossier d'identité du go-live.

Idempotente : l'API ajoute ces colonnes au démarrage si besoin (app/core/startup.py).
"""

import sqlalchemy as sa
from alembic import op

revision = "0006_credits_golive"
down_revision = "0005_kyb_modules"
branch_labels = None
depends_on = None

COLUMNS = [
    ("organizations", sa.Column("credits_balance", sa.Integer(), nullable=False, server_default="0")),
    ("organizations", sa.Column("live_status", sa.String(20), nullable=False, server_default="live")),
    ("organizations", sa.Column("plan_code", sa.String(40))),
    ("organizations", sa.Column("onboarding_case_id", sa.String(36))),
    ("kyc_cases", sa.Column("is_onboarding", sa.Boolean(), nullable=False, server_default=sa.false())),
]


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    added = set()
    for table, column in COLUMNS:
        if column.name not in {c["name"] for c in inspector.get_columns(table)}:
            op.add_column(table, column)
            added.add(column.name)
    if "live_status" in added:
        op.execute("UPDATE organizations SET live_status = 'sandbox' WHERE production_enabled = false")
    if "credits_balance" in added:
        op.execute("UPDATE organizations SET credits_balance = 100")
    if "credit_transactions" not in set(inspector.get_table_names()):
        op.create_table(
            "credit_transactions",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("organization_id", sa.Uuid(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
            sa.Column("delta", sa.Integer(), nullable=False),
            sa.Column("balance_after", sa.Integer(), nullable=False),
            sa.Column("kind", sa.String(30), nullable=False),
            sa.Column("note", sa.String(200)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )
        op.create_index("ix_credit_transactions_organization_id", "credit_transactions", ["organization_id"])


def downgrade() -> None:
    op.drop_table("credit_transactions")
    for table, column in COLUMNS:
        op.drop_column(table, column.name)
