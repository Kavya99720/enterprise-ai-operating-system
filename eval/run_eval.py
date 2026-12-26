"""Retrieval and routing evaluation on fictional data.

Run it yourself from the repository root (virtual environment active):

    python eval/run_eval.py --split dev
    python eval/run_eval.py --split heldout --confirm-final --min-score 0.55

What is measured
  Retrieval  The real chunking, the real embedding model and the real
             retrieve_similar_chunks() against the test database. A "hit at
             k" means one of the first k retrieved chunks contains the
             labelled key phrase. No LLM is used.
  Routing    The real select_agent() against three fictional agents.

Development vs held-out
  Tune on --split dev only (the dev report prints a threshold sweep to help
  choose RETRIEVAL_MIN_SCORE). Run --split heldout once, at the very end,
  with the settings you chose. The script refuses to overwrite a held-out
  report that has already been produced unless you pass --force.
"""

import argparse
import random
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from common import (
    EVAL_DIR,
    PLACEHOLDER_MARKER,
    connect_test_database,
    ingest_documents,
    load_json,
    normalize_text,
    remove_stored_files,
)

TOP_K = 5
KS = (1, 3, 5)
RANDOM_TRIALS = 200
RANDOM_SEED = 0
LABELS = ("research", "planner", "execution", "none")
# The task title the frontend's question box uses (askRAG in
# frontend/src/App.jsx); the typed question becomes the task description.
QUESTION_BOX_TITLE = "RAG Question"


# ---------------------------------------------------------------- retrieval

def collect_retrieval_rows(db, questions, use_prefix):
    from app.services.rag_service import build_task_query
    from app.services.retrieval_service import retrieve_similar_chunks

    rows = []

    for item in questions:
        key = item["key_phrase"]
        key_norm = normalize_text(key) if key else None

        task = SimpleNamespace(
            title=QUESTION_BOX_TITLE,
            description=item["question"],
        )

        results = retrieve_similar_chunks(
            db,
            build_task_query(task),
            top_k=TOP_K,
            min_score=None,
            use_query_prefix=use_prefix,
        )

        ranked = [
            (
                bool(key_norm and key_norm in normalize_text(r["chunk"].content)),
                r["score"],
            )
            for r in results
        ]

        rows.append(
            {
                "id": item["id"],
                "answerable": key is not None,
                "ranked": ranked,
            }
        )

    return rows


def retrieval_metrics(rows, threshold):
    """hit@k, MRR for answerable questions; rejection for unanswerable."""
    answerable = [r for r in rows if r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]

    def kept(row):
        return [
            x for x in row["ranked"]
            if threshold is None or x[1] >= threshold
        ]

    hits = {k: 0 for k in KS}
    reciprocal = 0.0
    empty = 0

    for row in answerable:
        ranked = kept(row)

        if not ranked:
            empty += 1

        for k in KS:
            if any(hit for hit, _ in ranked[:k]):
                hits[k] += 1

        for position, (hit, _) in enumerate(ranked[:TOP_K], start=1):
            if hit:
                reciprocal += 1.0 / position
                break

    rejected = sum(1 for r in unanswerable if not kept(r))

    return {
        "n_answerable": len(answerable),
        "hits": hits,
        "mrr": reciprocal / len(answerable) if answerable else 0.0,
        "answerable_empty": empty,
        "n_unanswerable": len(unanswerable),
        "unanswerable_rejected": rejected,
    }


def random_baseline(questions, chunk_texts):
    """Expected hit@k and MRR if the chunks were ranked at random."""
    rng = random.Random(RANDOM_SEED)
    answerable = [q for q in questions if q["key_phrase"]]

    hits = {k: 0.0 for k in KS}
    reciprocal = 0.0

    for item in answerable:
        key = normalize_text(item["key_phrase"])
        flags = [key in text for text in chunk_texts]

        for _ in range(RANDOM_TRIALS):
            order = list(range(len(flags)))
            rng.shuffle(order)
            top = [flags[i] for i in order[:TOP_K]]

            for k in KS:
                if any(top[:k]):
                    hits[k] += 1.0 / RANDOM_TRIALS

            for position, hit in enumerate(top, start=1):
                if hit:
                    reciprocal += 1.0 / (RANDOM_TRIALS * position)
                    break

    n = len(answerable)

    return {
        "hits": {k: hits[k] for k in KS},
        "mrr": reciprocal / n if n else 0.0,
        "n": n,
    }


def pct(count, total):
    if not total:
        return "n/a"

    # The random baseline passes an expected (fractional) number of hits.
    shown = f"{count:.1f}" if isinstance(count, float) else count

    return f"{shown}/{total} ({count / total:.0%})"


def retrieval_table(title, metrics):
    n = metrics["n_answerable"]
    lines = [
        f"**{title}**",
        "",
        "| metric | value |",
        "|---|---|",
    ]

    for k in KS:
        lines.append(f"| hit@{k} | {pct(metrics['hits'][k], n)} |")

    lines.append(f"| MRR (top {TOP_K}) | {metrics['mrr']:.3f} |")

    if metrics["answerable_empty"]:
        lines.append(
            "| answerable questions left with no chunk after the cutoff | "
            f"{metrics['answerable_empty']}/{n} |"
        )

    lines.append(
        "| unanswerable questions with nothing retrieved (cutoff) | "
        f"{pct(metrics['unanswerable_rejected'], metrics['n_unanswerable'])} |"
    )

    lines.append("")

    return lines


