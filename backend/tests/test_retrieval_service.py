from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.retrieval_service import (
    cosine_similarity,
    retrieve_similar_chunks,
)


def test_cosine_similarity_identical_vectors():
    vector = [1.0, 2.0, 3.0]

    score = cosine_similarity(
        vector,
        vector,
    )

    assert abs(score - 1.0) < 1e-6


def test_cosine_similarity_orthogonal_vectors():
    vector_a = [1.0, 0.0]
    vector_b = [0.0, 1.0]

    score = cosine_similarity(
        vector_a,
        vector_b,
    )

    assert abs(score) < 1e-6


def test_retrieve_similar_chunks(db_session, monkeypatch):
    document = Document(
        filename="retrieval-test.txt",
        file_type=".txt",
        storage_path="test/retrieval-test.txt",
        status="processed",
        extracted_text="Python is a programming language. "
        "Python is commonly used for machine learning. "
        "The weather is sunny today.",
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    chunks = [
        DocumentChunk(
            document_id=document.id,
            chunk_index=0,
            content="Python is a programming language.",
            embedding=[1.0, 0.0, 0.0],
        ),
        DocumentChunk(
            document_id=document.id,
            chunk_index=1,
            content="Python is commonly used for machine learning.",
            embedding=[0.9, 0.1, 0.0],
        ),
        DocumentChunk(
            document_id=document.id,
            chunk_index=2,
            content="The weather is sunny today.",
            embedding=[0.0, 1.0, 0.0],
        ),
    ]

    db_session.add_all(chunks)
    db_session.commit()

    monkeypatch.setattr(
        "app.services.retrieval_service.generate_embedding",
        lambda query: [1.0, 0.0, 0.0],
    )

    results = retrieve_similar_chunks(
        db_session,
        "Tell me about Python",
        top_k=2,
    )

    assert len(results) == 2

    assert results[0]["chunk"].content == (
        "Python is a programming language."
    )

    assert results[1]["chunk"].content == (
        "Python is commonly used for machine learning."
    )

    assert results[0]["score"] > results[1]["score"]


def test_retrieve_rejects_empty_query(db_session):
    try:
        retrieve_similar_chunks(
            db_session,
            "   ",
        )
        assert False
    except ValueError as exc:
        assert str(exc) == "Query cannot be empty."


def test_retrieve_rejects_invalid_top_k(db_session):
    try:
        retrieve_similar_chunks(
            db_session,
            "Python",
            top_k=0,
        )
        assert False
    except ValueError as exc:
        assert str(exc) == "top_k must be greater than zero."

def test_min_score_filters_low_scoring_chunks(db_session, monkeypatch):
    document = Document(
        filename="cutoff.txt",
        file_type=".txt",
        storage_path="test/cutoff.txt",
        status="processed",
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    db_session.add_all(
        [
            DocumentChunk(
                document_id=document.id,
                chunk_index=0,
                content="close",
                embedding=[1.0, 0.0],
            ),
            DocumentChunk(
                document_id=document.id,
                chunk_index=1,
                content="far",
                embedding=[0.0, 1.0],
            ),
        ]
    )
    db_session.commit()

    monkeypatch.setattr(
        "app.services.retrieval_service.generate_embedding",
        lambda query: [1.0, 0.0],
    )

    results = retrieve_similar_chunks(
        db_session,
        "anything",
        top_k=5,
        min_score=0.5,
    )

    assert [r["chunk"].content for r in results] == ["close"]


def test_query_prefix_is_added_only_when_requested(db_session, monkeypatch):
    seen = []

    monkeypatch.setattr(
        "app.services.retrieval_service.generate_embedding",
        lambda query: seen.append(query) or [1.0, 0.0],
    )

    retrieve_similar_chunks(db_session, "question", use_query_prefix=False)
    retrieve_similar_chunks(db_session, "question", use_query_prefix=True)

    assert seen[0] == "question"
    assert seen[1].endswith("question")
    assert seen[1] != "question"
