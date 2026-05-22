"""clinic_members role_id foreign key

Revision ID: b7f63d1a2c4e
Revises: 81b5a5679404
Create Date: 2026-05-22 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "b7f63d1a2c4e"
down_revision = "81b5a5679404"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("clinic_members", sa.Column("role_id", sa.UUID(), nullable=True))

    op.execute(
        """
        INSERT INTO roles (id, name, description, created_at)
        SELECT gen_random_uuid(), role_name, initcap(replace(role_name::text, '_', ' ')), NOW()
        FROM (
            SELECT DISTINCT role AS role_name
            FROM clinic_members
        ) AS clinic_member_roles
        WHERE role_name IN ('clinic_admin', 'clinician')
          AND NOT EXISTS (
              SELECT 1
              FROM roles r
                            WHERE r.name = clinic_member_roles.role_name::text
          )
        """
    )

    op.execute(
        """
        UPDATE clinic_members cm
        SET role_id = r.id
        FROM roles r
        WHERE r.name = cm.role::text
        """
    )

    op.alter_column("clinic_members", "role_id", nullable=False)
    op.create_foreign_key(
        "fk_clinic_members_role_id_roles",
        "clinic_members",
        "roles",
        ["role_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_clinic_members_role_id", "clinic_members", ["role_id"], unique=False)
    op.drop_column("clinic_members", "role")


def downgrade() -> None:
    op.add_column(
        "clinic_members",
        sa.Column(
            "role",
            sa.Enum("clinic_admin", "clinician", name="member_role"),
            nullable=True,
        ),
    )

    op.execute(
        """
        UPDATE clinic_members cm
        SET role = r.name::member_role
        FROM roles r
        WHERE r.id = cm.role_id
        """
    )

    op.alter_column("clinic_members", "role", nullable=False)
    op.drop_index("ix_clinic_members_role_id", table_name="clinic_members")
    op.drop_constraint("fk_clinic_members_role_id_roles", "clinic_members", type_="foreignkey")
    op.drop_column("clinic_members", "role_id")
