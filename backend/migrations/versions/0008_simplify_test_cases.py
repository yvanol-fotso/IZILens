"""Dossiers de test : statut « done », fin des statuts de décision côté organisation."""

import sqlalchemy as sa
from alembic import op

revision = "0008_simplify_test_cases"
down_revision = "0007_verify_email_content"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE kyc_cases SET status = 'done' "
            "WHERE is_onboarding = false "
            "AND status IN ('verified', 'not_verified', 'manual_review', 'action_required', 'expired')"
        )
    )
    op.execute(sa.text("UPDATE kyb_cases SET status = 'done' WHERE status IN ('manual_review', 'approved', 'rejected')"))


def downgrade() -> None:
    pass
