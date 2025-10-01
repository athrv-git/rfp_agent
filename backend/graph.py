from typing import Dict, Any, List
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field
from openai import AzureOpenAI

from .config import (AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_VERSION,
                     AZURE_OPENAI_CHAT_DEPLOYMENT, DEFAULT_TEMPERATURE, TOP_K)
from .rag import search, load_index, get_client

class GraphState(BaseModel):
    rfp_text: str
    plan_json: Dict[str, Any] = Field(default_factory=dict)
    section_drafts: List[Dict[str, Any]] = Field(default_factory=list)  # [{title, content_md}]
    combined_markdown: str = ""

def _chat(messages, temperature=DEFAULT_TEMPERATURE):
    client = get_client()
    resp = client.chat.completions.create(
        model=AZURE_OPENAI_CHAT_DEPLOYMENT,
        temperature=temperature,
        messages=messages,
    )
    return resp.choices[0].message.content

def node_plan(state: GraphState) -> GraphState:
    sys = """You are a pharma proposal planner. Output ONLY valid JSON matching this schema:
{
  "rfp_title": string,
  "overview": string,
  "sections": [
    {
      "title": string,
      "description": string,
      "subsections": [
        {"title": string, "description": string, "subsections": [...] }?
      ]?
    }
  ]
}
Rules:
- Choose **standard pharma proposal** sections (Executive Summary, Company Overview, Scientific Rationale, Study Design, Compliance & Quality, Regulatory, Safety & PV, Data Management & Biostats, Project Plan & Timelines, Budget Overview (no numbers), Risk Management, Appendices).
- In each description, specify EXACTLY what content must appear in that section/subsection for THIS RFP.
- Keep descriptions concise but specific (2–5 sentences)."""
    user = f"RFP TEXT:\n{state.rfp_text}\n\nProduce the plan JSON for this RFP."
    out = _chat([{"role":"system","content":sys},{"role":"user","content":user}])
    # best-effort JSON parse
    import json
    try:
        plan = json.loads(out)
    except Exception:
        # try to strip code fences
        import re
        m = re.search(r"\{.*\}", out, re.S)
        if m:
            plan = json.loads(m.group(0))
        else:
            raise ValueError("Planner did not return JSON")
    state.plan_json = plan
    return state

def flatten_sections(sections: List[Dict[str, Any]], parent_titles=None):
    parent_titles = parent_titles or []
    items = []
    for s in sections:
        title = s["title"]
        path = parent_titles + [title]
        items.append((path, s["description"], s.get("subsections") or []))
        if s.get("subsections"):
            items.extend(flatten_sections(s["subsections"], path))
    return items

def node_draft(state: GraphState) -> GraphState:
    # ensure index loaded
    load_index()

    items = flatten_sections(state.plan_json.get("sections", []))
    drafts = []

    for path, desc, _subs in items:
        title = " > ".join(path)
        # retrieve context
        query = f"RFP requirement: {desc}. Produce proposal content for: {title}."
        contexts = search(query, k=TOP_K)
        ctx_text = "\n\n---\n".join([c["text"] for c in contexts])

        sys = """You are a pharma proposal drafter. Write professional, precise content for the specified section.
Constraints:
- Audience: pharma sponsors, regulatory-savvy.
- Tone: concise, authoritative, compliant.
- Cite internal experience generally (do not invent specifics like client names).
- No pricing numbers; keep budget qualitative unless specified.
- Use markdown with proper headings and bullet lists.
"""
        user = f"""RFP SECTION PATH: {title}
SECTION DESCRIPTION (what must be covered): {desc}

Relevant retrieved context (from prior RFPs/proposals, may be partial/approximate):
{ctx_text}

Write a well-structured markdown section for **{title}**. Use subheadings where natural. Keep it 150-300 words unless the description demands more."""
        content = _chat([{"role":"system","content":sys},{"role":"user","content":user}], temperature=0.2)
        drafts.append({"title": title, "content_md": content})

    # assemble
    md = [f"# {state.plan_json.get('rfp_title','Proposal')}", "", state.plan_json.get("overview","")]
    current_path = []
    for d in drafts:
        # Convert "A > B > C" into H2/H3/H4...
        levels = d["title"].split(" > ")
        for i, part in enumerate(levels, start=2):
            md.append(f"{'#'*i} {part}")
        md.append(d["content_md"])
        md.append("")
    state.section_drafts = drafts
    state.combined_markdown = "\n".join(md)
    return state

def build_graph():
    sg = StateGraph(GraphState)
    sg.add_node("plan", node_plan)
    sg.add_node("draft", node_draft)
    sg.set_entry_point("plan")
    sg.add_edge("plan", "draft")
    sg.add_edge("draft", END)
    return sg.compile()