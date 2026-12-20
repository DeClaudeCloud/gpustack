"""Merge upstream and fork migration branches.

Revision ID: df313c7457ea
Revises: 4c8a91e2f30b, 81c822c64a32
"""

revision = 'df313c7457ea'
down_revision = ('4c8a91e2f30b', '81c822c64a32')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    # A merge point owns no schema; each parent branch reverts its own.
    pass
