"""create hybrid_search function

Revision ID: 1f4d85d72113
Revises: aded173017a2
Create Date: 2026-10-04 13:39:06.324173

"""

from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "1f4d85d72113"
down_revision: Union[str, Sequence[str], None] = "aded173017a2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""
    create or replace function public.hybrid_search(
      query_text text,
      query_embedding extensions.vector(1536),
      top_k int,
      full_text_weight float = 1,
      semantic_weight float = 1,
      rrf_k int = 60
    )
    returns table (
      id text,
      title text,
      text text,
      score float,
      full_text_rank bigint,
      semantic_rank bigint
    )
    language sql
    stable
    set search_path = ''
    as $$
    with keyword as (
      select replace(plainto_tsquery('english', query_text)::text, '&', '|')::tsquery as query
    ),
    full_text as (
      select
        documents.id,
        row_number() over (order by ts_rank_cd(documents.fts, keyword.query) desc) as rank_ix
      from
        public.documents, keyword
      where
        documents.fts @@ keyword.query
      order by rank_ix
      limit top_k * 2
    ),
    semantic as (
      select
        documents.id,
        row_number() over (order by documents.embedding operator(extensions.<#>) query_embedding) as rank_ix
      from
        public.documents
      order by rank_ix
      limit top_k * 2
    )
    select
      documents.id,
      documents.title,
      documents.text,
      coalesce(1.0 / (rrf_k + full_text.rank_ix), 0.0) * full_text_weight +
      coalesce(1.0 / (rrf_k + semantic.rank_ix), 0.0) * semantic_weight as score,
      full_text.rank_ix as full_text_rank,
      semantic.rank_ix as semantic_rank
    from
      full_text
      full outer join semantic
        on full_text.id = semantic.id
      join public.documents
        on coalesce(full_text.id, semantic.id) = documents.id
    order by score desc
    limit top_k
    $$;
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        "drop function if exists public.hybrid_search(text, extensions.vector, int, float, float, int);"
    )
