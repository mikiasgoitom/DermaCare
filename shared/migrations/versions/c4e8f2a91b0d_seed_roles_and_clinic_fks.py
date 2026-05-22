"""seed roles and clinic foreign keys

Revision ID: c4e8f2a91b0d
Revises: b7f63d1a2c4e
Create Date: 2026-05-22 12:00:00.000000
"""

from alembic import op


revision = "c4e8f2a91b0d"
down_revision = "b7f63d1a2c4e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Seed canonical roles (idempotent).
    op.execute(
        """
        INSERT INTO roles (id, name, description, created_at)
        VALUES
            ('11111111-1111-4111-8111-111111110001', 'super_admin', 'Super Administrator', NOW()),
            ('11111111-1111-4111-8111-111111110002', 'clinic_admin', 'Clinic Administrator', NOW()),
            ('11111111-1111-4111-8111-111111110003', 'clinician', 'Clinician', NOW())
        ON CONFLICT (name) DO NOTHING
        """
    )

    # Map legacy clinic_members.role enum values to role_id if the old column still exists.
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_name = 'clinic_members' AND column_name = 'role'
            ) THEN
                UPDATE clinic_members
                SET role = 'clinician'
                WHERE role::text = 'staff';

                INSERT INTO roles (id, name, description, created_at)
                SELECT gen_random_uuid(), role_name, initcap(replace(role_name::text, '_', ' ')), NOW()
                FROM (
                    SELECT DISTINCT role AS role_name
                    FROM clinic_members
                ) AS legacy_roles
                WHERE role_name::text IN ('clinic_admin', 'clinician')
                  AND NOT EXISTS (
                      SELECT 1 FROM roles r WHERE r.name = legacy_roles.role_name::text
                  );

                UPDATE clinic_members cm
                SET role_id = r.id
                FROM roles r
                WHERE cm.role_id IS NULL
                  AND r.name = cm.role::text;
            END IF;
        END $$;
        """
    )

    # Reassign legacy staff memberships to clinician before removing the staff role.
    op.execute(
        """
        UPDATE clinic_members cm
        SET role_id = clinician.id
        FROM roles clinician
        WHERE clinician.name = 'clinician'
          AND cm.role_id IN (SELECT id FROM roles WHERE name = 'staff')
        """
    )

    op.execute(
        """
        UPDATE user_roles ur
        SET role_id = clinician.id
        FROM roles clinician
        WHERE clinician.name = 'clinician'
          AND ur.role_id IN (SELECT id FROM roles WHERE name = 'staff')
        """
    )

    op.execute("DELETE FROM role_permissions WHERE role_id IN (SELECT id FROM roles WHERE name = 'staff')")
    op.execute("DELETE FROM roles WHERE name = 'staff'")

    # Clinic-scoped roles must reference a clinic on user_roles.
    op.execute(
        """
        UPDATE user_roles ur
        SET clinic_id = cm.clinic_id
        FROM clinic_members cm
        JOIN roles r ON r.id = cm.role_id
        WHERE ur.user_id = cm.user_id
          AND ur.clinic_id IS NULL
          AND r.name IN ('clinician', 'clinic_admin')
        """
    )

    # user_roles.clinic_id -> clinics
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'fk_user_roles_clinic_id_clinics'
            ) THEN
                ALTER TABLE user_roles
                ADD CONSTRAINT fk_user_roles_clinic_id_clinics
                FOREIGN KEY (clinic_id) REFERENCES clinics(id) ON DELETE CASCADE;
            END IF;
        END $$;
        """
    )

    # clinic_members.user_id -> users
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'fk_clinic_members_user_id_users'
            ) THEN
                ALTER TABLE clinic_members
                ADD CONSTRAINT fk_clinic_members_user_id_users
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE user_roles DROP CONSTRAINT IF EXISTS fk_user_roles_clinic_id_clinics"
    )
    op.execute(
        "ALTER TABLE clinic_members DROP CONSTRAINT IF EXISTS fk_clinic_members_user_id_users"
    )
    op.execute(
        """
        DELETE FROM roles
        WHERE id IN (
            '11111111-1111-4111-8111-111111110001',
            '11111111-1111-4111-8111-111111110002',
            '11111111-1111-4111-8111-111111110003'
        )
        """
    )
