from alembic import op

revision = "0010_single_account_role"
down_revision = "0009_new_pricing_grid"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE users SET role = 'admin' WHERE role IN ('reviewer', 'viewer')")


def downgrade() -> None:
    pass
