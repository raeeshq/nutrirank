"""Evaluate generated answers for faithfulness and relevance with an LLM judge.

Run from backend/evals/generation/:  uv run evaluate.py
"""

import json
from pathlib import Path

from anthropic import Anthropic
from langfuse import Langfuse
from tqdm import tqdm

from app.core.config import settings
from app.generation.generator import Generator
from app.services.rag import build_pipeline
from evals.generation.faithfulness import check_faithfulness
from evals.generation.relevance import check_relevance

QUERIES_PATH = Path(__file__).parent / "queries.json"


def main() -> None:
    # A client with tracing off, so `@observe` sends nothing and doesn't warn.
    Langfuse(
        public_key=settings.langfuse.public_key,
        secret_key=settings.langfuse.secret_key.get_secret_value(),
        base_url=settings.langfuse.base_url,
        tracing_enabled=False,
    )

    anthropic = Anthropic(
        api_key=settings.anthropic.api_key.get_secret_value(),
        timeout=60.0,
        max_retries=settings.anthropic.max_retries,
    )
    pipeline = build_pipeline()
    generator = Generator(anthropic)
    queries = json.loads(QUERIES_PATH.read_text(encoding="utf-8"))

    passed = {"faithfulness": 0, "relevance": 0}
    failures: list[tuple[str, str, str]] = []
    for item in tqdm(queries):
        query, answerable = item["query"], item["answerable"]
        docs = pipeline.retrieve(query)
        answer = "".join(generator.stream(query, docs, history=[]))

        verdicts = {
            "faithfulness": check_faithfulness(anthropic, docs, answer),
            "relevance": check_relevance(anthropic, query, answer, answerable),
        }
        for metric, verdict in verdicts.items():
            if verdict.answer == "Pass":
                passed[metric] += 1
            else:
                failures.append((metric, query, verdict.reasoning))

    total = len(queries)
    print(f"\nQueries: {total}")
    for metric, count in passed.items():
        print(f"{metric.capitalize():<13} {count}/{total} ({count / total:.1%})")
    for metric, query, reasoning in failures:
        print(f'\nFAIL {metric}  "{query}"\n  Reason: {reasoning}')


if __name__ == "__main__":
    main()
