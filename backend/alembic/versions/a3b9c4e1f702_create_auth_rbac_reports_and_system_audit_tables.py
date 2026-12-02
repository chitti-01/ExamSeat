"""create_auth_rbac_reports_and_system_audit_tables

Revision ID: a3b9c4e1f702
Revises: 886944e3e2f8
Create Date: 2026-12-02 17:53:30.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "a3b9c4e1f702"
down_revision: Union[str, Sequence[str], None] = "886944e3e2f8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema with users, system_audit_logs, generated_reports, and allocation publish/actor fields."""
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("token_version", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "assigned_room_ids",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deactivated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("length(trim(username)) >= 3", name=op.f("ck_users_username_min_length")),
        sa.CheckConstraint("length(trim(email)) >= 5", name=op.f("ck_users_email_min_length")),
        sa.CheckConstraint("length(trim(full_name)) > 0", name=op.f("ck_users_full_name_not_empty")),
        sa.CheckConstraint(
            "role IN ('SUPER_ADMIN', 'EXAM_CONTROLLER', 'ADMIN', 'INVIGILATOR', 'VIEWER')",
            name=op.f("ck_users_valid_user_role"),
        ),
        sa.CheckConstraint("token_version >= 1", name=op.f("ck_users_valid_token_version")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_is_active"), "users", ["is_active"], unique=False)
    op.create_index(op.f("ix_users_role"), "users", ["role"], unique=False)
    op.create_index(op.f("ix_users_username"), "users", ["username"], unique=True)

    op.create_table(
        "system_audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("actor_username", sa.String(length=120), nullable=False),
        sa.Column("actor_role", sa.String(length=32), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=True),
        sa.Column(
            "old_value",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
        sa.Column(
            "new_value",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("length(trim(action)) > 0", name=op.f("ck_system_audit_logs_action_not_empty")),
        sa.CheckConstraint("length(trim(entity_type)) > 0", name=op.f("ck_system_audit_logs_entity_type_not_empty")),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name=op.f("fk_system_audit_logs_actor_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_system_audit_logs")),
    )
    op.create_index(op.f("ix_system_audit_logs_action"), "system_audit_logs", ["action"], unique=False)
    op.create_index("ix_system_audit_logs_actor_created", "system_audit_logs", ["actor_user_id", "created_at"], unique=False)
    op.create_index(op.f("ix_system_audit_logs_actor_user_id"), "system_audit_logs", ["actor_user_id"], unique=False)
    op.create_index(op.f("ix_system_audit_logs_actor_username"), "system_audit_logs", ["actor_username"], unique=False)
    op.create_index("ix_system_audit_logs_entity_created", "system_audit_logs", ["entity_type", "created_at"], unique=False)
    op.create_index(op.f("ix_system_audit_logs_entity_id"), "system_audit_logs", ["entity_id"], unique=False)
    op.create_index(op.f("ix_system_audit_logs_entity_type"), "system_audit_logs", ["entity_type"], unique=False)

    op.create_table(
        "generated_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("allocation_id", sa.Uuid(), nullable=False),
        sa.Column("examination_id", sa.Uuid(), nullable=False),
        sa.Column("examination_session_id", sa.Uuid(), nullable=False),
        sa.Column("report_type", sa.String(length=64), nullable=False),
        sa.Column("file_format", sa.String(length=16), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("stored_file_path", sa.Text(), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), server_default="0", nullable=False),
        sa.Column("row_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("room_id", sa.Uuid(), nullable=True),
        sa.Column("student_id", sa.Uuid(), nullable=True),
        sa.Column("orientation", sa.String(length=16), server_default="portrait", nullable=False),
        sa.Column("is_provisional", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("provisional_label", sa.String(length=120), nullable=True),
        sa.Column("allocation_version", sa.Integer(), nullable=False),
        sa.Column("allocation_status", sa.String(length=32), nullable=False),
        sa.Column("institution_name", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="completed", nullable=False),
        sa.Column("generated_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("generated_by_username", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "report_type IN ('room_seating_pdf', 'student_slips_pdf', 'invigilator_report_pdf', "
            "'master_report_pdf', 'unallocated_report_pdf', 'master_workbook_xlsx', 'room_workbook_xlsx', "
            "'student_report_xlsx', 'invigilator_workbook_xlsx')",
            name=op.f("ck_generated_reports_valid_report_type"),
        ),
        sa.CheckConstraint("file_format IN ('pdf', 'xlsx')", name=op.f("ck_generated_reports_valid_file_format")),
        sa.CheckConstraint("orientation IN ('portrait', 'landscape')", name=op.f("ck_generated_reports_valid_orientation")),
        sa.CheckConstraint("status IN ('pending', 'completed', 'failed')", name=op.f("ck_generated_reports_valid_report_status")),
        sa.CheckConstraint("file_size_bytes >= 0", name=op.f("ck_generated_reports_non_negative_file_size")),
        sa.CheckConstraint("row_count >= 0", name=op.f("ck_generated_reports_non_negative_row_count")),
        sa.ForeignKeyConstraint(
            ["allocation_id"],
            ["seating_allocations.id"],
            name=op.f("fk_generated_reports_allocation_id_seating_allocations"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["examination_id"],
            ["examinations.id"],
            name=op.f("fk_generated_reports_examination_id_examinations"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["examination_session_id"],
            ["examination_sessions.id"],
            name=op.f("fk_generated_reports_examination_session_id_examination_sessions"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["generated_by_user_id"],
            ["users.id"],
            name=op.f("fk_generated_reports_generated_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["room_id"],
            ["rooms.id"],
            name=op.f("fk_generated_reports_room_id_rooms"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name=op.f("fk_generated_reports_student_id_students"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_generated_reports")),
    )
    op.create_index("ix_generated_reports_alloc_created", "generated_reports", ["allocation_id", "created_at"], unique=False)
    op.create_index(op.f("ix_generated_reports_allocation_id"), "generated_reports", ["allocation_id"], unique=False)
    op.create_index(op.f("ix_generated_reports_examination_id"), "generated_reports", ["examination_id"], unique=False)
    op.create_index(op.f("ix_generated_reports_examination_session_id"), "generated_reports", ["examination_session_id"], unique=False)
    op.create_index(op.f("ix_generated_reports_file_format"), "generated_reports", ["file_format"], unique=False)
    op.create_index(op.f("ix_generated_reports_generated_by_user_id"), "generated_reports", ["generated_by_user_id"], unique=False)
    op.create_index(op.f("ix_generated_reports_is_provisional"), "generated_reports", ["is_provisional"], unique=False)
    op.create_index(op.f("ix_generated_reports_report_type"), "generated_reports", ["report_type"], unique=False)
    op.create_index(op.f("ix_generated_reports_room_id"), "generated_reports", ["room_id"], unique=False)
    op.create_index(op.f("ix_generated_reports_status"), "generated_reports", ["status"], unique=False)
    op.create_index(op.f("ix_generated_reports_student_id"), "generated_reports", ["student_id"], unique=False)

    with op.batch_alter_table("seating_allocations", schema=None) as batch_op:
        batch_op.add_column(sa.Column("published_by", sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column("published_at", sa.DateTime(timezone=True), nullable=True))

    with op.batch_alter_table("allocation_audit_logs", schema=None) as batch_op:
        batch_op.add_column(sa.Column("actor_user_id", sa.Uuid(), nullable=True))
        batch_op.create_index(op.f("ix_allocation_audit_logs_actor_user_id"), ["actor_user_id"], unique=False)
        batch_op.create_foreign_key(
            op.f("fk_allocation_audit_logs_actor_user_id_users"),
            "users",
            ["actor_user_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    """Downgrade schema back to Phase 4 baseline (886944e3e2f8)."""
    with op.batch_alter_table("allocation_audit_logs", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("fk_allocation_audit_logs_actor_user_id_users"), type_="foreignkey")
        batch_op.drop_index(op.f("ix_allocation_audit_logs_actor_user_id"))
        batch_op.drop_column("actor_user_id")

    with op.batch_alter_table("seating_allocations", schema=None) as batch_op:
        batch_op.drop_column("published_at")
        batch_op.drop_column("published_by")

    op.drop_index(op.f("ix_generated_reports_student_id"), table_name="generated_reports")
    op.drop_index(op.f("ix_generated_reports_status"), table_name="generated_reports")
    op.drop_index(op.f("ix_generated_reports_room_id"), table_name="generated_reports")
    op.drop_index(op.f("ix_generated_reports_report_type"), table_name="generated_reports")
    op.drop_index(op.f("ix_generated_reports_is_provisional"), table_name="generated_reports")
    op.drop_index(op.f("ix_generated_reports_generated_by_user_id"), table_name="generated_reports")
    op.drop_index(op.f("ix_generated_reports_file_format"), table_name="generated_reports")
    op.drop_index(op.f("ix_generated_reports_examination_session_id"), table_name="generated_reports")
    op.drop_index(op.f("ix_generated_reports_examination_id"), table_name="generated_reports")
    op.drop_index(op.f("ix_generated_reports_allocation_id"), table_name="generated_reports")
    op.drop_index("ix_generated_reports_alloc_created", table_name="generated_reports")
    op.drop_table("generated_reports")

    op.drop_index(op.f("ix_system_audit_logs_entity_type"), table_name="system_audit_logs")
    op.drop_index(op.f("ix_system_audit_logs_entity_id"), table_name="system_audit_logs")
    op.drop_index("ix_system_audit_logs_entity_created", table_name="system_audit_logs")
    op.drop_index(op.f("ix_system_audit_logs_actor_username"), table_name="system_audit_logs")
    op.drop_index(op.f("ix_system_audit_logs_actor_user_id"), table_name="system_audit_logs")
    op.drop_index("ix_system_audit_logs_actor_created", table_name="system_audit_logs")
    op.drop_index(op.f("ix_system_audit_logs_action"), table_name="system_audit_logs")
    op.drop_table("system_audit_logs")

    op.drop_index(op.f("ix_users_username"), table_name="users")
    op.drop_index(op.f("ix_users_role"), table_name="users")
    op.drop_index(op.f("ix_users_is_active"), table_name="users")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
