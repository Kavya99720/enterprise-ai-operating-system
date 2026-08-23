import math

from sqlalchemy.orm import Session

from app.repositories.document_chunk_repository import get_all_chunks_with_embeddings
from app.services.embedding_service import generate_embedding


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
):
    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    query_embedding = generate_embedding(query)

    chunks = get_all_chunks_with_embeddings(db)

    scored_chunks = []

    for chunk in chunks:
        if chunk.embedding is None:
            continue

        score = cosine_similarity(
            query_embedding,
            chunk.embedding,
        )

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