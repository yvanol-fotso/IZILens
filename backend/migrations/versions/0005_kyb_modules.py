"""KYB (dossiers entreprise et documents), marqueurs de plateforme, modules par défaut.

Idempotente : l'API peut déjà avoir créé ces tables au démarrage (app/core/startup.py).
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

JSON_TYPE = sa.JSON().with_variant(JSONB(), "postgresql")

revision = "0005_kyb_modules"
down_revision = "0004_liveness"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "platform_flags" not in tables:
        op.create_table(
            "platform_flags",
            sa.Column("key", sa.String(80), primary_key=True),
            sa.Column("applied_at", sa.DateTime(timezone=True), nullable=False),
        )
    if "kyb_cases" not in tables:
        op.create_table(
            "kyb_cases",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("organization_id", sa.Uuid(), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("reference", sa.String(64)),
            sa.Column("company_name", sa.String(200), nullable=False),
            sa.Column("registration_number", sa.String(64), nullable=False),
            sa.Column("country_code", sa.String(2), nullable=False),
            sa.Column("legal_form", sa.String(60)),
            sa.Column("tax_id", sa.String(64)),
            sa.Column("incorporation_date", sa.String(10)),
            sa.Column("address", sa.String(300)),
            sa.Column("website", sa.String(200)),
            sa.Column("contact_email", sa.String(200)),
            sa.Column("status", sa.String(20), nullable=False, server_default="processing"),
            sa.Column("status_reason", sa.String(80)),
            sa.Column("risk_level", sa.String(10)),
            sa.Column("risk_score", sa.Integer()),
            sa.Column("directors", sa.Text()),
            sa.Column("ubos", sa.Text()),
            sa.Column("checks", JSON_TYPE, nullable=False),
            sa.Column("flags", JSON_TYPE, nullable=False),
            sa.Column("extracted", sa.Text()),
            sa.Column("events", JSON_TYPE, nullable=False),
            sa.Column("created_by", sa.String(80), nullable=False),
            sa.Column("decided_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL")),
            sa.Column("decided_at", sa.DateTime(timezone=True)),
            sa.Column("decision_reason", sa.Text()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )
        op.create_index("ix_kyb_cases_org_status_created", "kyb_cases", ["organization_id", "status", "created_at"])
        op.create_index("ix_kyb_cases_org_registration", "kyb_cases", ["organization_id", "country_code", "registration_number"])
    if "kyb_documents" not in tables:
        op.create_table(
            "kyb_documents",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("case_id", sa.Uuid(), sa.ForeignKey("kyb_cases.id", ondelete="CASCADE"), nullable=False),
            sa.Column("organization_id", sa.Uuid(), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("doc_type", sa.String(40), nullable=False),
            sa.Column("filename", sa.String(200), nullable=False),
            sa.Column("mime_type", sa.String(60), nullable=False),
            sa.Column("size_bytes", sa.BigInteger(), nullable=False),
            sa.Column("sha256", sa.String(64), nullable=False),
            sa.Column("storage_key", sa.String(200), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )
        op.create_index("ix_kyb_documents_case_id", "kyb_documents", ["case_id"])
        op.create_index("ix_kyb_documents_org_sha256", "kyb_documents", ["organization_id", "sha256"])


def downgrade() -> None:
    op.drop_table("kyb_documents")
    op.drop_table("kyb_cases")
    op.drop_table("platform_flags")
