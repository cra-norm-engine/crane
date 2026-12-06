"""System risk composition and explicit release assessment selection.

Revision ID: 20261206_0091
Revises: 20261107_0090
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision = "20261206_0091"
down_revision = "20261107_0090"
branch_labels = None
depends_on = None


def upgrade():
    for column in (
        "composition_json",
        "composition_sources_json",
        "approval_snapshot_json",
        "contributors_json",
    ):
        op.add_column("risk_assessments", sa.Column(column, postgresql.JSONB(), nullable=True))
    op.add_column(
        "risk_assessments",
        sa.Column(
            "author_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=True,
        ),
    )
    op.execute("UPDATE risk_assessments SET author_user_id = owner_user_id")
    op.add_column("risk_items", sa.Column("system_review", postgresql.JSONB(), nullable=True))
    op.add_column(
        "release_gates",
        sa.Column("risk_assessment_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_gate_risk_assessment",
        "release_gates",
        "risk_assessments",
        ["risk_assessment_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    # Preserve the best available historical baseline; do not choose newer drafts.
    op.execute("""UPDATE release_gates g SET risk_assessment_id = (
        SELECT r.id FROM risk_assessments r WHERE r.product_release_id = g.product_release_id
        AND r.status = 'approved' ORDER BY r.approved_at DESC NULLS LAST, r.created_at DESC LIMIT 1)
        WHERE g.status = 'approved'""")
    op.execute("""CREATE FUNCTION protect_approved_risk() RETURNS trigger AS $$
        BEGIN
          IF TG_TABLE_NAME = 'risk_assessments' THEN
            IF OLD.status = 'approved' THEN
              RAISE EXCEPTION 'Approved risk assessments are immutable; create a successor draft';
            END IF;
          ELSE
            IF EXISTS (SELECT 1 FROM risk_assessments WHERE id =
              CASE WHEN TG_OP = 'INSERT' THEN NEW.risk_assessment_id ELSE OLD.risk_assessment_id END
              AND status = 'approved') THEN
              RAISE EXCEPTION 'Approved risk items are immutable';
            END IF;
            IF TG_OP = 'UPDATE' AND EXISTS (SELECT 1 FROM risk_assessments
              WHERE id = NEW.risk_assessment_id AND status = 'approved') THEN
              RAISE EXCEPTION 'Approved risk items are immutable';
            END IF;
          END IF;
          IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
          RETURN NEW;
        END; $$ LANGUAGE plpgsql""")
    op.execute(
        "CREATE TRIGGER approved_risk_guard BEFORE UPDATE OR DELETE ON risk_assessments FOR EACH ROW EXECUTE FUNCTION protect_approved_risk()"
    )
    op.execute(
        "CREATE TRIGGER approved_risk_item_guard BEFORE INSERT OR UPDATE OR DELETE ON risk_items FOR EACH ROW EXECUTE FUNCTION protect_approved_risk()"
    )


def downgrade():
    op.execute("DROP TRIGGER approved_risk_item_guard ON risk_items")
    op.execute("DROP TRIGGER approved_risk_guard ON risk_assessments")
    op.execute("DROP FUNCTION protect_approved_risk()")
    op.drop_constraint("fk_gate_risk_assessment", "release_gates", type_="foreignkey")
    op.drop_column("release_gates", "risk_assessment_id")
    op.drop_column("risk_assessments", "author_user_id")
    op.drop_column("risk_items", "system_review")
    for column in (
        "contributors_json",
        "approval_snapshot_json",
        "composition_sources_json",
        "composition_json",
    ):
        op.drop_column("risk_assessments", column)
