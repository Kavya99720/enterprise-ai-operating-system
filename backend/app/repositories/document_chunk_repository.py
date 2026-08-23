from sqlalchemy.orm import Session

from app.models.document_chunk import DocumentChunk


def create_chunks(
    db: Session,
    document_id: int,
    chunks: list[str],
    embeddings: list[list[float]] | None = None,
) -> list[DocumentChunk]:
    if embeddings is not None and len(chunks) != len(embeddings):
        raise ValueError(
            "The number of embeddings must match the number of chunks."
        )

    document_chunks = [
        DocumentChunk(
            document_id=document_id,
            chunk_index=index,
            content=content,
            embedding=embeddings[index] if embeddings is not None else None,
        )
        for index, content in enumerate(chunks)
    ]

    if not document_chunks:
        return []

    db.add_all(document_chunks)
    db.commit()

    for document_chunk in document_chunks:
        db.refresh(document_chunk)

    return document_chunks


def get_chunks_by_document(
    db: Session,
    document_id: int,
) -> list[DocumentChunk]:
    return (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index.asc())
        .all()
    )

def get_all_chunks_with_embeddings(
    db: Session,
) -> list[DocumentChunk]:
    return (
        db.query(DocumentChunk)
        .filter(DocumentChunk.embedding.is_not(None))
        .order_by(
            DocumentChunk.document_id.asc(),
            DocumentChunk.chunk_index.asc(),
        )
        .all()
    )

def delete_chunks_by_document(
    db: Session,
    document_id: int,
) -> None:
    (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .delete(synchronize_session=False)
    )

    db.commit()