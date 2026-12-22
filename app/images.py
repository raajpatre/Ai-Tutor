import json, os
from . import config as C, llm

with open("data/images.json") as f:
    IMAGES = json.load(f)
for item in IMAGES:
    path = os.path.join("static/images", item["filename"])
    assert os.path.exists(path), f"missing {path}"

_vectors = None

def image_vectors():               # embed the labels once, then reuse
    global _vectors
    if _vectors is None:
        _vectors = llm.embed([
            f"search_document: {i['title']}. {', '.join(i['keywords'])}. {i['description']}"
            for i in IMAGES])
    return _vectors

def pick_image(question, answer_text, grounded=True):
    if not grounded:
        return None
    q = llm.embed(["search_query: " + question,
                   "search_query: " + answer_text[:500]])
    vecs = image_vectors()
    scores = 0.6 * (vecs @ q[0]) + 0.4 * (vecs @ q[1])

    both = (question + " " + answer_text).lower()
    for n, item in enumerate(IMAGES):
        scores[n] += 0.03 * sum(k in both for k in item["keywords"])

    best = int(scores.argmax())
    if scores[best] < C.IMG_MIN_SIM:
        return None
    item = IMAGES[best]
    return {**item, "url": f"/static/images/{item['filename']}",
            "score": round(float(scores[best]), 3)}