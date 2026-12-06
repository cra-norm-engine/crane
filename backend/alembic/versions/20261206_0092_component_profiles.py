"""Reusable component profile revisions.

Revision ID: 20261206_0092
Revises: 20261206_0091
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "20261206_0092"
down_revision = "20261206_0091"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "component_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("family_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("category", sa.String(80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("definition_json", postgresql.JSONB(), nullable=False),
        sa.Column(
            "source_assessment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("risk_assessments.id", ondelete="RESTRICT"),
        ),
        sa.Column(
            "created_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("status", sa.String(20), nullable=False),
        sa.UniqueConstraint("family_id", "revision", name="uq_component_profile_revision"),
    )
    op.create_index("ix_component_profiles_family_id", "component_profiles", ["family_id"])
    op.create_index("ix_component_profiles_category", "component_profiles", ["category"])
    op.execute("""CREATE FUNCTION protect_component_profile_definition() RETURNS trigger AS $$
      BEGIN
        IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'Profile revisions must be retained; archive the profile'; END IF;
        IF (to_jsonb(NEW) - 'status' - 'updated_at') IS DISTINCT FROM (to_jsonb(OLD) - 'status' - 'updated_at') THEN
          RAISE EXCEPTION 'Profile definitions are immutable; create a new revision';
        END IF;
        RETURN NEW;
      END; $$ LANGUAGE plpgsql""")
    op.execute(
        "CREATE TRIGGER component_profile_definition_guard BEFORE UPDATE OR DELETE ON component_profiles FOR EACH ROW EXECUTE FUNCTION protect_component_profile_definition()"
    )


def downgrade():
    op.execute("DROP TRIGGER component_profile_definition_guard ON component_profiles")
    op.execute("DROP FUNCTION protect_component_profile_definition()")
    op.drop_table("component_profiles")
