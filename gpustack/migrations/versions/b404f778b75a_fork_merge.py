"""Merge upstream and fork migration branches.

Revision ID: b404f778b75a
Revises: e61f4c2a9b70, f8c4a291bd65
"""

revision = 'b404f778b75a'
down_revision = ('e61f4c2a9b70', 'f8c4a291bd65')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    # A merge point owns no schema; each parent branch reverts its own.
    pass
