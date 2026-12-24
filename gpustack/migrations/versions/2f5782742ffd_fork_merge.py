"""Merge upstream and fork migration branches.

Revision ID: 2f5782742ffd
Revises: 5c7a0e9d3b16, d2f7b81c4e60
"""

revision = '2f5782742ffd'
down_revision = ('5c7a0e9d3b16', 'd2f7b81c4e60')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    # A merge point owns no schema; each parent branch reverts its own.
    pass
