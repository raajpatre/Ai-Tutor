import json, shutil, sys
from app import config as C, store, rag, images

info = store.index_pdf(sys.argv[1])
chunks, vectors = store.load(info["topicId"])
tests = json.load(open("tests/golden.json"))

ok_answer = ok_image = image_total = 0
inside, outside = [], []
for t in tests:
    r = rag.answer(t["q"], chunks, vectors)
    img = images.pick_image(t["q"], r["answer"], r["grounded"])
    got = img["id"] if img else None
    (inside if t["answer"] else outside).append(r["top_score"])

    a = r["grounded"] == t["answer"]
    ok_answer += a
    i = True
    if "image" in t:
        i = got == t["image"]
        image_total += 1
        ok_image += i
    print("PASS" if a and i else "FAIL", round(r["top_score"], 2), got, t["q"])

print(f"answer/refuse: {ok_answer}/{len(tests)}   images: {ok_image}/{image_total}")
print("lowest in-chapter:", round(min(inside), 2), " highest off-topic:", round(max(outside), 2), " MIN_SIM:", C.MIN_SIM)
shutil.rmtree(store.tdir(info["topicId"]))