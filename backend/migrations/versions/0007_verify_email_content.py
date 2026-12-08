"""Vérification d'e-mail, clé API copiable, suspension d'organisation, grille tarifaire et documents légaux versionnés.

Idempotente : l'API applique les mêmes changements au démarrage si besoin (app/core/startup.py).
"""

import sqlalchemy as sa
from alembic import op

revision = "0007_verify_email_content"
down_revision = "0006_credits_golive"
branch_labels = None
depends_on = None

COLUMNS = [
    ("users", sa.Column("email_verified_at", sa.DateTime(timezone=True))),
    ("api_keys", sa.Column("secret_enc", sa.Text())),
    ("organizations", sa.Column("suspended_at", sa.DateTime(timezone=True))),
    ("organizations", sa.Column("suspended_reason", sa.String(300))),
]


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    added = set()
    for table, column in COLUMNS:
        if column.name not in {c["name"] for c in inspector.get_columns(table)}:
            op.add_column(table, column)
            added.add(column.name)
    if "email_verified_at" in added:
        op.execute("UPDATE users SET email_verified_at = CURRENT_TIMESTAMP")  # comptes existants : adresse vérifiée
    tables = set(inspector.get_table_names())
    if "pricing_versions" not in tables:
        op.create_table(
            "pricing_versions",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("version", sa.Integer(), nullable=False, unique=True),
            sa.Column("data", sa.JSON(), nullable=False),
            sa.Column("reason", sa.String(300)),
            sa.Column("created_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )
    if "legal_documents" not in tables:
        op.create_table(
            "legal_documents",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("kind", sa.String(12), nullable=False),
            sa.Column("locale", sa.String(2), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("title", sa.String(200), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("label", sa.String(120)),
            sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )
        op.create_index("ix_legal_documents_kind_locale", "legal_documents", ["kind", "locale", "version"])


def downgrade() -> None:
    op.drop_table("legal_documents")
    op.drop_table("pricing_versions")
    for table, column in reversed(COLUMNS):
        op.drop_column(table, column.name)
