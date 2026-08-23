from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.services.rag_service import (
    build_context,
    build_rag_prompt,
)


def test_build_context_returns_retrieved_chunks():
    chunk_one = SimpleNamespace(
        content="Enterprise AI uses retrieval augmented generation."
    )
    chunk_two = SimpleNamespace(
        content="RAG provides relevant context to an LLM."
    )

    results = [
        {
            "chunk": chunk_one,
            "score": 0.9234,
        },
        {
            "chunk": chunk_two,
            "score": 0.8123,
        },
    ]

    with patch(
        "app.services.rag_service.retrieve_similar_chunks",
        return_value=results,
    ):
        context = build_context(
            db=None,
            query="What is RAG?",
            top_k=5,
        )

    assert "[Source 1 | Similarity: 0.9234]" in context
    assert "Enterprise AI uses retrieval augmented generation." in context
    assert "[Source 2 | Similarity: 0.8123]" in context
    assert "RAG provides relevant context to an LLM." in context


def test_build_context_returns_empty_string_when_no_results():
    with patch(
        "app.services.rag_service.retrieve_similar_chunks",
        return_value=[],
    ):
        context = build_context(
            db=None,
            query="What is RAG?",
            top_k=5,
        )

    assert context == ""


def test_build_rag_prompt_contains_question_context_and_grounding_instructions():
    question = "What does the enterprise system use for embeddings?"
    context = (
        "[Source 1 | Similarity: 0.9123]\n"
        "The system uses 384-dimensional FastEmbed embeddings."
    )

    prompt = build_rag_prompt(
        question=question,
        context=context,
    )

    assert question in prompt
    assert context in prompt
    assert "source of truth" in prompt
    assert "Do not invent" in prompt
    assert "provided context" in prompt


def test_build_rag_prompt_handles_empty_context():
    question = "What is the company's revenue?"

    prompt = build_rag_prompt(
        question=question,
        context="",
    )

    assert question in prompt
    assert "[No relevant context was retrieved.]" in prompt
    assert "cannot be determined from the provided context" in prompt
    assert "Do not invent" in prompt


def test_build_rag_prompt_rejects_empty_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        build_rag_prompt(
            question="",
            context="Some retrieved context.",
        )


def test_build_rag_prompt_rejects_whitespace_question():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        build_rag_prompt(
            question="   ",
            context="Some retrieved context.",
        )
