"""Merge upstream and fork migration branches.

Revision ID: c30524955077
Revises: 909a91044a68, c8d3e6f1a902
"""

revision = 'c30524955077'
down_revision = ('909a91044a68', 'c8d3e6f1a902')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    # A merge point owns no schema; each parent branch reverts its own.
    pass
