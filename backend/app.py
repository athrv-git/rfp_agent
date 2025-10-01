from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import os

from .schemas import IngestDoc, IngestResponse, GenerateRequest, GenerateResponse, PlanJSON
from .rag import add_documents, load_index
from .graph import build_graph, GraphState
from .exporters import export_both
from .config import DATA_DIR

app = FastAPI(title="Pharma RFP→Proposal Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ensure vstore exists
load_index()
graph = build_graph()

@app.post("/ingest", response_model=IngestResponse)
async def ingest(docs: List[IngestDoc]):
    count = add_documents([d.model_dump() for d in docs])
    return IngestResponse(count=len(docs), index_size=count)

@app.post("/ingest_files", response_model=IngestResponse)
async def ingest_files(kind: str = Form(...), files: List[UploadFile] = File(...)):
    texts = []
    save_dir = os.path.join(DATA_DIR, "rfp" if kind=="rfp" else "proposals")
    os.makedirs(save_dir, exist_ok=True)
    for f in files:
        content = (await f.read()).decode("utf-8", errors="ignore")
        texts.append({"text": content, "kind": kind, "meta": {"filename": f.filename}})
        with open(os.path.join(save_dir, f.filename), "w", encoding="utf-8") as out:
            out.write(content)
    count = add_documents(texts)
    return IngestResponse(count=len(texts), index_size=count)

@app.post("/generate", response_model=GenerateResponse)
async def generate(req: GenerateRequest):
    rfp_text = req.rfp_text
    if not rfp_text and req.rfp_filename:
        # Load from saved data
        path_rfp = os.path.join(DATA_DIR, "rfp", req.rfp_filename)
        if os.path.exists(path_rfp):
            with open(path_rfp, "r", encoding="utf-8") as f:
                rfp_text = f.read()
    if not rfp_text:
        raise ValueError("You must provide rfp_text or a valid rfp_filename")

    state = GraphState(rfp_text=rfp_text)
    final_state = graph.invoke(state)

    docx_path, txt_path = export_both(final_state.combined_markdown, basename=req.output_basename, out_dir=".")
    plan = PlanJSON.model_validate(final_state.plan_json)
    return GenerateResponse(
        plan=plan,
        draft_markdown=final_state.combined_markdown,
        docx_path=docx_path,
        txt_path=txt_path
    )