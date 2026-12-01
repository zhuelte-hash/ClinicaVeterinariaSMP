"""Conserva el nombre del cliente en la venta presencial."""

import sqlalchemy as sa
from alembic import op

revision = "20261201_28"
down_revision = "20261124_27"
branch_labels = None
depends_on = None

SCHEMA = "clinica_veterinaria"


def upgrade() -> None:
    op.add_column("ordenes_cobro", sa.Column("cliente_nombre", sa.String(150)), schema=SCHEMA)


def downgrade() -> None:
    op.drop_column("ordenes_cobro", "cliente_nombre", schema=SCHEMA)
