import re

SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")            # sentence breaks
HEAD = re.compile(r"^\d{1,2}\.\d(\.\d)?\s+[A-Z].{2,80}$")  # "11.2 Title"

def chunk_pages(pages, target_words=140, overlap_words=30):
    chunks, buf = [], []          # buf holds (sentence, page)
    section, fresh = "Introduction", False

    def size():
        return sum(len(s.split()) for s, _ in buf)

    def flush(keep_overlap):
        nonlocal buf, fresh
        if fresh and size() >= 15:
            chunks.append({
                "id": f"c{len(chunks):03d}",
                "text": " ".join(s for s, _ in buf),
                "pages": sorted({p for _, p in buf}),
                "section": section,
            })
        tail, n = [], 0
        if keep_overlap:
            for s, p in reversed(buf):
                n += len(s.split())
                if n > overlap_words * 2:
                    break
                tail.insert(0, (s, p))
                if n >= overlap_words:
                    break
        buf, fresh = tail, False

    def add(lines, page):
        nonlocal fresh
        for sentence in SENT.split(" ".join(lines)):
            words = sentence.split()
            # break up very long "sentences" (lists, formulas)
            for i in range(0, len(words), target_words):
                buf.append((" ".join(words[i:i + target_words]), page))
                fresh = True
                if size() >= target_words:
                    flush(True)

    for p in pages:
        para = []
        for line in p["text"].split("\n"):
            if HEAD.match(line):
                add(para, p["page"])
                flush(False)
                para, section = [], line
            else:
                para.append(line)
        add(para, p["page"])
    flush(False)
    return chunks