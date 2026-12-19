"""Build the Chroma index for one or all chunk settings.

Usage:
    python -m app.generate_dataset        # once: creates data/
    python -m app.build_index --config all --reset
"""
import argparse

from app.config import CHUNK_CONFIGS
from app.ingestion import load_documents
from app.chunking import split_documents
from app.vector_store import index_chunks, reset_store


def build(config: str, reset: bool = True) -> int:
    """Chunk every document with the given setting and store it in its own collection."""
    docs = load_documents()
    chunks = split_documents(docs, config)
    if reset:
        try:
            reset_store(config)  # start clean so re-running does not duplicate chunks
        except Exception:
            pass  # nothing to delete on the first run
    # Embed in small batches to stay inside the free-tier API rate limits.
    for i in range(0, len(chunks), 50):
        index_chunks(chunks[i:i + 50], config)
    print(f"Config {config}: {len(docs)} documents -> {len(chunks)} chunks indexed")
    return len(chunks)


def main():
    parser = argparse.ArgumentParser(description="Index the IT support documents.")
    parser.add_argument("--config", default="all", help="A, B, C or all")
    parser.add_argument("--reset", action="store_true", help="delete the existing index first")
    args = parser.parse_args()
    configs = list(CHUNK_CONFIGS) if args.config.lower() == "all" else [args.config.upper()]
    for cfg in configs:
        build(cfg, reset=args.reset)


if __name__ == "__main__":
    main()
