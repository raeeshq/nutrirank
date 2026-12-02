# Evals

How NutriRank measures answer quality, what the results are, and what they show.

A RAG answer can go wrong in two places: the right documents never reach the model (**retrieval**), or the model misuses the documents it gets (**generation**). Each has its own eval, so a regression points to the stage that caused it.

| Eval | What it checks | How | Result |
|---|---|---|---|
| [Retrieval](#retrieval) | Hybrid search finds the relevant documents, and the reranker puts them in the top 5 | 323 NFCorpus queries with graded relevance judgments, scored with recall and nDCG | Hybrid recall@50 **0.293** · nDCG@5 **0.381 → 0.440** after reranking |
| [Generation](#generation) | Answers stick to the documents and address the question | 20 hand-written questions, graded Pass/Fail by an LLM judge | Faithfulness **15/20** · Relevance **20/20** |

Both evals run the real pipeline code (`app/retrieval`, `app/generation`) with the settings in `app/core/config.py`, against the documents in the database, so they measure what the app actually does.

## Retrieval

### Dataset

[NFCorpus](https://www.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/) (test split, from the [BEIR](https://github.com/beir-cellar/beir) benchmark) pairs plain-language nutrition questions with the medical research abstracts that answer them.

| | Count | File |
|---|---|---|
| Documents | 3,633 abstracts | `data/corpus.parquet` (the same corpus the app serves) |
| Queries | 323 | `backend/evals/retrieval/data/queries.parquet` |
| Relevance judgments | 12,334 (11,758 relevant, 576 highly relevant) | `backend/evals/retrieval/data/qrels.parquet` |

The queries are titles of NutritionFacts.org articles, such as *"Do Cholesterol Statin Drugs Cause Breast Cancer?"*, the kind of question a user would ask. Each query has a median of 16 relevant documents, and some have hundreds.

### Metrics

The pipeline has two retrieval stages, and each is scored on what it is for:

| Stage | Metric | Question it answers |
|---|---|---|
| Hybrid search (top 50) | **recall@50** | What share of the relevant documents are among the 50 candidates passed to the reranker? The reranker can't recover a document that isn't there. |
| Hybrid search (top 5) | **nDCG@5** (baseline) | How good would the top 5 be with no reranker? |
| Reranker (top 5) | **nDCG@5** | How good are the 5 documents the model actually sees? Highly relevant documents count more, and higher positions count more. |

`k` values come from the app's settings (`top_k=50`, `top_n=5`), so the eval follows any change to them. Scoring uses [ranx](https://github.com/AmenRa/ranx), and a query that returns nothing scores 0.

Recall@50 can't reach 1.0 on this dataset: 61 of the 323 queries have more than 50 relevant documents. A perfect search would score **0.92**.

### Results

Run on all 323 queries with `rerank-v5.0-fast`, `text-embedding-3-small` (1536 dimensions), `top_k=50`, `top_n=5`:

| Stage | Metric | Score |
|---|---|---|
| Hybrid search | recall@50 | **0.293** (best possible: 0.92) |
| Hybrid search | nDCG@5 (no reranking) | **0.381** |
| Hybrid search + reranker | nDCG@5 | **0.440** |

- **Reranking improves what the model sees.** nDCG@5 rises from 0.381 to 0.440 (+0.059, about 15% relative) when Cohere reorders the 50 candidates. The top 5 is the only part of retrieval that reaches the model, so this gain shows up directly in answers.
- **Recall is the bottleneck.** Hybrid search finds 29% of the judged-relevant documents in its top 50, against a ceiling of 92%. The reranker can only reorder what search returns, so improving recall is the clearest way to raise the final score.
- **Read the absolute numbers with care.** NFCorpus judgments are dense and graded by citation: "highly relevant" documents are cited directly by the article, and plain "relevant" ones only indirectly. Many judged documents are therefore loosely related to the question, which keeps scores on this dataset low for every system. The numbers are most useful for comparing settings against each other on the same set.

Next experiments: a larger `top_k` (more candidates for the reranker, at a higher rerank cost), different full-text and semantic weights in `hybrid_search`, and a larger embedding model.

### Running it

From `backend/evals/retrieval/` (needs `DATABASE_URL`, `OPENAI_API_KEY`, `COHERE_API_KEY` and the Langfuse keys in `backend/.env`, with tracing turned off during the run):

```bash
uv run evaluate.py              # all 323 queries
uv run evaluate.py --limit 50   # first 50, for a quick check
```

Each query makes one embedding call and one rerank call. **Cohere trial keys allow 10 rerank calls per minute** (and 1,000 per month), so a full run on a trial key needs the calls spaced out (about 6.5s apart, ~37 minutes in total). With a production key, it takes a few minutes.

## Generation

### Question set

`backend/evals/generation/queries.json` has 20 questions written to look like real users rather than benchmark queries:

- **16 answerable** questions about topics in the corpus, in different styles: short and informal (*"green tea good for blood vessels?"*), personal context (*"I have type 2 diabetes. Will fish oil supplements help…"*), myth checks (*"Is dark chocolate actually good for your heart or is that a myth?"*) and two-part questions.
- **4 out-of-scope** questions the corpus can't answer (protein powder brands, a vegan lasagna recipe, running shoes, personal trainer prices). These check that the assistant says it doesn't know instead of answering from general knowledge.

Each question runs through the real pipeline with no chat history: hybrid search, reranking, then generation.

### LLM judge

A stronger model, `claude-sonnet-5-5`, grades each answer. It returns a structured verdict (`reasoning`, then `Pass`/`Fail`), parsed with a Pydantic schema. The reasoning comes first so the verdict follows from it. Prompts are in `backend/evals/generation/prompts/`.

| Metric | The judge sees | Pass when | Fails on |
|---|---|---|---|
| **Faithfulness** | The 5 retrieved documents and the answer | Every claim is supported by the documents, and the conditions, limits and exceptions it depends on are kept | **Hallucination** (a fact not in the documents), **omission** (dropping a detail that changes the meaning), **misinterpretation** (overstating, reversing or changing a finding) |
| **Relevance** | The question, whether it is answerable, and the answer | The answer responds directly to what was asked | Answering a different question, burying the answer, or saying "I couldn't find it" for an answerable question |

The judge grades against the retrieved documents only, not real-world truth. A correct fact that isn't in the documents still fails faithfulness, because the assistant promises to answer from its sources.

Binary Pass/Fail with a written reason is easier to check by hand than a 1–10 score, and each failure says exactly what went wrong.

### Results

Run on all 20 questions with `claude-haiku-5-5` (effort `low`) as the generator:

| Metric | Result |
|---|---|
| Faithfulness | **15 / 20** (75%) |
| Relevance | **20 / 20** (100%) |

The full run took about 4 minutes.

**Relevance holds across the set.** Every answer addresses the question, including the 4 out-of-scope ones. (The relevance judge lets an out-of-scope answer pass either way; whether it invented anything is the faithfulness judge's job.)

**Faithfulness is where answers fail.** None of the 5 failures invents a number or a study result. They are about precision: details from the documents that were dropped, merged or stretched, plus a few added remarks the documents don't support.

| Question | What went wrong | Type |
|---|---|---|
| *Do eggs raise cholesterol?* | Grouped an elderly study under "no significant effect" even though it found significant LDL and HDL increases (only the ratios were unchanged). Left out that the participants were healthy adults with diabetes and heart disease excluded. | Misinterpretation, omission |
| *If I cook broccoli, is there a way to keep sulforaphane from being lost?* | Said daikon was added to thawed broccoli; the study added it to frozen broccoli that then thawed. Added the inference that the result might not apply to cooked broccoli, and that raw gives "the most". | Misinterpretation, unsupported claim |
| *My mom has Alzheimer's… Could turmeric help?* | Cited a curry study as support without saying its participants were *nondemented* elderly, and turned "MMSE scores" into "memory test scores". Added that the review "does not recommend them as a replacement". | Omission, unsupported claim |
| *I have type 2 diabetes. Will fish oil help my blood sugar or cholesterol?* | Got every number right, but said the effect was strongest in people with high triglycerides and at high doses only for triglycerides. The documents say the same about the LDL rise. | Omission |
| *Does a low-fiber diet cause diverticulosis?* | A "Limitations" section judged the evidence ("older or reviews", differing "quality", "the most direct test") in ways the documents don't support, and miscounted the supporting documents. | Unsupported claim |

Three patterns show up:

1. **Lost qualifiers.** Who was studied (healthy, nondemented, high triglycerides) is the detail most often dropped, and it is the one that decides whether a finding applies to the user. This happens even though the generator prompt asks for conditions and limits.
2. **Commentary about the evidence.** When the model writes its own caveats or rates the evidence, it adds judgments (older, lower quality, most direct) that no document makes.
3. **Merging studies.** Summarizing several studies in one sentence blurs which result came from which study.

These point to concrete next changes: ask the generator to name each study's population when it reports a finding, forbid judging evidence quality unless a document does, and compare a higher `effort` setting. The eval set exists to measure exactly these changes.

The judge is strict. Some failures (fish oil, broccoli) are small next to the overall answer, but each is a detail a careful reader would want right, so they stay counted as failures.

### Running it

From `backend/evals/generation/` (needs every key in `backend/.env`):

```bash
uv run evaluate.py
```

It prints the pass counts, then each failure with the judge's reasoning.

## Limitations

- **Small generation set.** 20 questions catch regressions and show failure patterns, but one question changes the score by 5 points.
- **The judge isn't calibrated against people.** Verdicts come from one model, and there are no human-labelled answers to measure how often it agrees with a person.
- **No multi-turn evals.** Both evals send single questions with no history, so the query rewriter and the use of chat history aren't measured.
- **Faithfulness is judged against the 5 reranked documents only.** A good answer built on poor retrieval can still pass. Retrieval quality is measured separately.
- **Manual runs.** The evals cost API calls and run by hand when prompts, models or retrieval settings change, not in CI.

## Next steps

- Iterate on the generator prompt using the failure patterns above, and track faithfulness across versions.
- Grow the generation set to 50–100 questions, including multi-turn conversations that exercise the query rewriter.
- Label a sample of answers by hand to measure how often the judge agrees with a person.
- Compare retrieval settings (`top_k`, `top_n`, full-text and semantic weights, reranker model) on the retrieval eval.
- Log eval runs to Langfuse datasets so results can be compared over time.
