from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class SectionSpec(BaseModel):
    title: str
    description: str
    subsections: Optional[List["SectionSpec"]] = None

SectionSpec.model_rebuild()

class PlanJSON(BaseModel):
    rfp_title: str
    overview: str
    sections: List[SectionSpec]

class GenerateRequest(BaseModel):
    rfp_text: Optional[str] = None
    rfp_filename: Optional[str] = None  # if uploaded previously via ingest
    output_basename: str = "proposal"

class GenerateResponse(BaseModel):
    plan: PlanJSON
    draft_markdown: str
    docx_path: str
    txt_path: str

class IngestDoc(BaseModel):
    text: str
    kind: str  # "rfp" or "proposal"
    meta: Dict[str, Any] = {}

class IngestResponse(BaseModel):
    count: int
    index_size: int