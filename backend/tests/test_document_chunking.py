import pytest

from app.utils.document_chunking import chunk_text


def test_chunk_text_splits_with_overlap():
    text = "abcdefghijklmnopqrstuvwxyz"

    chunks = chunk_text(
        text,
        chunk_size=10,
        chunk_overlap=2,
    )

    assert chunks == [
        "abcdefghij",
        "ijklmnopqr",
        "qrstuvwxyz",
    ]


def test_chunk_text_empty_input():
    assert chunk_text("") == []
    assert chunk_text("   ") == []


def test_chunk_text_short_text():
    text = "short text"

    assert chunk_text(
        text,
        chunk_size=100,
        chunk_overlap=20,
    ) == [text]


@pytest.mark.parametrize(
    "chunk_size,chunk_overlap",
    [
        (0, 0),
        (-1, 0),
        (10, 10),
        (10, 11),
    ],
)
def test_chunk_text_rejects_invalid_parameters(
    chunk_size,
    chunk_overlap,
):
    with pytest.raises(ValueError):
        chunk_text(
            "test text",
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )