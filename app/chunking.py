import hashlib
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import CHUNK_CONFIGS as CONFIGS

def split_documents(documents, config="B"):
    if config not in CONFIGS:
        raise ValueError("Chunk config must be A, B, or C")
    size, overlap = CONFIGS[config]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=size, chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
        add_start_index=True
    )
    chunks = splitter.split_documents(documents)
    for i, chunk in enumerate(chunks):
        source = chunk.metadata.get("source", "unknown")
        start = chunk.metadata.get("start_index", 0)
        raw = f"{source}:{start}:{chunk.page_content}"
        chunk.metadata["chunk_id"] = hashlib.sha1(raw.encode()).hexdigest()[:12]
        chunk.metadata["chunk_config"] = config
    return chunks
