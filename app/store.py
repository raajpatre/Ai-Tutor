import json, os, uuid
import numpy as np
from . import config as C, llm
from .extract import extract_pages
from .chunker import chunk_pages

def tdir(topic_id):
    if not topic_id.isalnum():
        raise ValueError("bad topicId")
    return os.path.join(C.DATA_DIR, topic_id)

def index_pdf(path):
    pages = extract_pages(path)
    chunks = chunk_pages(pages)
    if not chunks:
        raise ValueError("No usable text found")

    vectors = []
    for i in range(0, len(chunks), 16):
        batch = ["search_document: " + c["text"] for c in chunks[i:i + 16]]
        vectors.append(llm.embed(batch))

    topic_id = uuid.uuid4().hex[:12]
    folder = tdir(topic_id)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "chunks.json"), "w") as f:
        json.dump(chunks, f)
    np.save(os.path.join(folder, "vectors.npy"), np.vstack(vectors))
    return {"topicId": topic_id, "pages": len(pages), "chunks": len(chunks)}

def load(topic_id):
    folder = tdir(topic_id)
    vector_file = os.path.join(folder, "vectors.npy")
    if not os.path.exists(vector_file):
        return None
    with open(os.path.join(folder, "chunks.json")) as f:
        chunks = json.load(f)
    return chunks, np.load(vector_file)