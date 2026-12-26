import math

from sqlalchemy.orm import Session

from app.core.config import settings
from app.repositories.document_chunk_repository import get_all_chunks_with_embeddings
from app.services.embedding_service import generate_embedding

# bge models are trained to embed search queries with this instruction.
# It is on by default (USE_QUERY_PREFIX); see eval/results/decisions.md.
BGE_QUERY_PREFIX = (
    "Represent this sentence for searching relevant passages: "
)


def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float],
) -> float:
    if len(vector_a) != len(vector_b):
        raise ValueError("Vectors must have the same dimension.")

    if not vector_a or not vector_b:
        raise ValueError("Vectors cannot be empty.")

    dot_product = sum(
        a * b
        for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(
        sum(a * a for a in vector_a)
    )

    magnitude_b = math.sqrt(
        sum(b * b for b in vector_b)
    )

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


def retrieve_similar_chunks(
    db: Session,
    query: str,
    top_k: int = 5,
    min_score: float | None = None,
    use_query_prefix: bool | None = None,
):
    """Return the top_k chunks by cosine similarity.

    This loads every chunk embedding and compares them in a Python loop. It
    is meant for small collections (dozens of documents), not for scale.

    min_score: drop chunks scoring below it. Defaults to
    settings.RETRIEVAL_MIN_SCORE (None means no cutoff).
    use_query_prefix: defaults to settings.USE_QUERY_PREFIX.
    """
    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if min_score is None:
        min_score = settings.RETRIEVAL_MIN_SCORE

    if use_query_prefix is None:
        use_query_prefix = settings.USE_QUERY_PREFIX

    query_text = f"{BGE_QUERY_PREFIX}{query}" if use_query_prefix else query

    query_embedding = generate_embedding(query_text)

    chunks = get_all_chunks_with_embeddings(db)

    scored_chunks = []

    for chunk in chunks:
        if chunk.embedding is None:
            continue

        score = cosine_similarity(
            query_embedding,
            chunk.embedding,
        )

        if min_score is not None and score < min_score:
            continue

        scored_chunks.append(
            {
                "chunk": chunk,
                "score": score,
            }
        )

    scored_chunks.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    return scored_chunks[:top_k]
