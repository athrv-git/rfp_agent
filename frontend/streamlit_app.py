import streamlit as st
import requests
import json
import os

BACKEND = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="Pharma RFP → Proposal Agent", layout="wide")
st.title("🧪 Pharma RFP → Proposal Agent")

tab1, tab2 = st.tabs(["📥 Data Ingest", "📝 Generate Proposal"])

with tab1:
    st.subheader("Upload prior RFPs / Proposals")
    kind = st.selectbox("Document type", ["rfp", "proposals"])
    files = st.file_uploader("Upload one or more .txt files", accept_multiple_files=True, type=["txt"])
    if st.button("Ingest"):
        if not files:
            st.warning("Please upload at least one .txt file")
        else:
            files_payload = [("files", (f.name, f.getvalue(), "text/plain")) for f in files]
            resp = requests.post(f"{BACKEND}/ingest_files", data={"kind": kind}, files=files_payload, timeout=120)
            if resp.ok:
                st.success(resp.json())
            else:
                st.error(resp.text)

with tab2:
    st.subheader("New RFP → Draft Proposal")
    mode = st.radio("Input mode", ["Paste text", "Select previously uploaded"])

    rfp_text = None
    rfp_filename = None

    if mode == "Paste text":
        rfp_text = st.text_area("Paste the new RFP text here", height=300)
    else:
        st.info("Place .txt RFP files in backend/data/rfp first (via the Ingest tab).")
        rfp_filename = st.text_input("Existing RFP filename (exact match)")

    output_basename = st.text_input("Output base filename", value="proposal")

    if st.button("Generate Proposal", type="primary"):
        payload = {"rfp_text": rfp_text, "rfp_filename": rfp_filename, "output_basename": output_basename}
        with st.spinner("Drafting proposal..."):
            resp = requests.post(f"{BACKEND}/generate", json=payload, timeout=600)
        if resp.ok:
            data = resp.json()
            st.success("Draft ready!")
            with st.expander("Section Plan (JSON)"):
                st.json(data["plan"], expanded=False)
            with st.expander("Draft (Markdown)"):
                st.code(data["draft_markdown"], language="markdown")

            st.write("**Downloads**")
            st.write(f"- DOCX: `{data['docx_path']}`")
            st.write(f"- TXT: `{data['txt_path']}`")
            st.info("Files are saved on the backend host. If running locally, check the repo root.")
        else:
            st.error(resp.text)