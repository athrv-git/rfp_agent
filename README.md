# Pharma RFP → Proposal Agent

End-to-end app that:
- Ingests historical RFPs + proposals.
- Builds a FAISS vector index (Azure OpenAI embeddings).
- Uses a LangGraph pipeline to: **plan sections (JSON)** → retrieve context → draft each section → export **DOCX** and **TXT**.

## Stack
- **Backend**: FastAPI, LangGraph, FAISS, Azure OpenAI (chat + embeddings), pydantic, python-docx
- **Frontend**: Streamlit
- **Embeddings**: Azure OpenAI (e.g., `text-embedding-3-large` deployment)

## Quickstart

### 0) Python
Use Python 3.10+.

### 1) Set environment variables (Azure OpenAI)
Create a `.env` file at repo root or export as env vars:
```
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-08-01-preview
AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-4o-mini   # or your chat deployment name
AZURE_OPENAI_EMBED_DEPLOYMENT=text-embedding-3-large  # your embeddings deployment name
```

### 2) Install deps
```
pip install -r requirements.txt
```

### 3) Start backend
```
uvicorn backend.app:app --reload --port 8000
```

### 4) Start frontend
```
streamlit run frontend/streamlit_app.py
```

### 5) Flow
- **Ingest**: Use Streamlit "Data Ingest" tab to upload past RFPs/proposals.
- **Generate**: Upload or paste a new RFP. The agent produces a **section JSON plan** and drafts each section.
- **Download**: Get a **.docx** and **.txt** file.

## Project Structure
```
rfp_proposal_agent/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── graph.py
│   ├── rag.py
│   ├── exporters.py
│   ├── schemas.py
│   └── utils.py
├── data/
│   ├── rfp/
│   └── proposals/
├── vector_store/
│   ├── index.faiss
│   └── store.pkl
├── frontend/
│   └── streamlit_app.py
├── requirements.txt
└── README.md
```

## Notes
- This is a **reference implementation**: safe defaults, clear prompts, and structured outputs.
- Fine-tune prompts/guardrails for your organization’s compliance (PHI/PII redaction, audit logs).