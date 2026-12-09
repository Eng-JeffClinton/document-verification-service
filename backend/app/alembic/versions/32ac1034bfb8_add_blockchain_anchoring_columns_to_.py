"""add blockchain anchoring columns to documents

Revision ID: 32ac1034bfb8
Revises: a30bc8609ded
Create Date: 2026-12-09 03:36:22.289743

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '32ac1034bfb8'
down_revision: Union[str, Sequence[str], None] = 'a30bc8609ded'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Plain ADD COLUMN works fine natively on SQLite (unlike constraint
    # changes, which need batch mode — see the previous migration for that).
    op.add_column('documents', sa.Column('blockchain_tx_hash', sa.String(length=80), nullable=True))
    op.add_column('documents', sa.Column('blockchain_block_number', sa.Integer(), nullable=True))
    op.add_column('documents', sa.Column('blockchain_revoke_tx_hash', sa.String(length=80), nullable=True))
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('documents', 'blockchain_revoke_tx_hash')
    op.drop_column('documents', 'blockchain_block_number')
    op.drop_column('documents', 'blockchain_tx_hash')
    # ### end Alembic commands ###
