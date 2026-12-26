"""transfers

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "transfers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("from_wallet_id", sa.Uuid(), nullable=True),
        sa.Column("to_wallet_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name="pk_transfers"),
        sa.ForeignKeyConstraint(
            ["from_wallet_id"], ["wallets.id"], name="fk_transfers_from_wallet_id"
        ),
        sa.ForeignKeyConstraint(["to_wallet_id"], ["wallets.id"], name="fk_transfers_to_wallet_id"),
        sa.CheckConstraint("amount > 0", name=op.f("ck_transfers_amount_positive")),
        sa.CheckConstraint(
            "from_wallet_id <> to_wallet_id", name=op.f("ck_transfers_different_wallets")
        ),
    )


def downgrade() -> None:
    op.drop_table("transfers")
