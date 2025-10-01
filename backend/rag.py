import os, pickle
from typing import List, Dict, Any, Tuple
import numpy as np
import faiss

from openai import AzureOpenAI
from .config import (AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_VERSION,
                     AZURE_OPENAI_EMBED_DEPLOYMENT, VSTORE_DIR)
from .utils import simple_chunk

# Lazy init
_client = None
_index = None
_store: Dict[int, Dict[str, Any]] = {}  # id -> {text, kind, meta}
_next_id = 0

def get_client():
    global _client
    if _client is None:
        _client = AzureOpenAI(
            api_key=AZURE_OPENAI_API_KEY,
            api_version=AZURE_OPENAI_API_VERSION,
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
        )
    return _client

def _vstore_paths():
    os.makedirs(VSTORE_DIR, exist_ok=True)
    return os.path.join(VSTORE_DIR, "index.faiss"), os.path.join(VSTORE_DIR, "store.pkl")

def load_index():
    global _index, _store, _next_id
    idx_path, store_path = _vstore_paths()
    if os.path.exists(idx_path) and os.path.exists(store_path):
        _index = faiss.read_index(idx_path)
        with open(store_path, "rb") as f:
            _store = pickle.load(f)
        _next_id = max(_store.keys()) + 1 if _store else 0
    else:
        _index = faiss.IndexFlatIP(1536)  # embedding dim for text-embedding-3-large
        _store = {}
        _next_id = 0

def save_index():
    idx_path, store_path = _vstore_paths()
    faiss.write_index(_index, idx_path)
    with open(store_path, "wb") as f:
        pickle.dump(_store, f)

def embed_texts(texts: List[str]) -> np.ndarray:
    client = get_client()
    # Azure OpenAI embeddings
    resp = client.embeddings.create(
        input=texts,
        model=AZURE_OPENAI_EMBED_DEPLOYMENT,
    )
    vecs = [d.embedding for d in resp.data]
    arr = np.array(vecs, dtype="float32")
    # normalize for IP similarity
    faiss.normalize_L2(arr)
    return arr

def add_documents(docs: List[Dict[str, Any]]) -> int:
    """Each doc: {text, kind, meta}"""
    global _index, _store, _next_id
    if _index is None:
        load_index()

    all_chunks = []
    chunk_meta = []
    for d in docs:
        text = d["text"]
        kind = d.get("kind", "other")
        meta = d.get("meta", {})
        for c in simple_chunk(text):
            all_chunks.append(c)
            chunk_meta.append({"kind": kind, "meta": meta})

    if not all_chunks:
        return len(_store)

    embs = embed_texts(all_chunks)
    ids = np.arange(_next_id, _next_id + len(all_chunks))
    _next_id += len(all_chunks)

    if isinstance(_index, faiss.IndexPreTransform):
        _index.add_with_ids(embs, ids)
    else:
        _index.add_with_ids(embs, ids)

    for i, cid in enumerate(ids):
        _store[int(cid)] = {"text": all_chunks[i], **chunk_meta[i]}

    save_index()
    return len(_store)

def search(query: str, k: int = 6) -> List[Dict[str, Any]]:
    if _index is None:
        load_index()
    q = embed_texts([query])
    D, I = _index.search(q, k)
    results = []
    for idx in I[0]:
        if int(idx) in _store:
            results.append(_store[int(idx)])
    return results