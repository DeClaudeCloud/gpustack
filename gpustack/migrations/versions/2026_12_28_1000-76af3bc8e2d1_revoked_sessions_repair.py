"""Fork: install session revocation on databases already past the v2.4.0 bundle.

Revision ID: 76af3bc8e2d1
Revises: 2f5782742ffd
Create Date: 2026-12-28 10:00:00.000000
"""

import importlib.util
from pathlib import Path
from typing import Sequence, Union


revision: str = '76af3bc8e2d1'
down_revision: Union[str, None] = '2f5782742ffd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_BUNDLE = Path(__file__).with_name(
    '2026_11_26_1000-b6e37a509d24_v2_4_0_database_changes.py'
)


def upgrade() -> None:
    # Reuse the bundle's OceanBase-aware index check without replaying its
    # unrelated data migrations. Fresh installations already have both objects.
    spec = importlib.util.spec_from_file_location('_v2_4_0_bundle', _BUNDLE)
    bundle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bundle)
    bundle._upgrade_revoked_sessions()


def downgrade() -> None:
    # Only the bundle's downgrade may discard recorded session revocations.
    pass