def threshold_sweep(rows):
    scores = sorted(
        {
            round(r["ranked"][0][1], 3)
            for r in rows
            if r["ranked"]
        }
    )

    if len(scores) < 2:
        return []

    low, high = scores[0], scores[-1]
    steps = 12
    thresholds = [
        round(low + (high - low) * i / steps, 3)
        for i in range(steps + 1)
    ]

    lines = [
        "| min score | answerable with a hit in top 3 | answerable left empty | unanswerable with nothing retrieved |",
        "|---|---|---|---|",
    ]

    for t in thresholds:
        m = retrieval_metrics(rows, t)
        lines.append(
            f"| {t:.3f} | {pct(m['hits'][3], m['n_answerable'])} | "
            f"{m['answerable_empty']}/{m['n_answerable']} | "
            f"{pct(m['unanswerable_rejected'], m['n_unanswerable'])} |"
        )

    lines.append("")

    return lines


# ------------------------------------------------------------------ routing

class _Scalars:
    def __init__(self, items):
        self._items = items

    def all(self):
        return list(self._items)


class _FakeDB:
    """Just enough of a session for select_agent()."""

    def __init__(self, agents):
        self._agents = agents

    def scalar(self, *args, **kwargs):
        return None

    def scalars(self, *args, **kwargs):
        return _Scalars(self._agents)


def evaluate_routing(tasks, agent_defs):
    from app.services.agent_selector import select_agent

    agents = [
        SimpleNamespace(
            id=a["id"],
            name=a["name"],
            role=a["role"],
            capabilities=a["capabilities"],
            status=a["status"],
        )
        for a in agent_defs
    ]
    label_by_id = {a["id"]: a["label"] for a in agent_defs}
    db = _FakeDB(agents)

    results = []

    for item in tasks:
        task = SimpleNamespace(
            id=0,
            title=item["title"],
            description=item["description"] or None,
            agent_id=None,
        )
        agent = select_agent(db=db, task=task)
        predicted = label_by_id[agent.id] if agent else "none"
        results.append((item, predicted))

    return results


def routing_report(results):
    total = len(results)
    correct = sum(1 for item, p in results if p == item["label"])
    always_execution = sum(1 for item, _ in results if item["label"] == "execution")

    matrix = {t: {p: 0 for p in LABELS} for t in LABELS[:3]}

    for item, predicted in results:
        matrix[item["label"]][predicted] += 1

    lines = [
        "| metric | value |",
        "|---|---|",
        f"| keyword router accuracy | {pct(correct, total)} |",
        f"| baseline: always route to the execution agent | {pct(always_execution, total)} |",
        "",
        "Confusion matrix (rows = human label, columns = router choice):",
        "",
        "| label \\ predicted | " + " | ".join(LABELS) + " |",
        "|---|" + "---|" * len(LABELS),
    ]

    for true_label in LABELS[:3]:
        lines.append(
            f"| {true_label} | "
            + " | ".join(str(matrix[true_label][p]) for p in LABELS)
            + " |"
        )

    wrong = [(i, p) for i, p in results if p != i["label"]]

    lines += ["", "Misrouted tasks (for you to review, including the labels):", ""]

    if not wrong:
        lines.append("None.")
    else:
        lines += ["| id | task | human label | router | ambiguous |", "|---|---|---|---|---|"]
        for item, predicted in wrong:
            lines.append(
                f"| {item['id']} | {item['title']} | {item['label']} | "
                f"{predicted} | {'yes' if item.get('ambiguous') else ''} |"
            )

    lines.append("")

    return lines


# --------------------------------------------------------------------- main

