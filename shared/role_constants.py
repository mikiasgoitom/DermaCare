"""Stable role identifiers shared by migrations and application code."""

from uuid import UUID

# Fixed UUIDs so seeds and migrations stay consistent across environments.
SUPER_ADMIN_ROLE_ID = UUID("11111111-1111-4111-8111-111111110001")
CLINIC_ADMIN_ROLE_ID = UUID("11111111-1111-4111-8111-111111110002")
CLINICIAN_ROLE_ID = UUID("11111111-1111-4111-8111-111111110003")

ROLE_SUPER_ADMIN = "super_admin"
ROLE_CLINIC_ADMIN = "clinic_admin"
ROLE_CLINICIAN = "clinician"

SEED_ROLES = (
    (SUPER_ADMIN_ROLE_ID, ROLE_SUPER_ADMIN, "Super Administrator"),
    (CLINIC_ADMIN_ROLE_ID, ROLE_CLINIC_ADMIN, "Clinic Administrator"),
    (CLINICIAN_ROLE_ID, ROLE_CLINICIAN, "Clinician"),
)

CLINIC_SCOPED_ROLES = frozenset({ROLE_CLINIC_ADMIN, ROLE_CLINICIAN})
