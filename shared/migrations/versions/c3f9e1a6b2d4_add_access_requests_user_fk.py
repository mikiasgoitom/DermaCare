"""
add access_requests.user_id and reviewed_by foreign keys

Revision ID: c3f9e1a6b2d4
Revises: b7f63d1a2c4e
Create Date: 2026-05-22 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'c3f9e1a6b2d4'
down_revision = 'b7f63d1a2c4e'
branch_labels = None
depends_on = None


def upgrade():
    op.create_foreign_key(
        'fk_access_requests_user_id',
        'access_requests',
        'users',
        ['user_id'],
        ['id'],
        ondelete='CASCADE',
    )
    op.create_foreign_key(
        'fk_access_requests_reviewed_by',
        'access_requests',
        'users',
        ['reviewed_by'],
        ['id'],
        ondelete='SET NULL',
    )


def downgrade():
    op.drop_constraint('fk_access_requests_reviewed_by', 'access_requests', type_='foreignkey')
    op.drop_constraint('fk_access_requests_user_id', 'access_requests', type_='foreignkey')
