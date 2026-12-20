"""Fork: deliver the current v2.4.0 bundle to databases that applied it early.

Fork images from 2026-12-07 applied ``b6e37a509d24`` while it only added
``inference_backends.backend_family``. Upstream has since folded many more
pre-release steps into that revision. Alembic never re-runs an applied
revision, so those databases would miss every later step.

Each step of the bundle's ``upgrade()`` checks for its own objects first, so
it is run again here: databases that applied the early bundle receive the
missing steps, and databases that applied the current bundle find nothing to
do. The file is loaded from disk because revision module names are not valid
Python identifiers.

If upstream edits the bundle again, ``migration_history.py check`` flags it
and another repair is needed; this revision will not run a second time.

Revision ID: 8d1e4a6b2c73
Revises: 3f9b2d7c1e05
Create Date: 2026-12-20 11:00:00.000000
"""

import importlib.util
from pathlib import Path
from typing import Sequence, Union


revision: str = '8d1e4a6b2c73'
down_revision: Union[str, None] = '3f9b2d7c1e05'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_BUNDLE = Path(__file__).with_name(
    '2026_11_26_1000-b6e37a509d24_v2_4_0_database_changes.py'
)


def upgrade() -> None:
    spec = importlib.util.spec_from_file_location('_v2_4_0_bundle', _BUNDLE)
    bundle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bundle)
    bundle.upgrade()


def downgrade() -> None:
    # The bundle owns these objects and removes them on its own downgrade.
    pass
