import time
from fastapi import FastAPI, HTTPException, Header, UploadFile, File
from pydantic import BaseModel, Field
from pathlib import Path
from app.config import DATA_DIR, get_active_config
from app.rag_pipeline import answer_question
from app.security import validate_question, enforce_role
from app.ingestion import load_documents
from app.chunking import split_documents
from app.vector_store import index_chunks, get_vector_store

app = FastAPI(title="Advanced RAG IT Support Assistant", version="1.0")

class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    mode: str = Field(default="hybrid", pattern="^(dense|keyword|hybrid)$")
    top_k: int = Field(default=4, ge=1, le=20)
    category: str | None = None
    min_score: float = Field(default=0.0, ge=0.0, le=1.0)

@app.get("/health")
def health():
    return {"status": "ok", "service": "advanced-rag-it-support", "chunk_config": get_active_config()}

@app.post("/ask")
def ask(payload: AskRequest, x_user_role: str = Header(default="employee")):
    start = time.perf_counter()
    try:
        result = answer_question(payload.question, payload.mode, payload.top_k,
                                 x_user_role, payload.category, payload.min_score)
        result["latency_ms"] = round((time.perf_counter()-start)*1000, 2)
        return result
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Request failed: {e}")

@app.get("/sources")
def sources(x_user_role: str = Header(default="employee")):
    try:
        role = enforce_role(x_user_role)
        data = get_vector_store().get(include=["metadatas"])
        visible = {}
        for m in data["metadatas"]:
            roles = [x.strip() for x in m.get("access_roles", "employee").split(",")]
            if role == "it_admin" or role in roles:
                visible[m.get("source", "unknown")] = {
                    "source": m.get("source"), "category": m.get("category"),
                    "version": m.get("version"), "effective_date": m.get("effective_date")
                }
        return {"sources": list(visible.values())}
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

@app.post("/upload")
async def upload(file: UploadFile = File(...), x_user_role: str = Header(default="employee")):
    try:
        role = enforce_role(x_user_role)
        if role not in {"it_admin", "security"}:
            raise HTTPException(status_code=403, detail="Only IT admins or security staff can upload.")
        suffix = Path(file.filename).suffix.lower()
        if suffix not in {".pdf", ".docx", ".txt"}:
            raise HTTPException(status_code=400, detail="Only PDF, DOCX and TXT are supported.")
        target = DATA_DIR / "uploads" / file.filename
        target.parent.mkdir(parents=True, exist_ok=True)
        content = await file.read()
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="File exceeds 10 MB.")
        target.write_bytes(content)
        # Uploaded files are assigned restricted admin/security access by default.
        from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader
        loader = {".pdf": PyPDFLoader, ".docx": Docx2txtLoader, ".txt": TextLoader}[suffix]
        docs = loader(str(target)).load() if suffix != ".txt" else loader(str(target), encoding="utf-8").load()
        for d in docs:
            d.metadata.update({"source": file.filename, "category": "Uploaded",
                               "version": "1.0", "effective_date": "2026-12-02",
                               "access_roles": "it_admin,security"})
        chunks = split_documents(docs, get_active_config())
        index_chunks(chunks)
        return {"message": "File uploaded and indexed", "filename": file.filename, "chunks": len(chunks)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/metrics")
def metrics():
    import json
    path = Path(__file__).resolve().parents[1] / "reports" / "metrics.json"
    if not path.exists():
        return {"message": "No evaluation metrics yet. Run python -m app.evaluation."}
    return json.loads(path.read_text(encoding="utf-8"))
