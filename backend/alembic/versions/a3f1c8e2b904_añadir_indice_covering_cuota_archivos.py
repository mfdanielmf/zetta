"""añadir indice covering cuota archivos

Revision ID: a3f1c8e2b904
Revises: d149a770b25e
Create Date: 2026-12-24 00:15:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a3f1c8e2b904'
down_revision: Union[str, Sequence[str], None] = 'd149a770b25e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index(
        'ix_archivos_usuario_tamano',
        'archivos',
        ['id_usuario'],
        unique=False,
        postgresql_include=['tamaño_bytes'],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_archivos_usuario_tamano', table_name='archivos')
