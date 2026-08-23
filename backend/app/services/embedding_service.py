from fastembed import TextEmbedding


MODEL_NAME = "BAAI/bge-small-en-v1.5"


_model: TextEmbedding | None = None


def get_embedding_model() -> TextEmbedding:
    global _model

    if _model is None:
        _model = TextEmbedding(MODEL_NAME)

    return _model


def generate_embedding(text: str) -> list[float]:
    if not text.strip():
        raise ValueError("Cannot generate an embedding for empty text.")

    model = get_embedding_model()

    embedding = next(model.embed([text]))

    return embedding.tolist()


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    if any(not text.strip() for text in texts):
        raise ValueError("Cannot generate embeddings for empty text.")

    model = get_embedding_model()

    return [
        embedding.tolist()
        for embedding in model.embed(texts)
    ]