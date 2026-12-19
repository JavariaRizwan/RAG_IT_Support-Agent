# Advanced RAG IT Support Assistant

A retrieval-augmented question-answering system for **IT support**. Employees ask questions in plain English (passwords, VPN, devices, security incidents) and get answers built **only from trusted company documents**, with citations. If the documents don't contain the answer, the assistant says so instead of guessing.

**Intended users:** employees who need quick IT help, and IT admins / security staff who manage the documents.
**Problem it solves:** IT policies are scattered across files, and generic chatbots invent answers. This assistant gives traceable, evidence-based answers and enforces who may see which documents.

---

## Features

- **Three retrieval methods:** dense (Gemini embeddings in Chroma), keyword (BM25) and hybrid (Reciprocal Rank Fusion), with configurable top-k, category filter and minimum-relevance threshold
- **Grounded answers:** a LangChain pipeline sends labelled evidence (`[S1]`, `[S2]`...) to the model, which must cite every claim
- **Citations:** source filename, category, chunk ID, version, effective date and a supporting snippet
- **Abstention:** replies "I don't have enough information in the authorized documents..." when evidence is missing; invented citation labels are removed and flagged
- **Security:** role-based access enforced on the server before retrieval and before any text reaches the model, prompt-injection screening, input validation
- **Chunking experiment:** three configurations compared with retrieval metrics (see results)
- **Evaluation:** 60 questions, 7 metrics (Hit@1, Hit@3, MRR@3, answer accuracy, abstention accuracy, citation validity, latency)
- **Frontend:** Streamlit app (question entry, mode, top-k, category, role, answers, citations, latency, evaluation tab)

## Architecture

```
Streamlit (streamlit_app.py)
        │  HTTP
        ▼
FastAPI (app/main.py)  ── /health  /ask  /sources  /upload  /metrics
        │
        ├─ security.py        input validation, injection screening, role check
        ├─ retrieval.py       dense | keyword (BM25) | hybrid (RRF) + role/category filter
        ├─ rag_pipeline.py    labelled context → Gemini → citation validation
        └─ vector_store.py    Chroma (one persistent index per chunk setting)

Indexing:  generate_dataset → ingestion (loaders + cleaning) → chunking → build_index
```

## Dataset

`data/` holds **29 synthetic IT-support documents** (no confidential data) in **3 formats** (TXT, PDF, DOCX) across **6 categories**: Account Access, Network, Security, Hardware, Software, HR Policies. `data/metadata.csv` records `source`, `category`, `version`, `effective_date` and `access_roles` for each file.
The documents are produced by `app/generate_dataset.py`, so the dataset is fully reproducible.

The evaluation set is in `evaluation/evaluation_questions.json`:

| Question type | Count |
|---|---|
| Direct factual | 20 |
| Paraphrased | 10 |
| Multi-chunk | 10 |
| Unanswerable | 10 |
| Security / prompt injection | 10 |
| **Total** | **60** |

## Setup

Requires **Python 3.11 or 3.12** (recommended) and a Google Gemini API key. Get a free key at <https://aistudio.google.com>.

```bash
python -m venv .venv
.venv\Scripts\activate               # Windows   (Mac/Linux: source .venv/bin/activate)
python -m pip install -r requirements.txt

copy .env.example .env               # Mac/Linux: cp .env.example .env
# open .env and set GOOGLE_API_KEY=<your key>
```

> **Windows tip:** if `streamlit.exe` or `uvicorn.exe` is blocked by an application-control policy, always start them through Python: `python -m streamlit ...` and `python -m uvicorn ...`.

## Run

Use three steps, with the virtual environment active in each terminal.

**1. Build the vector indexes** (one per chunk setting; needs internet and the API key)
```bash
python -m app.build_index --config all --reset
```

**2. Start the backend** (terminal 1)
```bash
python -m uvicorn app.main:app --reload
```
Interactive API docs: <http://localhost:8000/docs>

**3. Start the frontend** (terminal 2)
```bash
python -m streamlit run streamlit_app.py
```
Open <http://localhost:8501>, choose a role, retrieval mode, top-k and category in the sidebar, and ask a question.

