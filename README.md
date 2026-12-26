# Enterprise AI Operating System

[![CI](https://github.com/Kavya99720/enterprise-ai-operating-system/actions/workflows/ci.yml/badge.svg)](https://github.com/Kavya99720/enterprise-ai-operating-system/actions/workflows/ci.yml)

A portfolio project: a FastAPI + React app for creating tasks, assigning them
to "agents", running them through an LLM, and answering questions from
uploaded documents (retrieval-augmented generation, RAG). It is built to be
run locally and read, not deployed.

CI status: the workflow file exists but has **not yet run**; the badge shows
nothing until it does.

## What it does

- **Tasks and agents**: CRUD over a PostgreSQL database.
- **Agent selection**: a task is routed to an agent by keyword matching
  (see [ARCHITECTURE.md](ARCHITECTURE.md#agent-selection)). It is not a
  learned or semantic router.
- **Execution**: running a task builds a prompt, calls the configured LLM
  provider (`mock` by default, `groq` supported, `openai` untested) and
  records an execution with its result. Failed executions can be retried up
  to 3 times.
- **Documents and RAG**: upload TXT, PDF or DOCX; text is split into chunks,
  embedded with `BAAI/bge-small-en-v1.5` (fastembed), and the most similar
  chunks are put into the prompt as context.
- **Frontend**: one React page (Vite) for tasks, agents, executions,
  documents and a question box.

## Limitations (read before relying on anything)

- **No user accounts.** One shared `X-API-Key` header. A key placed in the
  frontend build (`VITE_API_KEY`) is visible to anyone who can load the page,
  so this is for local use only. The backend refuses to start unless
  `API_KEY` is set or `ALLOW_NO_AUTH=true`.
- **Only trusted users** should create tasks and agents; their text goes into
  prompts unchecked.
- **Prompt injection is reduced, not solved.** Retrieved text is wrapped in
  delimiters, labelled as data rather than instructions, and delimiter
  lookalikes are escaped. A model can still be talked into ignoring this.
  `eval/run_injection_check.py` is a small smoke test.
- **Retrieval does not scale.** Every chunk embedding is loaded and compared
  in a Python loop; embeddings are stored in a JSON column. Fine for dozens of
  documents, not for thousands. There is no pgvector.
- **Routing is keyword matching** with a fixed priority (planner, then
  research, then execution) and a silent-by-default fallback to the execution
  agent (it is logged).
- **The keyword router fails on phrasing it has no keyword for** and falls back
  to the execution agent. On the held-out set, "Find out what the documents say
  about sick leave certificates" should have gone to research and did not.
- **Little has been measured.** Retrieval and routing were evaluated on small
  fictional sets with no LLM (see [Evaluation](#evaluation)). Answer quality has
  not been measured, and the optional injection check has not been run.
- A task left in `running` by a crashed process stays `running`; there is no
  timeout recovery.
- Uploads are limited (10 MB, 200 PDF pages, 1,000,000 characters) but the web
  framework may spool an upload to a temporary file before the limit applies.
- The Docker files and CI workflow have never been run.

## Quickstart (Windows, PowerShell)

Prerequisites: Python 3.13, PostgreSQL, Node.js (current LTS), Git.

```powershell
# 1. Virtual environment and dependencies (from the repository root)
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# 2. Two databases: your app database and a throwaway test database
psql -U postgres -c "CREATE DATABASE enterprise_ai_os;"
psql -U postgres -c "CREATE DATABASE enterprise_ai_os_test;"

# 3. Configuration: copy the example, then edit the copy
Copy-Item .env.example .env       # set passwords, API_KEY, TEST_DATABASE_URL
# A password containing @ or other special characters must be URL-encoded in
# the database URLs (for example @ becomes %40). The driver is psycopg 3;
# a plain postgresql:// URL is accepted and uses it.

# 4. Schema for the app database
alembic upgrade head

# 5. Backend (http://127.0.0.1:8000, docs at /docs)
$env:PYTHONPATH = "backend"
uvicorn backend.main:app --reload
```

Frontend, in a second terminal:

```powershell
cd frontend
Copy-Item .env.example .env.local   # VITE_API_KEY must equal the backend API_KEY
npm install
npm run dev                          # http://localhost:5173
```

`LLM_PROVIDER=mock` (the default) returns a short placeholder labelled
`[MOCK LLM]`. Set `LLM_PROVIDER=groq` and `GROQ_API_KEY` for real answers.

## Tests

```powershell
python -m pytest
```

The tests **delete all data** in the database named by `TEST_DATABASE_URL`.
They refuse to run unless that variable is set, differs from `DATABASE_URL`,
and its database name ends in `_test`. The application is pointed at the test
database for the whole run, and the schema is built with `alembic upgrade
head`. Tests use the mock LLM and a fake embedding model, so they need no
network or API keys. Test results are not recorded in this repository.

## Evaluation

A small retrieval and routing evaluation on fictional data, with a
development split and a held-out split, is in [eval/](eval/README.md). The data
is fictional, no LLM is used, the corpus is 15 chunks, and each split has only
20 questions and 20 tasks. The cutoff was chosen on the development split, and
the held-out split was run once with it. Full reports:
[dev](eval/results/dev.md), [held-out](eval/results/heldout.md).

Retrieval, with the bge query prefix:

| metric | dev | held-out |
|---|---|---|
| hit@1 | 15/16 (94%) | 13/16 (81%) |
| hit@3 | 16/16 (100%) | 16/16 (100%) |
| hit@5 | 16/16 (100%) | 16/16 (100%) |
| MRR (top 5) | 0.958 | 0.906 |
| random baseline hit@1 | 1.1/16 (7%) | 0.9/16 (6%) |
| random baseline hit@3 | 3.4/16 (21%) | 3.0/16 (19%) |
| random baseline MRR | 0.158 | 0.141 |
| unanswerable questions refused by the 0.53 cutoff | 2/4 (50%) | 1/4 (25%) |

The cutoff is a **weak guard**. For unanswerable questions that get past it, the
prompt instruction does the real work, and that has **not been measured**.

Routing:

| metric | dev | held-out |
|---|---|---|
| keyword router accuracy | 19/20 (95%) | 18/20 (90%) |
| baseline: always route to execution | 6/20 (30%) | 5/20 (25%) |

The two held-out misses:

- **RH01**, "Find out what the documents say about sick leave certificates": a
  real keyword-router failure. No keyword matched, so it fell back to execution.
- **RH20**, "Summarize the plan for the depot opening": marked ambiguous. Its
  label was changed from execution to research before the run, for consistency,
  and the router still got it wrong.

The router was not changed after seeing the held-out result. The reasons for the
retrieval settings are in
[eval/results/decisions.md](eval/results/decisions.md).

The optional injection check (`eval/run_injection_check.py`) has **not been
run**.

## Docker (not yet run)

`Dockerfile`, `frontend/Dockerfile` and `docker-compose.yml` start the
backend, frontend and their own PostgreSQL container. They have never been
built or started. See the comments at the top of `docker-compose.yml`.

## Repository layout

```text
backend/app/   api/ (routes), services/, repositories/, models/, schemas/,
               agents/ (LLM providers), core/ (config, auth, db safety), utils/
backend/alembic/   migrations (alembic.ini is in the repository root)
backend/tests/     pytest suite
frontend/          React + Vite app
eval/              evaluation data and scripts
```

More detail: [ARCHITECTURE.md](ARCHITECTURE.md). Original planning notes:
[PROJECT_PLAN.md](PROJECT_PLAN.md) (a plan, not a description of the code).
