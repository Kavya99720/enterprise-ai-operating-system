# Retrieval settings chosen on the development split

Written by hand. `run_eval.py` does not overwrite this file. The numbers come
from [dev.md](dev.md) and [heldout.md](heldout.md).

Defaults: bge query prefix **on** (`USE_QUERY_PREFIX=true`) and
`RETRIEVAL_MIN_SCORE=0.53`.

## Query prefix: on

It is the documented way to use this embedding model for search queries. The
current development report does not separate the two variants: hit@1 is 15/16
both with and without the prefix. An earlier development run, which searched
with the bare question, slightly favoured the prefix.

| hit@1 | dev | held-out |
|---|---|---|
| with the prefix | 15/16 (94%) | 13/16 (81%) |
| without the prefix | 15/16 (94%) | 12/16 (75%) |

The held-out difference is one question. It was not used to choose the setting
and does not show that the prefix is better.

## Cutoff: 0.53

It was chosen on the development split, using that earlier run. The evaluation
was then changed to search as the app's question box does, and the value was
kept.

| with the prefix, cutoff 0.53 | dev | held-out |
|---|---|---|
| answerable questions with a hit in the top 3 | 16/16 (100%) | 16/16 (100%) |
| unanswerable questions with nothing retrieved | 2/4 (50%) | 1/4 (25%) |

The development figures are the 0.530 row of the sweep. That sweep also shows a
higher value, 0.554, keeping 16/16 and refusing 3/4, so 0.53 is not the best
point in the current development data. It was not changed.

The cutoff is a **weak guard**. For unanswerable questions that get past it,
chunks still reach the model, and the prompt instruction (say so if the context
does not contain the answer) does the real work. `run_eval.py` uses no LLM, so
how well the model follows that instruction has **not been measured**.

## How much to trust this

- Fictional data. Each split has 20 questions and 20 tasks.
- The corpus is 15 chunks, so the top 5 covers about 33% of it.
- The held-out split was run once. Do not tune against it.
- The evaluation searches as the question box does ("RAG Question", a blank
  line, then the question). Other tasks are searched with their own title and
  description, which the cutoff was not tuned or tested on.
- The value applies to this embedding model and these documents. Re-tune it if
  either changes.
