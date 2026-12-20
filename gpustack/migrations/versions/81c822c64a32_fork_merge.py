"""Merge upstream and fork migration branches.

Revision ID: 81c822c64a32
Revises: 921586f4a09b, b404f778b75a, b6e37a509d24
"""

revision = '81c822c64a32'
down_revision = ('921586f4a09b', 'b404f778b75a', 'b6e37a509d24')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    # A merge point owns no schema; each parent branch reverts its own.
    pass
