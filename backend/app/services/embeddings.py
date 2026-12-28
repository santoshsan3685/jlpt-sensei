"""Voyage embeddings. The knowledge base and its queries must use the same model."""

from dataclasses import dataclass
from typing import Protocol

import voyageai

from app.db.models import EMBEDDING_DIM

MODEL = "voyage-context-4"
USD_PER_MILLION_TOKENS = 0.12  # list price, 2026-11; the first 200M tokens per account are free


@dataclass
class Embedded:
    vectors: list[list[float]]
    tokens: int


class Embedder(Protocol):
    model: str

    def embed_documents(self, texts: list[str]) -> Embedded: ...


class VoyageEmbedder:
    model = MODEL

    def __init__(self, api_key: str) -> None:
        self._client = voyageai.Client(api_key=api_key, max_retries=6, timeout=60)

    def embed_documents(self, texts: list[str]) -> Embedded:
        # Each chunk stands alone, so each is its own one-chunk "document". That keeps vectors
        # independent of their neighbours, which is what makes skipping unchanged chunks safe.
        result = self._client.contextualized_embed(
            inputs=[[t] for t in texts],
            model=self.model,
            input_type="document",
            output_dimension=EMBEDDING_DIM,
        )
        ordered = sorted(result.results, key=lambda r: r.index)
        return Embedded([r.embeddings[0] for r in ordered], result.total_tokens)
