"""Dependency sanity: fresh installs must keep ChromaDB's embedding tokenizer working."""
import pytest


def test_tokenizers_has_enable_truncation():
    tokenizers = pytest.importorskip("tokenizers")
    assert hasattr(tokenizers.Tokenizer, "enable_truncation"), (
        f"tokenizers {tokenizers.__version__} is too new for chromadb 1.5.x; "
        "requirements.txt must pin tokenizers<1.0")
