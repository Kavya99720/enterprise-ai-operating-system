Status: RUN on 2026-12-26 17:59 (heldout split)

# Evaluation results: heldout

Fictional data. No LLM was used. Numbers below were produced by `eval/run_eval.py` on the machine that ran it; nothing was estimated by hand.

## Setup

- Embedding model: BAAI/bge-small-en-v1.5
- Chunking: 1000 characters, 200 overlap
- Documents: 9 fictional files, 15 chunks
- Retrieval: top 5, cosine similarity in a Python loop
- App configuration at run time: bge query prefix on, RETRIEVAL_MIN_SCORE 0.53
- Hit definition: a retrieved chunk contains the labelled key phrase
- Search query: as the app builds it for the question box (title "RAG Question", a blank line, then the question)
- Questions evaluated: 20 (16 answerable, 4 unanswerable)
- Random baseline: 200 shuffles per question, seed 0
- Limitations: the corpus has only 15 chunks, so top-5 covers about 33% of it and hit@5 is a weak signal, and the heldout set is small (20 questions, 20 tasks).

## Retrieval

**Without the bge query prefix (no score cutoff)**

| metric | value |
|---|---|
| hit@1 | 12/16 (75%) |
| hit@3 | 16/16 (100%) |
| hit@5 | 16/16 (100%) |
| MRR (top 5) | 0.865 |
| unanswerable questions with nothing retrieved (cutoff) | 0/4 (0%) |

**Without the bge query prefix (cutoff 0.53)**

| metric | value |
|---|---|
| hit@1 | 12/16 (75%) |
| hit@3 | 16/16 (100%) |
| hit@5 | 16/16 (100%) |
| MRR (top 5) | 0.865 |
| unanswerable questions with nothing retrieved (cutoff) | 1/4 (25%) |

**With the bge query prefix (no score cutoff)**

| metric | value |
|---|---|
| hit@1 | 13/16 (81%) |
| hit@3 | 16/16 (100%) |
| hit@5 | 16/16 (100%) |
| MRR (top 5) | 0.906 |
| unanswerable questions with nothing retrieved (cutoff) | 0/4 (0%) |

**With the bge query prefix (cutoff 0.53)**

| metric | value |
|---|---|
| hit@1 | 13/16 (81%) |
| hit@3 | 16/16 (100%) |
| hit@5 | 16/16 (100%) |
| MRR (top 5) | 0.906 |
| unanswerable questions with nothing retrieved (cutoff) | 1/4 (25%) |

**Baseline: random chunk ranking**

| metric | value |
|---|---|
| hit@1 | 0.9/16 (6%) |
| hit@3 | 3.0/16 (19%) |
| hit@5 | 5.1/16 (32%) |
| MRR (top 5) | 0.141 |

## Routing

| metric | value |
|---|---|
| keyword router accuracy | 18/20 (90%) |
| baseline: always route to the execution agent | 5/20 (25%) |

Confusion matrix (rows = human label, columns = router choice):

| label \ predicted | research | planner | execution | none |
|---|---|---|---|---|
| research | 6 | 1 | 1 | 0 |
| planner | 0 | 7 | 0 | 0 |
| execution | 0 | 0 | 5 | 0 |

Misrouted tasks (for you to review, including the labels):

| id | task | human label | router | ambiguous |
|---|---|---|---|---|
| RH01 | Find out what the documents say about sick leave certificates | research | execution |  |
| RH20 | Summarize the plan for the depot opening | research | planner | yes |
