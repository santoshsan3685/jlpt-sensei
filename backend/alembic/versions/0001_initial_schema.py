"""initial schema

Revision ID: 0001
Revises: 
"""

import pgvector.sqlalchemy
import sqlalchemy as sa

from alembic import op
from sqlalchemy.dialects import postgresql

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None

# The API connects as the table owner, which bypasses row-level security. These rules protect the
# second way in: Supabase's REST API, which anyone can reach with the public anon key.
PUBLIC_READ = {
    "units": "true",
    "curriculum_items": "true",
    "sources": "true",
    "questions": "NOT is_mock",
    "chunks": "visibility = 'public'",
}
OWNER_READ = ["attempts", "user_item_stats", "tutor_logs"]


def secure_tables() -> None:
    for table in [*PUBLIC_READ, *OWNER_READ, "alembic_version"]:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON {table} FROM anon, authenticated")
    for table, condition in PUBLIC_READ.items():
        op.execute(f"GRANT SELECT ON {table} TO anon, authenticated")
        op.execute(
            f"CREATE POLICY {table}_public_read ON {table} FOR SELECT "
            f"TO anon, authenticated USING ({condition})"
        )
    for table in OWNER_READ:
        op.execute(f"GRANT SELECT ON {table} TO authenticated")
        op.execute(
            f"CREATE POLICY {table}_owner_read ON {table} FOR SELECT "
            "TO authenticated USING (user_id = (SELECT auth.uid()))"
        )


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table('sources',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('license', sa.Text(), nullable=True),
    sa.Column('url', sa.Text(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('tutor_logs',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('query', sa.Text(), nullable=False),
    sa.Column('chunk_ids', postgresql.ARRAY(sa.Text()), nullable=False),
    sa.Column('model', sa.Text(), nullable=False),
    sa.Column('input_tokens', sa.Integer(), nullable=False),
    sa.Column('output_tokens', sa.Integer(), nullable=False),
    sa.Column('cost_usd', sa.Numeric(precision=10, scale=6), nullable=False),
    sa.Column('latency_ms', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_tutor_logs_user', 'tutor_logs', ['user_id', 'created_at'], unique=False)
    op.create_table('units',
    sa.Column('unit', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('level', sa.Text(), nullable=False),
    sa.Column('title_en', sa.Text(), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.PrimaryKeyConstraint('unit')
    )
    op.create_table('curriculum_items',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('type', sa.Text(), nullable=False),
    sa.Column('level', sa.Text(), nullable=True),
    sa.Column('level_estimated', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('category', sa.Text(), nullable=True),
    sa.Column('written', sa.Text(), nullable=False),
    sa.Column('kana', sa.Text(), nullable=True),
    sa.Column('romaji', sa.Text(), nullable=True),
    sa.Column('meaning_en', sa.Text(), nullable=False),
    sa.Column('example_ja', sa.Text(), nullable=True),
    sa.Column('example_en', sa.Text(), nullable=True),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('unit', sa.Integer(), nullable=True),
    sa.Column('unit_position', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['unit'], ['units.unit'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_curriculum_items_unit', 'curriculum_items', ['unit', 'unit_position'], unique=False)
    op.create_table('questions',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('item_id', sa.Text(), nullable=True),
    sa.Column('unit', sa.Integer(), nullable=True),
    sa.Column('level', sa.Text(), nullable=False),
    sa.Column('section', sa.Text(), nullable=False),
    sa.Column('format', sa.Text(), nullable=False),
    sa.Column('passage', sa.Text(), nullable=True),
    sa.Column('stem', sa.Text(), nullable=False),
    sa.Column('reading_kana', sa.Text(), nullable=True),
    sa.Column('options', postgresql.ARRAY(sa.Text()), nullable=False),
    sa.Column('answer_index', sa.Integer(), nullable=False),
    sa.Column('explanation', sa.Text(), nullable=False),
    sa.Column('extra_example', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('source', sa.Text(), nullable=True),
    sa.Column('is_mock', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.CheckConstraint('answer_index BETWEEN 0 AND 3', name='ck_questions_answer_index'),
    sa.CheckConstraint('cardinality(options) = 4', name='ck_questions_four_options'),
    sa.ForeignKeyConstraint(['item_id'], ['curriculum_items.id'], ),
    sa.ForeignKeyConstraint(['unit'], ['units.unit'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_questions_item_id', 'questions', ['item_id'], unique=False)
    op.create_index('ix_questions_unit', 'questions', ['unit', 'is_mock'], unique=False)
    op.create_table('user_item_stats',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('device_id', sa.UUID(), nullable=True),
    sa.Column('item_id', sa.Text(), nullable=False),
    sa.Column('correct', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('wrong', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('ease', sa.Double(), server_default=sa.text('2.5'), nullable=False),
    sa.Column('due_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('num_nonnulls(user_id, device_id) = 1', name='ck_user_item_stats_one_learner'),
    sa.ForeignKeyConstraint(['item_id'], ['curriculum_items.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('uq_user_item_stats_learner_item', 'user_item_stats', ['user_id', 'device_id', 'item_id'], unique=True, postgresql_nulls_not_distinct=True)
    op.create_table('attempts',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('device_id', sa.UUID(), nullable=True),
    sa.Column('question_id', sa.Text(), nullable=False),
    sa.Column('selected_index', sa.Integer(), nullable=False),
    sa.Column('is_correct', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('num_nonnulls(user_id, device_id) = 1', name='ck_attempts_one_learner'),
    sa.CheckConstraint('selected_index BETWEEN 0 AND 3', name='ck_attempts_selected_index'),
    sa.ForeignKeyConstraint(['question_id'], ['questions.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_attempts_device', 'attempts', ['device_id', 'question_id'], unique=False)
    op.create_index('ix_attempts_user', 'attempts', ['user_id', 'question_id'], unique=False)
    op.create_table('chunks',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('type', sa.Text(), nullable=False),
    sa.Column('item_id', sa.Text(), nullable=True),
    sa.Column('question_id', sa.Text(), nullable=True),
    sa.Column('source_id', sa.Text(), nullable=False),
    sa.Column('unit', sa.Integer(), nullable=True),
    sa.Column('level', sa.Text(), nullable=False),
    sa.Column('visibility', sa.Text(), server_default=sa.text("'private'"), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('content_hash', sa.Text(), nullable=False),
    sa.Column('tokens', postgresql.TSVECTOR(), nullable=False),
    sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=512), nullable=True),
    sa.Column('embedding_model', sa.Text(), nullable=True),
    sa.CheckConstraint("visibility IN ('public', 'private')", name='ck_chunks_visibility'),
    sa.ForeignKeyConstraint(['item_id'], ['curriculum_items.id'], ),
    sa.ForeignKeyConstraint(['question_id'], ['questions.id'], ),
    sa.ForeignKeyConstraint(['source_id'], ['sources.id'], ),
    sa.ForeignKeyConstraint(['unit'], ['units.unit'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_chunks_tokens', 'chunks', ['tokens'], unique=False, postgresql_using='gin')

    secure_tables()


def downgrade() -> None:
    op.drop_index('ix_chunks_tokens', table_name='chunks', postgresql_using='gin')
    op.drop_table('chunks')
    op.drop_index('ix_attempts_user', table_name='attempts')
    op.drop_index('ix_attempts_device', table_name='attempts')
    op.drop_table('attempts')
    op.drop_index('uq_user_item_stats_learner_item', table_name='user_item_stats', postgresql_nulls_not_distinct=True)
    op.drop_table('user_item_stats')
    op.drop_index('ix_questions_unit', table_name='questions')
    op.drop_index('ix_questions_item_id', table_name='questions')
    op.drop_table('questions')
    op.drop_index('ix_curriculum_items_unit', table_name='curriculum_items')
    op.drop_table('curriculum_items')
    op.drop_table('units')
    op.drop_index('ix_tutor_logs_user', table_name='tutor_logs')
    op.drop_table('tutor_logs')
    op.drop_table('sources')
