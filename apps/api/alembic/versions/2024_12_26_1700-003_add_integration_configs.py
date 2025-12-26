"""add integration_configs table

Revision ID: 003
Revises: 002
Create Date: 2024-12-26 17:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '003'
down_revision: Union[str, None] = '002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create integration_configs table
    op.create_table(
        'integration_configs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('project_id', sa.Integer(), nullable=True),
        sa.Column('source', sa.String(length=100), nullable=False),
        sa.Column('resource_type', sa.String(length=100), nullable=False),
        sa.Column('resource_identifier', sa.String(length=500), nullable=False),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('sync_frequency_hours', sa.Integer(), nullable=False, server_default='6'),
        sa.Column('last_synced_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('source', 'resource_type', 'resource_identifier', name='uix_source_resource')
    )
    op.create_index(op.f('ix_integration_configs_id'), 'integration_configs', ['id'], unique=False)
    op.create_index(op.f('ix_integration_configs_is_enabled'), 'integration_configs', ['is_enabled'], unique=False)
    op.create_index(op.f('ix_integration_configs_project_id'), 'integration_configs', ['project_id'], unique=False)
    op.create_index(op.f('ix_integration_configs_source'), 'integration_configs', ['source'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_integration_configs_source'), table_name='integration_configs')
    op.drop_index(op.f('ix_integration_configs_project_id'), table_name='integration_configs')
    op.drop_index(op.f('ix_integration_configs_is_enabled'), table_name='integration_configs')
    op.drop_index(op.f('ix_integration_configs_id'), table_name='integration_configs')
    op.drop_table('integration_configs')

