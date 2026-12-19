import csv, hashlib
from pathlib import Path
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader
from app.config import DATA_DIR

def load_documents():
    metadata_path = DATA_DIR / "metadata.csv"
    with metadata_path.open(encoding="utf-8") as f:
        metadata = {r["source"]: r for r in csv.DictReader(f)}
    docs = []
    for folder, pattern, loader_cls in [
        (DATA_DIR/"pdf", "*.pdf", PyPDFLoader),
        (DATA_DIR/"docx", "*.docx", Docx2txtLoader),
        (DATA_DIR/"txt", "*.txt", TextLoader),
    ]:
        for path in folder.glob(pattern):
            loader = loader_cls(str(path)) if loader_cls is not TextLoader else loader_cls(str(path), encoding="utf-8")
            row_docs = loader.load()
            meta = metadata.get(path.name, {})
            for page_num, doc in enumerate(row_docs, start=1):
                clean = " ".join(doc.page_content.replace("\x00", " ").split())
                if not clean:
                    continue
                doc.page_content = clean
                doc.metadata.update({
                    "source": path.name,
                    "category": meta.get("category", "Uncategorized"),
                    "version": meta.get("version", "1.0"),
                    "effective_date": meta.get("effective_date", "unknown"),
                    "access_roles": meta.get("access_roles", "employee"),
                    "page": page_num,
                })
                docs.append(doc)
    return docs
