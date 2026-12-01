"""Evaluate hybrid search and reranking against the NFCorpus relevance judgments.

Run from backend/evals/retrieval/:  uv run evaluate.py [--limit N]
"""

import argparse
from pathlib import Path

import pandas as pd
from cohere import ClientV2
from langfuse import Langfuse
from openai import OpenAI
from ranx import Qrels, Run, evaluate
from tqdm import tqdm

from app.core.config import settings
from app.database.session import SessionLocal
from app.retrieval.hybrid_search import HybridSearch
from app.retrieval.reranker import Reranker

DATA_DIR = Path(__file__).parent / "data"


def load_data(limit: int | None) -> tuple[dict[str, str], Qrels]:
    """Return the queries (id -> text) and their relevance judgments."""
    queries = pd.read_parquet(DATA_DIR / "queries.parquet").head(limit)
    qrels = pd.read_parquet(DATA_DIR / "qrels.parquet")
    qrels = qrels[qrels["query-id"].isin(queries["_id"])]
    judgments: dict[str, dict[str, int]] = {}
    for query_id, doc_id, score in qrels.itertuples(index=False):
        judgments.setdefault(query_id, {})[doc_id] = int(score)
    query_texts = dict(zip(queries["_id"], queries["text"]))
    return query_texts, Qrels(judgments)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="only evaluate the first N queries")
    args = parser.parse_args()

    # A client with tracing off, so `@observe` sends nothing and doesn't warn.
    Langfuse(
        public_key=settings.langfuse.public_key,
        secret_key=settings.langfuse.secret_key.get_secret_value(),
        base_url=settings.langfuse.base_url,
        tracing_enabled=False,
    )

    top_k = settings.retrieval.top_k
    top_n = settings.retrieval.top_n

    search = HybridSearch(
        SessionLocal,
        OpenAI(
            api_key=settings.openai.api_key.get_secret_value(),
            timeout=settings.openai.timeout,
            max_retries=settings.openai.max_retries,
        ),
    )
    reranker = Reranker(
        ClientV2(
            api_key=settings.cohere.api_key.get_secret_value(),
            timeout=settings.cohere.timeout,
            max_retries=settings.cohere.max_retries,
        )
    )

    queries, qrels = load_data(args.limit)
    search_run: dict[str, dict[str, float]] = {}
    rerank_run: dict[str, dict[str, float]] = {}
    for query_id, text in tqdm(queries.items()):
        results = search.search(text, top_k=top_k)
        reranked = reranker.rerank(text, results, top_n=top_n)
        search_run[query_id] = {r.id: r.score for r in results}
        rerank_run[query_id] = {r.id: r.relevance_score for r in reranked}

    # Queries with no results are scored as 0 instead of raising an error.
    hybrid = evaluate(
        qrels,
        Run(search_run),
        [f"recall@{top_k}", f"ndcg@{top_n}"],
        make_comparable=True,
    )
    rerank = evaluate(qrels, Run(rerank_run), f"ndcg@{top_n}", make_comparable=True)

    print(f"\nQueries: {len(queries)}")
    print(f"Hybrid search  recall@{top_k}: {hybrid[f'recall@{top_k}']:.4f}")
    print(f"Hybrid search  ndcg@{top_n} (baseline): {hybrid[f'ndcg@{top_n}']:.4f}")
    print(f"Reranker       ndcg@{top_n}: {rerank:.4f}")


if __name__ == "__main__":
    main()
