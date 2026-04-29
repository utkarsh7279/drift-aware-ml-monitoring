"""Unit tests for embedding generation behavior."""

from app.services.embedding_service import EmbeddingService


def test_embedding_service_pads_short_vectors() -> None:
    """Short vectors are padded to configured embedding width."""
    service = EmbeddingService()
    embedding = service.build_embedding([1.0, 2.0, 3.0])

    assert len(embedding) == 8
    assert embedding[:3] == [1.0, 2.0, 3.0]


def test_embedding_service_truncates_long_vectors() -> None:
    """Long vectors are truncated to configured embedding width."""
    service = EmbeddingService()
    embedding = service.build_embedding([float(i) for i in range(12)])

    assert len(embedding) == 8
    assert embedding == [float(i) for i in range(8)]
