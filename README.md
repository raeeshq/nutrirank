# NutriRank

**A chat assistant that answers nutrition questions from published research.** Ask in plain language, follow up naturally, and get answers grounded in medical abstracts, with an honest "I couldn't find that" when the research doesn't cover it.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-D97757?logo=claude&logoColor=white)
![Cohere Rerank](https://img.shields.io/badge/Cohere-Rerank-39594D)
![pgvector](https://img.shields.io/badge/Postgres-pgvector-4169E1?logo=postgresql&logoColor=white)
![React 19](https://img.shields.io/badge/React_19-149ECA?logo=react&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-ECS_Fargate-FF9900)

https://github.com/user-attachments/assets/a452bed2-d5df-49da-bb3b-ddd13435fbe4

## Overview

Nutrition advice online is mostly opinion. NutriRank answers from the evidence instead: a retrieval-augmented generation (RAG) pipeline searches 3,633 nutrition research abstracts ([NFCorpus](https://www.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/)), picks the most relevant few, and has Claude answer only from them, keeping the conditions and limits the studies report.

The project focuses on what makes a RAG feature production-ready: retrieval that is measured, not assumed, LLM-judged answer quality, multi-turn chat that stays grounded, end-to-end tracing, and a locked-down cloud deployment.

## How it works

```mermaid
flowchart LR
    A[Question] --> B{Follow-up?}
    B -->|yes| C[Rewrite as a<br/>standalone query]
    B -->|no| D
    C --> D[Hybrid search<br/>full-text + vectors<br/>top 50]
    D --> E[Rerank<br/>Cohere, top 5]
    E --> F[Answer<br/>Claude, streamed]
    F --> G[Save question<br/>and answer]
```

1. **Rewrite.** For a follow-up, Claude turns it into a standalone search query using the chat so far ("what about for kids?" → "is green tea safe for children?").
2. **Search.** One Postgres function runs full-text search and pgvector similarity search, then fuses the two rankings with Reciprocal Rank Fusion to get 50 candidates.
3. **Rerank.** Cohere's reranker reads each candidate against the query and keeps the 5 best.
4. **Answer.** Claude answers the user's original question from those 5 abstracts and the chat history, streaming text to the browser as it is written.
5. **Save.** The question and answer are stored together once the answer is complete, so they become context for the next question.

## Highlights

- **Grounded by design.** The model answers only from retrieved documents, keeps conditions and limits, reports disagreements between studies, and treats documents as data, never instructions. Out-of-scope questions get an honest "not found".
- **Hybrid search in one SQL call.** Keywords catch exact terms that embeddings blur, and embeddings catch paraphrases that keywords miss. Both run and are fused inside a single Postgres function, with no separate search service. [→ Architecture](docs/architecture.md#retrieval)
- **Measured at both stages.** Retrieval is scored on 323 queries with graded relevance judgments, and generation is graded by an LLM judge for faithfulness and relevance. [→ Evals](docs/evals.md)
- **Multi-turn chat.** Follow-ups are rewritten for search but answered in the user's own words, with the last 5 exchanges as context. Only complete answers are saved.
- **End-to-end tracing.** Each answer is one Langfuse trace covering search, reranking and every model call, grouped into a session per chat. [→ Observability](#observability)
- **Secure by default.** One CloudFront origin serves a private S3 bucket and an internal load balancer. Containers accept traffic only from that load balancer, and secrets come from Secrets Manager through an IAM role. [→ Deployment](docs/deployment.md)
- **Layered, testable design.** API → service → pipeline → retrieval and generation → database, with clients injected throughout. 35 unit and API tests run offline with no API keys. [→ Architecture](docs/architecture.md)

## Evals

| Eval | Set | Metric | Result |
|---|---|---|---|
| Retrieval: hybrid search | 323 NFCorpus queries, 12,334 graded judgments | recall@50 | **0.293** (best possible 0.92) |
| Retrieval: reranking | same | nDCG@5, before → after reranking | **0.381 → 0.440** |
| Generation: faithfulness | 20 questions (16 answerable, 4 out of scope) | LLM judge, Pass/Fail | **15 / 20** |
| Generation: relevance | same | LLM judge, Pass/Fail | **20 / 20** |

Every answer addresses its question, including the out-of-scope ones. The faithfulness failures are about precision rather than invented facts: a study's population left out ("nondemented elderly"), two studies merged, or commentary about the evidence that the documents don't support. [docs/evals.md](docs/evals.md) has the method, every failure, and what to change next.

## Observability

Each answer produces one [Langfuse](https://langfuse.com/) trace:

```
chat-answer             question and final answer, user id, session = chat id
├── anthropic.chat      query rewrite (follow-ups only)
├── hybrid-search       retriever span: query and the 50 candidates
├── rerank              the 5 documents the model sees, with scores
└── anthropic.chat      answer generation: prompt, output, tokens, latency
```

- **Tracing.** Langfuse's `@observe` decorator creates the trace and the retrieval spans, and OpenTelemetry instrumentation captures every Anthropic call. A chat's traces are grouped into one Langfuse session.
- **Logs.** Application logs go to stdout, which ECS sends to CloudWatch Logs.
- **Health checks.** A liveness endpoint for the load balancer and a readiness endpoint that checks the database. [→ Deployment](docs/deployment.md#health-checks)

## Tech stack

| Layer | Tools |
|---|---|
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS v4, shadcn/ui |
| **Backend** | Python 3.12, FastAPI (Server-Sent Events), SQLAlchemy 2, Alembic |
| **AI** | Anthropic `claude-haiku-5-5` (rewrite, answer), OpenAI `text-embedding-3-small` (embeddings), Cohere `rerank-v5.0-fast` (reranking) |
| **Data & auth** | Supabase (Postgres with pgvector and full-text search, Auth) |
| **Evals** | ranx (recall, nDCG), `claude-sonnet-5-5` as LLM judge |
| **Observability** | Langfuse (OpenTelemetry), CloudWatch Logs |
| **Infrastructure** | Docker (ARM64), AWS ECS Fargate, ALB, CloudFront, S3, ECR, Secrets Manager |
| **Tooling** | uv, pnpm, pytest, Ruff, ESLint, Prettier |

## Running locally

Requires Python 3.12 with [uv](https://docs.astral.sh/uv/), Node.js with [pnpm](https://pnpm.io/), a Supabase project, and OpenAI, Anthropic, Cohere and Langfuse keys in `backend/.env` and `frontend/.env.local` (see the `.env.example` files).

```bash
cd backend && uv sync
uv run alembic upgrade head              # tables and the hybrid_search function
uv run python -m ingest.load_documents   # embed and load the 3,633 abstracts (one-time)
uv run fastapi dev app/main.py           # API on http://localhost:8000
```

```bash
cd frontend && pnpm install && pnpm dev  # app on http://localhost:5173
```

Run `uv run pytest` for the offline test suite. The evals are in `backend/evals/` ([how to run them](docs/evals.md)).

## Limitations and next steps

- **Faithfulness at 75%.** Answers sometimes drop a study's population or add commentary about the evidence. Next: target those patterns in the generator prompt and measure each change on the eval set.
- **Small generation set, uncalibrated judge.** 20 questions catch regressions, and the judge isn't checked against human labels. Next: a larger set and a human-labelled sample to measure agreement.
- **No multi-turn evals.** Query rewriting and the use of history aren't measured. Next: scripted conversations in the generation eval.
- **No citations in the UI.** Answers are grounded, but users can't see which abstract supports which claim. Next: return sources with the stream and show them under each answer.
- **No CI or infrastructure-as-code.** Tests, linting, releases and AWS resources are handled by hand. Next: GitHub Actions for tests and deploys, and the infrastructure defined in code.

## Documentation

- [Architecture](docs/architecture.md): system design, request flow, retrieval and generation, data model and design decisions
- [Evals](docs/evals.md): retrieval and generation evals, datasets, metrics, results and failure analysis
- [Deployment](docs/deployment.md): AWS infrastructure, network, security, configuration and releases

## Data

The documents and eval data come from [NFCorpus](https://www.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/) (Boteva et al., *A Full-Text Learning to Rank Dataset for Medical Information Retrieval*, ECIR 2016), via the [BEIR](https://github.com/beir-cellar/beir) benchmark. NFCorpus is free to use for academic purposes and is not covered by this repo's MIT licence.

## License

[MIT](LICENSE) © 2026 Raees
