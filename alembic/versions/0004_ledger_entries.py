"""ledger entries

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ledger_entries",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("transfer_id", sa.Uuid(), nullable=False),
        sa.Column("wallet_id", sa.Uuid(), nullable=False),
        sa.Column("delta", sa.BigInteger(), nullable=False),
        sa.Column("balance_after", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ledger_entries"),
        sa.ForeignKeyConstraint(
            ["transfer_id"], ["transfers.id"], name="fk_ledger_entries_transfer_id"
        ),
        sa.ForeignKeyConstraint(["wallet_id"], ["wallets.id"], name="fk_ledger_entries_wallet_id"),
        sa.UniqueConstraint(
            "transfer_id", "wallet_id", name="uq_ledger_entries_transfer_id_wallet_id"
        ),
        sa.CheckConstraint("delta <> 0", name=op.f("ck_ledger_entries_delta_not_zero")),
        sa.CheckConstraint(
            "balance_after >= 0", name=op.f("ck_ledger_entries_balance_after_not_negative")
        ),
    )
    op.create_index("ix_ledger_entries_wallet_id_id", "ledger_entries", ["wallet_id", "id"])


def downgrade() -> None:
    op.drop_table("ledger_entries")
