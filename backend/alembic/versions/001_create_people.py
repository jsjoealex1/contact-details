"""Create people table with unique constraint on (email_normalized, phone_e164).

Revision ID: 001
Revises:
Create Date: 2025-01-01 00:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "people",
        sa.Column("person_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("first_name", sa.String(255), nullable=False),
        sa.Column("last_name", sa.String(255), nullable=False),
        sa.Column("email_raw", sa.String(512), nullable=False),
        sa.Column("email_normalized", sa.String(512), nullable=False),
        sa.Column("phone_raw", sa.String(64), nullable=False),
        sa.Column("phone_e164", sa.String(32), nullable=False),
        sa.Column("street1", sa.String(512), nullable=False),
        sa.Column("street2", sa.String(512), nullable=True),
        sa.Column("city", sa.String(255), nullable=False),
        sa.Column("region", sa.String(255), nullable=False),
        sa.Column("postal_code", sa.String(64), nullable=False),
        sa.Column("country", sa.String(2), nullable=False),
        sa.Column("pin_hash", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("created_by", sa.String(64), nullable=True),
        sa.Column("updated_by", sa.String(64), nullable=True),
        sa.PrimaryKeyConstraint("person_id"),
    )
    op.create_index(
        "ix_people_email_normalized", "people", ["email_normalized"], unique=False
    )
    op.create_index("ix_people_phone_e164", "people", ["phone_e164"], unique=False)
    op.create_unique_constraint(
        "uq_people_email_phone", "people", ["email_normalized", "phone_e164"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_people_email_phone", "people", type_="unique")
    op.drop_index("ix_people_phone_e164", table_name="people")
    op.drop_index("ix_people_email_normalized", table_name="people")
    op.drop_table("people")