def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--split", choices=["dev", "heldout"], required=True)
    parser.add_argument(
        "--min-score",
        type=float,
        default=None,
        help="Cutoff to report alongside the no-cutoff numbers "
        "(choose it on the dev split).",
    )
    parser.add_argument(
        "--confirm-final",
        action="store_true",
        help="Required for --split heldout: confirms this is the single "
        "final run.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing held-out report.",
    )
    args = parser.parse_args()

    out_path = EVAL_DIR / "results" / f"{args.split}.md"

    if args.split == "heldout":
        if not args.confirm_final:
            sys.exit(
                "The held-out set is meant to be run once, at the end, with "
                "no tuning afterwards. Re-run with --confirm-final if this "
                "is that run."
            )

        if (
            out_path.exists()
            and PLACEHOLDER_MARKER not in out_path.read_text(encoding="utf-8")
            and not args.force
        ):
            sys.exit(
                f"{out_path} already holds a held-out result. Running the "
                "held-out set again defeats its purpose. Use --force only "
                "if you accept that."
            )

    session_factory = connect_test_database()
    db = session_factory()

    from app.core.config import settings

    # Record what the app is configured with, then remove the cutoff so the
    # rankings are unfiltered. Cutoffs are applied by retrieval_metrics(), and
    # each prefix variant is requested explicitly.
    app_prefix = "on" if settings.USE_QUERY_PREFIX else "off"
    app_min_score = settings.RETRIEVAL_MIN_SCORE
    settings.RETRIEVAL_MIN_SCORE = None

    try:
        ingest_documents(db, EVAL_DIR / "data" / "documents")

        from app.models.document_chunk import DocumentChunk
        from app.services.embedding_service import MODEL_NAME
        from app.utils.document_chunking import (
            DEFAULT_CHUNK_OVERLAP,
            DEFAULT_CHUNK_SIZE,
        )

        chunk_texts = [
            normalize_text(c.content)
            for c in db.query(DocumentChunk).all()
        ]

        questions_all = load_json(f"data/retrieval_{args.split}.json")["questions"]

        # Data check: a labelled key phrase must exist in some chunk.
        problems = []
        questions = []

        for item in questions_all:
            key = item["key_phrase"]

            if key and not any(normalize_text(key) in t for t in chunk_texts):
                problems.append(item)
            else:
                questions.append(item)

        rows_without = collect_retrieval_rows(db, questions, use_prefix=False)
        rows_with = collect_retrieval_rows(db, questions, use_prefix=True)

        tasks = load_json(f"data/routing_{args.split}.json")["tasks"]
        agent_defs = load_json("data/agents.json")["agents"]
        routing = evaluate_routing(tasks, agent_defs)

    finally:
        remove_stored_files(db)
        db.close()

    lines = [
        f"Status: RUN on {datetime.now().strftime('%Y-%m-%d %H:%M')} "
        f"({args.split} split)",
        "",
        f"# Evaluation results: {args.split}",
        "",
        "Fictional data. No LLM was used. Numbers below were produced by "
        "`eval/run_eval.py` on the machine that ran it; nothing was "
        "estimated by hand.",
        "",
        "## Setup",
        "",
        f"- Embedding model: {MODEL_NAME}",
        f"- Chunking: {DEFAULT_CHUNK_SIZE} characters, {DEFAULT_CHUNK_OVERLAP} overlap",
        f"- Documents: 9 fictional files, {len(chunk_texts)} chunks",
        f"- Retrieval: top {TOP_K}, cosine similarity in a Python loop",
        f"- App configuration at run time: bge query prefix {app_prefix}, "
        f"RETRIEVAL_MIN_SCORE {app_min_score}",
        "- Hit definition: a retrieved chunk contains the labelled key phrase",
        f"- Search query: as the app builds it for the question box (title "
        f"\"{QUESTION_BOX_TITLE}\", a blank line, then the question)",
        f"- Questions evaluated: {len(questions)} "
        f"({sum(1 for q in questions if q['key_phrase'])} answerable, "
        f"{sum(1 for q in questions if not q['key_phrase'])} unanswerable)",
        f"- Random baseline: {RANDOM_TRIALS} shuffles per question, seed {RANDOM_SEED}",
        f"- Limitations: the corpus has only {len(chunk_texts)} chunks, so "
        f"top-{TOP_K} covers about {TOP_K / len(chunk_texts):.0%} of it and "
        f"hit@{TOP_K} is a weak signal, and the {args.split} set is small "
        f"({len(questions_all)} questions, {len(tasks)} tasks).",
        "",
    ]

    if problems:
        lines += [
            "## DATA PROBLEMS (excluded from the metrics)",
            "",
            "These labelled key phrases were not found in any chunk, so the "
            "questions cannot be scored. Fix the labels or the documents:",
            "",
        ]
        lines += [f"- {p['id']}: `{p['key_phrase']}`" for p in problems]
        lines.append("")

    baseline = random_baseline(questions, chunk_texts)

    lines += ["## Retrieval", ""]

    for title, rows in (
        ("Without the bge query prefix", rows_without),
        ("With the bge query prefix", rows_with),
    ):
        lines += retrieval_table(f"{title} (no score cutoff)", retrieval_metrics(rows, None))

        if args.min_score is not None:
            lines += retrieval_table(
                f"{title} (cutoff {args.min_score})",
                retrieval_metrics(rows, args.min_score),
            )

    lines += [
        "**Baseline: random chunk ranking**",
        "",
        "| metric | value |",
        "|---|---|",
    ]

    for k in KS:
        lines.append(f"| hit@{k} | {pct(baseline['hits'][k], baseline['n'])} |")

    lines += [f"| MRR (top {TOP_K}) | {baseline['mrr']:.3f} |", ""]

    if args.split == "dev":
        lines += [
            "### Score cutoff sweep (development set only)",
            "",
            "Use this to choose RETRIEVAL_MIN_SCORE, then do not change it "
            "after looking at the held-out result.",
            "",
            "Without the query prefix:",
            "",
        ]
        lines += threshold_sweep(rows_without)
        lines += ["With the query prefix:", ""]
        lines += threshold_sweep(rows_with)

    lines += ["## Routing", ""]
    lines += routing_report(routing)

    out_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
