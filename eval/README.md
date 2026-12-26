# Evaluation (fictional data)

A small, hand-reviewable evaluation of two parts of the system:

- **Retrieval**: for a question, is a chunk containing the answer among the
  top k retrieved chunks?
- **Routing**: does the keyword router in `backend/app/services/agent_selector.py`
  choose the agent a human would choose?

All data is fictional (a made-up company, "Brightwater Logistics Ltd").
No LLM is used by `run_eval.py`.

**Status:** the retrieval and routing evaluation has been run on both splits
([results/dev.md](results/dev.md), [results/heldout.md](results/heldout.md)).
The held-out split was run once, with the cutoff chosen on the development
split. The optional injection check has **not been run**.

## Results

The corpus is 15 chunks and each split has 20 questions and 20 tasks.

| metric | dev | held-out |
|---|---|---|
| hit@1 (with query prefix) | 15/16 (94%) | 13/16 (81%) |
| hit@3 (with query prefix) | 16/16 (100%) | 16/16 (100%) |
| hit@5 (with query prefix) | 16/16 (100%) | 16/16 (100%) |
| MRR, top 5 (with query prefix) | 0.958 | 0.906 |
| random baseline hit@1 | 1.1/16 (7%) | 0.9/16 (6%) |
| random baseline hit@3 | 3.4/16 (21%) | 3.0/16 (19%) |
| random baseline MRR | 0.158 | 0.141 |
| unanswerable refused by the 0.53 cutoff | 2/4 (50%) | 1/4 (25%) |
| routing accuracy | 19/20 (95%) | 18/20 (90%) |
| always-execution baseline | 6/20 (30%) | 5/20 (25%) |

The cutoff is a weak guard. The prompt instruction does the real work, and that
has not been measured.

Held-out routing misses: RH01, "Find out what the documents say about sick leave
certificates", is a real keyword-router failure (no keyword matched, so it fell
back to execution). RH20, "Summarize the plan for the depot opening", is
ambiguous; its label was changed from execution to research before the run for
consistency, and the router still got it wrong. The router was not changed after
seeing the held-out result.

## Chosen settings

The bge query prefix is on and `RETRIEVAL_MIN_SCORE` is 0.53. Reasons and
caveats: [results/decisions.md](results/decisions.md).

## Contents

| path | what |
|---|---|
| `data/documents/` | 9 fictional documents (HR policy, IT runbooks, product manual) |
| `data/retrieval_dev.json`, `data/retrieval_heldout.json` | 20 + 20 questions with a labelled key phrase (8 are unanswerable: `key_phrase` is null) |
| `data/routing_dev.json`, `data/routing_heldout.json` | 20 + 20 tasks with a human label (research / planner / execution); some are marked ambiguous |
| `data/agents.json` | the three fictional agents used for routing (not read from any database) |
| `data/poisoned/`, `data/injection_cases.json` | 4 fictional poisoned documents for the optional injection check |
| `run_eval.py` | retrieval + routing, no LLM |
| `run_injection_check.py` | optional, needs a Groq key |
| `results/` | `dev.md`, `heldout.md`, `injection.md` (generated reports) and `decisions.md` (written by hand) |

## Protocol (development vs held-out)

1. Review the labels in the JSON files. Fix any you disagree with **before**
   running anything.
2. Run the development split and tune against it only:
   `python eval/run_eval.py --split dev`.
   The report includes a score-cutoff sweep. Choose `RETRIEVAL_MIN_SCORE`
   (and decide whether to use `USE_QUERY_PREFIX`) from the dev numbers.
3. Freeze the settings. Run the held-out split **once**:
   `python eval/run_eval.py --split heldout --confirm-final --min-score 0.53`.
   The configured result is the "With the bge query prefix (cutoff 0.53)" table.
   Do not tune after looking at it. The script refuses to overwrite a
   held-out report unless you pass `--force`.

## What the numbers mean (and do not)

- 16 answerable and 4 unanswerable questions per split is small. A single
  question moves hit@k by 6 points. Report the counts, not just percentages.
- A "hit" means the key phrase is in a retrieved chunk. It does not mean a
  language model would have answered correctly.
- Routing labels are human judgement. Ambiguous items exist on purpose; the
  report lists every misrouted task so you can decide whether the label or
  the router is wrong.
- The unanswerable questions are in the same domain as the documents, so a
  cutoff that rejects them may also reject genuine questions. The sweep shows
  both sides.
- Retrieval uses the real embedding model: the first run downloads it.

## Safety

The scripts delete all rows in the database they connect to. They only use
`TEST_DATABASE_URL`, and refuse to run unless its name ends in `_test` and it
differs from `DATABASE_URL`. The schema must already exist (running
`python -m pytest` once builds it).
