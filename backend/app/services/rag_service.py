from sqlalchemy.orm import Session

from app.services.retrieval_service import retrieve_similar_chunks


def build_context(
    db: Session,
    query: str,
    top_k: int = 5,
) -> str:
    results = retrieve_similar_chunks(
        db=db,
        query=query,
        top_k=top_k,
    )

    if not results:
        return ""

    context_parts = []

    for index, result in enumerate(results, start=1):
        chunk = result["chunk"]
        score = result["score"]

        context_parts.append(
            f"[Source {index} | Similarity: {score:.4f}]\n"
            f"{chunk.content}"
        )

    return "\n\n".join(context_parts)


def build_rag_prompt(
    question: str,
    context: str,
) -> str:
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    context = context.strip() if context else ""

    if context:
        context_section = context
        availability_instruction = (
            "If the context does not contain enough information to answer "
            "the question, explicitly state that the answer cannot be "
            "determined from the provided context."
        )
    else:
        context_section = "[No relevant context was retrieved.]"
        availability_instruction = (
            "The provided context contains no relevant information. "
            "State that the answer cannot be determined from the provided "
            "context. Do not invent or assume an answer."
        )

    return (
        "Answer the user's question using only the provided context.\n"
        "The context is the source of truth.\n"
        "Do not invent, assume, or add information that is not supported "
        "by the context.\n"
        f"{availability_instruction}\n\n"
        "Context:\n"
        f"{context_section}\n\n"
        "User Question:\n"
        f"{question.strip()}\n\n"
        "Answer:"
    )