"""Retain assessment process records.

Revision ID: 20261214_0093
Revises: 20261206_0092
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261214_0093"
down_revision = "20261206_0092"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("risk_assessments", sa.Column("workflow_json", postgresql.JSONB(), nullable=True))


def downgrade():
    op.drop_column("risk_assessments", "workflow_json")
