"""Fork: add columns folded into the v2.4.0 bundle after its first repair.

Fork images from 2026-12-20 applied ``b6e37a509d24`` and its repair
``8d1e4a6b2c73`` before upstream added these columns to the bundle. Databases
that applied the current bundle already have them.

Only the missing columns are added: running the whole bundle again would also
repeat its data updates on databases already in use.

Revision ID: 5c7a0e9d3b16
Revises: 8d1e4a6b2c73
Create Date: 2026-12-23 10:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from gpustack.migrations.utils import column_exists, table_exists


revision: str = '5c7a0e9d3b16'
down_revision: Union[str, None] = '8d1e4a6b2c73'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_COLUMNS = (
    ('models', 'scheduler_validation', sa.String(6)),
    ('models', 'volume_mounts', sa.JSON(none_as_null=True)),
    ('model_instances', 'scheduler_validation_result', sa.JSON(none_as_null=True)),
)


def upgrade() -> None:
    for table, name, column_type in _COLUMNS:
        if table_exists(table) and not column_exists(table, name):
            op.add_column(table, sa.Column(name, column_type, nullable=True))


def downgrade() -> None:
    # The bundle owns these columns and removes them on its own downgrade.
    pass
