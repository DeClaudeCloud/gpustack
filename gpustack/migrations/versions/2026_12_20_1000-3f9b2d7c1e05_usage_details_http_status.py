"""Fork: move the request log's HTTP status to ``http_status``.

The fork's ``e192906f1eae`` stored the full HTTP status the caller received
(200, 429, 499, 503, ...) in ``model_usage_details.status_code``. Upstream's
v2.4.0 bundle (``b6e37a509d24``) later gave the same column a two-valued
meaning: ``200`` for a request that succeeded and ``500`` for anything else.

This revision keeps both: the full status moves to ``http_status`` for the
request log, and ``status_code`` is collapsed to upstream's two values by the
rule upstream's ingest uses (any 2xx is ``200``, everything else ``500``).
NULL stays NULL in both, meaning "not reported".

It runs before the bundle repair ``8d1e4a6b2c73``, which backfills a NULL
``status_code`` from ``completed``. A database that applies the current
bundle before reaching this revision has had that backfill already, so its
unreported rows carry the derived outcome in ``http_status`` as well.

Hot table and archive keep the same columns; archival is a bulk
``INSERT ... SELECT``.

Revision ID: 3f9b2d7c1e05
Revises: df313c7457ea
Create Date: 2026-12-20 10:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from gpustack.migrations.utils import column_exists, table_exists


revision: str = '3f9b2d7c1e05'
down_revision: Union[str, None] = 'df313c7457ea'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLES = ('model_usage_details', 'model_usage_details_archive')


def upgrade() -> None:
    for table_name in _TABLES:
        if not table_exists(table_name):
            continue
        if not column_exists(table_name, 'http_status'):
            op.add_column(
                table_name, sa.Column('http_status', sa.Integer(), nullable=True)
            )
        if not column_exists(table_name, 'status_code'):
            continue
        op.execute(
            f'UPDATE {table_name} SET http_status = status_code '
            'WHERE http_status IS NULL AND status_code IS NOT NULL'
        )
        op.execute(
            f'UPDATE {table_name} SET status_code = CASE '
            'WHEN status_code >= 200 AND status_code < 300 THEN 200 ELSE 500 END '
            'WHERE status_code IS NOT NULL AND status_code NOT IN (200, 500)'
        )


def downgrade() -> None:
    for table_name in _TABLES:
        if not table_exists(table_name) or not column_exists(
            table_name, 'http_status'
        ):
            continue
        if column_exists(table_name, 'status_code'):
            op.execute(
                f'UPDATE {table_name} SET status_code = http_status '
                'WHERE http_status IS NOT NULL'
            )
        with op.batch_alter_table(table_name) as batch_op:
            batch_op.drop_column('http_status')
