import re
import pymupdf

# lines that are only junk: headers, footers, page numbers
NOISE = re.compile(r"^(Reprint \d{4}-\d{2}|SCIENCE|SOUND|OUND|\d{1,3})$", re.I)

def _clean(text):
    out = []
    for line in (l.strip() for l in text.splitlines()):
        if not line or NOISE.match(line):
            continue
        if out and line == out[-1]:       # same line twice in a row
            continue
        if out and out[-1].startswith("Fig.") and line.startswith(out[-1]):
            out[-1] = line
            continue
        out.append(line)
    return "\n".join(out)

def extract_pages(pdf_path):
    try:
        doc = pymupdf.open(pdf_path)
    except Exception as e:
        raise ValueError(f"Not a valid PDF: {e}")

    pages = []
    for number, page in enumerate(doc, start=1):
        mid = page.rect.width / 2
        # block = (x0, y0, x1, y1, text, block_no, type); type 0 = text
        blocks = [b for b in page.get_text("blocks") if b[6] == 0]
        blocks.sort(key=lambda b: (0 if b[0] < mid - 20 else 1, round(b[1]), b[0]))
        text = _clean("\n".join(b[4] for b in blocks))
        text = text.replace("= 1\nv\nT", "ν = 1/T (frequency = 1 / time period)")
        if text:
            pages.append({"page": number, "text": text})

    if sum(len(p["text"]) for p in pages) < 200:
        raise ValueError("No extractable text (scanned PDF?)")
    return pages