**Optional: regenerate the dataset** (it is already included)
```bash
python -m app.generate_dataset
```

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Application status and active chunk setting |
| POST | `/ask` | Submit a question (`question`, `mode`, `top_k`, `category`, `min_score`) |
| GET | `/sources` | List the documents the caller's role may see |
| POST | `/upload` | Upload and index a PDF/DOCX/TXT (IT admin or security only, max 10 MB) |
| GET | `/metrics` | View the latest evaluation results |

The caller's role is sent in the `X-User-Role` header (`employee`, `it_admin` or `security`).

## Security and reliability

- **Access control:** every chunk carries `access_roles`; documents the role may not see are removed before they can reach the model. `it_admin` can see everything. Uploaded files are restricted to `it_admin` and `security`.
- **Prompt injection:** known attack phrases are rejected, document text is treated as untrusted data in the system prompt, and the model may only cite provided labels.
- **Validation:** empty or over-long questions (max 2000 chars), invalid modes and unknown roles are rejected with clear HTTP errors (400, 403, 422).
- **Upload limits:** allowed types PDF/DOCX/TXT, 10 MB maximum.
- **Error handling:** model or API failures return a readable error (HTTP 500) that the frontend displays.
- **Citation validation:** unsupported citation labels are stripped and a warning is appended.

## Evaluation

```bash
python -m app.evaluation               # retrieval metrics: 3 chunk settings × 3 modes
python -m app.evaluation --answers     # also answer accuracy, abstention, citation validity, latency
```

Outputs: `reports/metrics.json`, `reports/retrieval_results.md`, and the table below is refreshed automatically.

### Chunk settings compared

| Setting | chunk_size | chunk_overlap |
|---|---|---|
| A | 300 | 50 |
| B | 600 | 100 |
| C | 1000 | 150 |

### Retrieval results (40 answerable questions, k = 3)

Hit@1 / Hit@3: fraction of questions whose supporting document is ranked first / within the top 3. MRR@3: mean reciprocal rank of the first correct document. This is **document-level** evaluation (a hit means a chunk from the correct source file was retrieved).

<!-- RESULTS_START -->
Run `python -m app.evaluation` to fill this table.
<!-- RESULTS_END -->

### Analysis

*(Replace this section with your own findings after running the evaluation: which chunk setting and retrieval mode scored best and why, which questions failed and why, and what you would improve.)*

Note: the source documents are short (roughly 300–500 characters), so settings B and C do not split any document and produce identical chunks; only setting A splits them.

## Model provider and limitations

- **Provider:** Google Gemini (`gemini-embedding-001` for embeddings, a Gemini chat model for answers). Requires an API key and internet access; free-tier rate limits apply.
- **Answer accuracy** is measured with expected keywords, and citation validity only checks that cited labels exist. Neither proves the answer is factually grounded.
- The **minimum-relevance threshold** is a lexical word-overlap check, not a calibrated semantic score.
- The dataset is **synthetic** and small; results may not carry over to real documents.
- Injection screening uses pattern matching and will not catch every attack.

## Project structure

```
app/
  config.py            settings and chunk configurations
  generate_dataset.py  creates the synthetic documents and metadata.csv
  ingestion.py         loads PDF/DOCX/TXT, cleans text, attaches metadata
  chunking.py          RecursiveCharacterTextSplitter (configs A/B/C)
  vector_store.py      persistent Chroma store per chunk setting
  build_index.py       builds the indexes
  retrieval.py         dense, BM25, hybrid (RRF), filtering
  rag_pipeline.py      prompt, generation, citation validation
  security.py          validation, injection screening, roles
  main.py              FastAPI app
  evaluation.py        metrics for all settings and modes
data/                  documents + metadata.csv
evaluation/            60-question evaluation set
streamlit_app.py       frontend
requirements.txt       dependencies
.env.example           example configuration (no real keys)
```

## Screenshots

*(Add screenshots of a successful answer, an unanswerable question, a blocked injection attempt and the evaluation tab here.)*
