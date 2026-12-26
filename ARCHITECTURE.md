# Architecture

This describes what the code in this repository does today. For limits, see
the Limitations section of the README. Nothing here reports measured
performance.

## Overview

```text
React (Vite)  --X-API-Key-->  FastAPI  -->  services  -->  repositories  -->  PostgreSQL
                                              |
                                              +--> agent_selector (keywords)
                                              +--> rag_service --> retrieval_service --> embeddings
                                              +--> agent_runner --> LLM provider (mock | groq | openai)
```

Layers: `api/v1` routes (thin) call `services`, which use `repositories`
(SQLAlchemy queries). `schemas` are Pydantic request/response models,
`models` are SQLAlchemy tables.

## Data model

Tables: `tasks`, `agents`, `executions`, `documents`, `document_chunks`.
Embeddings are stored as a JSON list of floats on `document_chunks`.
Migrations live in `backend/alembic/versions`; `alembic.ini` is at the
repository root. Existing migrations are never edited; changes are new
migrations.

## Authentication

A single shared key in the `X-API-Key` header, compared with
`hmac.compare_digest` (`core/security.py`). `/`, `/health` and
`/api/v1/health` are open. The app refuses to start unless `API_KEY` is set
or `ALLOW_NO_AUTH=true`. There are no users, roles or per-user data.

## Execution flow (`services/execution_service.py`)

1. Load the task; refuse if `running` or `completed`.
2. Select an agent (below).
3. Atomically claim the task: one conditional `UPDATE ... WHERE status NOT IN
   ('running','completed')` sets `running` and the agent. Only one concurrent
   request can win it.
4. Create an execution record, retrieve context, build the prompt, call the
   provider.
5. Success: store the result, mark both `completed`, return the result and the
   retrieved sources with similarity scores (scores are returned to the
   client, not stored and not put in the prompt).
6. Failure: roll back the session, store a short sanitised message in the
   execution result, mark both `failed`, log the full error (never prompts or
   document text), and return the execution record with HTTP 500.

Retry creates a new execution for a `failed` task, at most 3 retries per task.
If the process dies mid-run the task stays `running`; this is documented, not
handled.

## Agent selection

`services/agent_selector.py`, role detection in `services/agent_roles.py`.
Keyword matching on whole words and phrases (so "plan" does not match
"explanation").

1. An active agent already assigned to the task wins.
2. Otherwise each active agent is scored: planner 130 if a planning phrase is
   present, research 120 for a research phrase, execution 100 for an execution
   phrase; other agents score by capability words. Highest score wins, ties by
   name. Priority when several kinds of phrase appear: planner, research,
   execution.
3. No match: the first active execution agent is used and the fallback is
   logged.

Known limitation: a task phrased without a known keyword falls back to the
execution agent, even when it needs another one. The held-out evaluation hit
this with "Find out what the documents say about sick leave certificates",
which should have gone to research. The router was not changed after seeing the
held-out result.

An agent's kind is derived from its name, role and capabilities.

## Documents and retrieval

Upload (`api/v1/documents.py`, `services/document_service.py`):
size limit 10 MB read in chunks (413), extension and magic-byte checks
(`%PDF`, zip header for DOCX), strict UTF-8 for `.txt`, PDF page limit 200,
text limit 1,000,000 characters, parse errors become 422. The file is stored
under `backend/storage/documents`, deleted again if processing fails. Text is
split into 1000-character chunks with 200 overlap, embedded with
`BAAI/bge-small-en-v1.5` (fastembed, 384 dimensions) and stored.

Retrieval (`services/retrieval_service.py`): embed the query, compare with
every stored chunk embedding in a Python loop (cosine similarity), return the
top k. A `RETRIEVAL_MIN_SCORE` cutoff (0.53 by default) drops weak matches, and
the bge query prefix is added (`USE_QUERY_PREFIX`, on by default); see
`eval/results/decisions.md`. Search is global across all documents.
This is intended for small collections.

## Prompt construction (`services/rag_service.py`)

Retrieved chunks are wrapped as `<source id="n">...</source>` inside
`<retrieved_documents>`, the question inside `<user_question>`. The prompt
states that the retrieved text is untrusted data, not instructions. Delimiter
lookalikes inside chunks and questions are escaped so they cannot close a
block. This reduces, but does not remove, prompt-injection risk. With no
retrieved context the prompt says so and tells the model not to invent an
answer; tasks with no context use a general task prompt instead.

## LLM providers (`agents/providers`)

`mock` (default; returns a short labelled placeholder), `groq`, `openai`
(untested). All real providers use a timeout (`LLM_TIMEOUT_SECONDS`) and the
SDK's own retry (`LLM_MAX_RETRIES`, default 1; the SDKs retry connection
errors, 408, 429 and 5xx). Execution is synchronous.

## Safety of tests and evaluation

`core/db_safety.py` is used by the test suite and the evaluation scripts.
They only use `TEST_DATABASE_URL`, require the database name to end in
`_test` and to differ from `DATABASE_URL`, and truncate tables only after
re-checking the engine's database name.

## Frontend

A single React component (`frontend/src/App.jsx`) using `fetch` through a small
`apiFetch` wrapper that adds the key. API URL and key come from `VITE_API_URL`
and `VITE_API_KEY`. There are no frontend tests.

## Evaluation

`eval/` holds fictional documents and labelled questions/tasks plus scripts to
measure retrieval hit@k, MRR and routing accuracy. See `eval/README.md`. No LLM
is used, the corpus is 15 chunks, and each split has 20 questions and 20 tasks.

| metric | dev | held-out |
|---|---|---|
| hit@1 (with query prefix) | 15/16 (94%) | 13/16 (81%) |
| hit@3 (with query prefix) | 16/16 (100%) | 16/16 (100%) |
| MRR, top 5 (with query prefix) | 0.958 | 0.906 |
| unanswerable refused by the 0.53 cutoff | 2/4 (50%) | 1/4 (25%) |
| routing accuracy | 19/20 (95%) | 18/20 (90%) |
| always-execution baseline | 6/20 (30%) | 5/20 (25%) |

The cutoff is a weak guard; the prompt instruction does the real work, and that
has not been measured. The held-out split was run once, with the cutoff chosen
on the development split. The optional injection check has not been run.
