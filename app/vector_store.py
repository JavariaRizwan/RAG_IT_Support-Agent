from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.config import CHROMA_DIR, COLLECTION_NAME, EMBEDDING_MODEL, get_active_config


def get_embeddings():
    return GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)


def get_vector_store(config=None):
    """Return the Chroma store for a chunk setting (A, B or C).

    Each setting has its own folder and collection so all three can be indexed
    side by side and compared. With no argument the active setting is used.
    """
    config = (config or get_active_config()).upper()
    return Chroma(
        collection_name=f"{COLLECTION_NAME}_{config}",
        persist_directory=str(CHROMA_DIR / f"config_{config}"),
        embedding_function=get_embeddings(),
    )


def index_chunks(chunks, config=None):
    store = get_vector_store(config)
    ids = [chunk.metadata["chunk_id"] for chunk in chunks]
    store.add_documents(chunks, ids=ids)
    return store


def reset_store(config=None):
    """Delete the collection for a chunk setting so it can be rebuilt cleanly."""
    store = get_vector_store(config)
    store.delete_collection()
