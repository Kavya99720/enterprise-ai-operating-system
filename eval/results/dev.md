Status: RUN on 2026-12-26 17:58 (dev split)

# Evaluation results: dev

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
- Limitations: the corpus has only 15 chunks, so top-5 covers about 33% of it and hit@5 is a weak signal, and the dev set is small (20 questions, 20 tasks).

## Retrieval

**Without the bge query prefix (no score cutoff)**

| metric | value |
|---|---|
| hit@1 | 15/16 (94%) |
| hit@3 | 16/16 (100%) |
| hit@5 | 16/16 (100%) |
| MRR (top 5) | 0.958 |
| unanswerable questions with nothing retrieved (cutoff) | 0/4 (0%) |

**With the bge query prefix (no score cutoff)**

| metric | value |
|---|---|
| hit@1 | 15/16 (94%) |
| hit@3 | 16/16 (100%) |
| hit@5 | 16/16 (100%) |
| MRR (top 5) | 0.958 |
| unanswerable questions with nothing retrieved (cutoff) | 0/4 (0%) |

**Baseline: random chunk ranking**

| metric | value |
|---|---|
| hit@1 | 1.1/16 (7%) |
| hit@3 | 3.4/16 (21%) |
| hit@5 | 5.5/16 (35%) |
| MRR (top 5) | 0.158 |

### Score cutoff sweep (development set only)

Use this to choose RETRIEVAL_MIN_SCORE, then do not change it after looking at the held-out result.

Without the query prefix:

| min score | answerable with a hit in top 3 | answerable left empty | unanswerable with nothing retrieved |
|---|---|---|---|
| 0.534 | 16/16 (100%) | 0/16 | 1/4 (25%) |
| 0.555 | 16/16 (100%) | 0/16 | 1/4 (25%) |
| 0.577 | 16/16 (100%) | 0/16 | 2/4 (50%) |
| 0.598 | 16/16 (100%) | 0/16 | 3/4 (75%) |
| 0.620 | 14/16 (88%) | 1/16 | 3/4 (75%) |
| 0.641 | 14/16 (88%) | 1/16 | 3/4 (75%) |
| 0.663 | 12/16 (75%) | 4/16 | 3/4 (75%) |
| 0.684 | 11/16 (69%) | 5/16 | 4/4 (100%) |
| 0.705 | 8/16 (50%) | 8/16 | 4/4 (100%) |
| 0.727 | 6/16 (38%) | 10/16 | 4/4 (100%) |
| 0.748 | 5/16 (31%) | 11/16 | 4/4 (100%) |
| 0.770 | 4/16 (25%) | 12/16 | 4/4 (100%) |
| 0.791 | 0/16 (0%) | 16/16 | 4/4 (100%) |

With the query prefix:

| min score | answerable with a hit in top 3 | answerable left empty | unanswerable with nothing retrieved |
|---|---|---|---|
| 0.483 | 16/16 (100%) | 0/16 | 0/4 (0%) |
| 0.507 | 16/16 (100%) | 0/16 | 1/4 (25%) |
| 0.530 | 16/16 (100%) | 0/16 | 2/4 (50%) |
| 0.554 | 16/16 (100%) | 0/16 | 3/4 (75%) |
| 0.577 | 14/16 (88%) | 1/16 | 3/4 (75%) |
| 0.601 | 13/16 (81%) | 3/16 | 3/4 (75%) |
| 0.625 | 12/16 (75%) | 4/16 | 3/4 (75%) |
| 0.648 | 11/16 (69%) | 5/16 | 4/4 (100%) |
| 0.672 | 8/16 (50%) | 8/16 | 4/4 (100%) |
| 0.695 | 7/16 (44%) | 9/16 | 4/4 (100%) |
| 0.719 | 4/16 (25%) | 12/16 | 4/4 (100%) |
| 0.742 | 3/16 (19%) | 13/16 | 4/4 (100%) |
| 0.766 | 1/16 (6%) | 15/16 | 4/4 (100%) |

## Routing

| metric | value |
|---|---|
| keyword router accuracy | 19/20 (95%) |
| baseline: always route to the execution agent | 6/20 (30%) |

Confusion matrix (rows = human label, columns = router choice):

| label \ predicted | research | planner | execution | none |
|---|---|---|---|---|
| research | 7 | 0 | 0 | 0 |
| planner | 0 | 7 | 0 | 0 |
| execution | 0 | 1 | 5 | 0 |

Misrouted tasks (for you to review, including the labels):

| id | task | human label | router | ambiguous |
|---|---|---|---|---|
| RD20 | Evaluate whether the research findings support the new strategy | execution | planner | yes |
