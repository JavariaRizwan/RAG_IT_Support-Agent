from rank_bm25 import BM25Okapi
from app.vector_store import get_vector_store

def _role_allowed(doc, role):
    roles = [x.strip() for x in doc.metadata.get("access_roles", "employee").split(",")]
    return role in roles or role == "it_admin"

def _filter_docs(docs, role, category=None):
    out = []
    for d in docs:
        if not _role_allowed(d, role):
            continue
        if category and d.metadata.get("category") != category:
            continue
        out.append(d)
    return out

def dense_search(question, k=4, role="employee", category=None):
    store = get_vector_store()
    # Fetch broadly, then enforce role/category filtering before returning context.
    docs = store.similarity_search(question, k=max(k*5, 20))
    return _filter_docs(docs, role, category)[:k]

def keyword_search(question, k=4, role="employee", category=None):
    store = get_vector_store()
    # BM25 corpus is built from persisted Chroma records.
    data = store.get(include=["documents", "metadatas"])
    docs = []
    for text, meta in zip(data["documents"], data["metadatas"]):
        from langchain_core.documents import Document
        docs.append(Document(page_content=text, metadata=meta or {}))
    docs = _filter_docs(docs, role, category)
    if not docs:
        return []
    tokenized = [d.page_content.lower().split() for d in docs]
    bm25 = BM25Okapi(tokenized)
    scores = bm25.get_scores(question.lower().split())
    ranked = sorted(zip(scores, docs), key=lambda x: x[0], reverse=True)
    return [d for score, d in ranked[:k] if score > 0]

def hybrid_search(question, k=4, role="employee", category=None):
    dense = dense_search(question, k=max(k*2, 10), role=role, category=category)
    keyword = keyword_search(question, k=max(k*2, 10), role=role, category=category)
    # Reciprocal Rank Fusion: sum 1/(constant + rank).
    scores, docs_by_id = {}, {}
    for result_list in (dense, keyword):
        for rank, doc in enumerate(result_list, start=1):
            cid = doc.metadata.get("chunk_id") or doc.metadata.get("source", "") + str(doc.metadata.get("start_index", ""))
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (60 + rank)
            docs_by_id[cid] = doc
    ordered = sorted(scores, key=scores.get, reverse=True)
    return [docs_by_id[cid] for cid in ordered[:k]]

def retrieve(question, mode="hybrid", k=4, role="employee", category=None, min_score=0.0):
    if mode == "dense":
        docs = dense_search(question, k, role, category)
    elif mode == "keyword":
        docs = keyword_search(question, k, role, category)
    elif mode == "hybrid":
        docs = hybrid_search(question, k, role, category)
    else:
        raise ValueError("mode must be dense, keyword, or hybrid")
    # This is a conservative lexical relevance guard, not a calibrated semantic score.
    q_terms = {t.lower() for t in question.split() if len(t) > 3}
    filtered = []
    for d in docs:
        overlap = len(q_terms & set(d.page_content.lower().split())) / max(1, len(q_terms))
        if overlap >= min_score:
            filtered.append(d)
    return filtered
