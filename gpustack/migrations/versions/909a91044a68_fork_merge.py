"""Merge upstream and fork migration branches.

Revision ID: 909a91044a68
Revises: 82f0e1b6a943, a7e2c9d4f681
"""

revision = '909a91044a68'
down_revision = ('82f0e1b6a943', 'a7e2c9d4f681')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    # A merge point owns no schema; each parent branch reverts its own.
    pass
