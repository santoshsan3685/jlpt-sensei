"""Japanese tokens for full-text search. Ingestion and queries must both use this function."""

from functools import lru_cache

from sudachipy import Dictionary, SplitMode, Tokenizer

IGNORED = {"補助記号", "空白"}


@lru_cache
def _tokenizer() -> Tokenizer:
    return Dictionary(dict="core").tokenizer()


def tokenize(text: str) -> list[str]:
    """Unique normalised dictionary forms, in order. Particles stay: they are what we teach."""
    tokens = (
        m.normalized_form().strip().lower()
        for m in _tokenizer().tokenize(text, SplitMode.A)
        if m.part_of_speech()[0] not in IGNORED
    )
    return list(dict.fromkeys(t for t in tokens if t))
