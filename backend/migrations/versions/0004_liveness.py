"""Liveness, photo du document et identité déclarée facultative.

- table kyc_liveness_sessions ;
- parcours plateforme « standard » : declared_match n'est plus obligatoire ;
- nouveau parcours plateforme « kyc_liveness » (document + liveness + comparaison faciale).

IMPORTANT : `down_revision` doit être l'identifiant `revision` de votre migration 0003
(ouvrez migrations/versions/0003_*.py et copiez la valeur si elle diffère).
"""

import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

JSON_TYPE = sa.JSON().with_variant(JSONB(), "postgresql")

revision = "0004_liveness"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    # Idempotent : l'API peut déjà avoir créé la table au démarrage (bootstrap liveness).
    if not sa.inspect(bind).has_table("kyc_liveness_sessions"):
        _create_table()
    _update_journeys(bind)


def _create_table() -> None:
    op.create_table(
        "kyc_liveness_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("case_id", sa.Uuid(), sa.ForeignKey("kyc_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("organization_id", sa.Uuid(), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(12), nullable=False, server_default="pending"),
        sa.Column("challenge", JSON_TYPE, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("submissions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_submissions", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("created_by", sa.String(80), nullable=False),
        sa.Column("sent_by_email", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("result", sa.Text(), nullable=True),
        sa.Column("selfie_key", sa.String(200), nullable=True),
        sa.Column("frame_keys", JSON_TYPE, nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_kyc_liveness_sessions_token_hash", "kyc_liveness_sessions", ["token_hash"], unique=True)
    op.create_index("ix_kyc_liveness_sessions_organization_id", "kyc_liveness_sessions", ["organization_id"])
    op.create_index("ix_kyc_liveness_case_created", "kyc_liveness_sessions", ["case_id", "created_at"])



def _update_journeys(bind) -> None:
    journeys = sa.table(
        "kyc_journeys",
        sa.column("id", sa.Uuid()),
        sa.column("organization_id", sa.Uuid()),
        sa.column("code", sa.String()),
        sa.column("required_checks", JSON_TYPE),
    )
    for row in bind.execute(sa.select(journeys.c.id, journeys.c.required_checks).where(journeys.c.code == "standard")):
        checks = [c for c in (row.required_checks or []) if c != "declared_match"]
        bind.execute(journeys.update().where(journeys.c.id == row.id).values(required_checks=checks))

    exists = bind.execute(
        sa.select(journeys.c.id).where(journeys.c.organization_id.is_(None), journeys.c.code == "kyc_liveness")
    ).first()
    if exists is None:
        from app.modules.kyc.defaults import LIVENESS_JOURNEY
        from app.modules.kyc.models import KycJourney

        table = KycJourney.__table__
        values = {k: v for k, v in LIVENESS_JOURNEY.items() if k in table.c}
        bind.execute(table.insert().values(id=uuid.uuid4(), organization_id=None, is_active=True, **values))


def downgrade() -> None:
    op.execute("DELETE FROM kyc_journeys WHERE organization_id IS NULL AND code = 'kyc_liveness'")
    op.drop_table("kyc_liveness_sessions")
