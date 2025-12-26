"""add action_proposals table

Revision ID: 006
Revises: 005
Create Date: 2024-12-26 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '006'
down_revision: Union[str, None] = '005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create action_proposals table
    op.create_table(
        'action_proposals',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('tool_name', sa.String(), nullable=False),
        sa.Column('payload_json', sa.Text(), nullable=False),
        sa.Column('rationale', sa.Text(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_action_proposals_created_at'), 'action_proposals', ['created_at'], unique=False)
    op.create_index(op.f('ix_action_proposals_id'), 'action_proposals', ['id'], unique=False)
    op.create_index(op.f('ix_action_proposals_project_id'), 'action_proposals', ['project_id'], unique=False)
    op.create_index(op.f('ix_action_proposals_status'), 'action_proposals', ['status'], unique=False)
    op.create_index(op.f('ix_action_proposals_tool_name'), 'action_proposals', ['tool_name'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_action_proposals_tool_name'), table_name='action_proposals')
    op.drop_index(op.f('ix_action_proposals_status'), table_name='action_proposals')
    op.drop_index(op.f('ix_action_proposals_project_id'), table_name='action_proposals')
    op.drop_index(op.f('ix_action_proposals_id'), table_name='action_proposals')
    op.drop_index(op.f('ix_action_proposals_created_at'), table_name='action_proposals')
    op.drop_table('action_proposals')
