import os, tempfile
import httpx
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from . import config as C, store, rag, images

app = FastAPI(title="AI Tutor")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.exception_handler(httpx.HTTPError)
def model_down(request, exc):
    return JSONResponse(status_code=503,
                        content={"detail": "AI model unavailable. Is Ollama running?"})

def get_topic(topic_id):
    try:
        topic = store.load(topic_id)
    except ValueError:
        raise HTTPException(400, "Invalid topicId")
    if topic is None:
        raise HTTPException(404, "Unknown topicId. Upload a PDF first.")
    return topic

@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.post("/upload")
def upload(file: UploadFile = File(...)):
    data = file.file.read()
    if len(data) > C.MAX_PDF_MB * 1024 * 1024:
        raise HTTPException(413, "PDF is too large")
    if not data.startswith(b"%PDF"):              # real PDFs start like this
        raise HTTPException(400, "Not a real PDF")
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(data)
    try:
        return store.index_pdf(tmp.name)
    except ValueError as e:
        raise HTTPException(422, str(e))
    finally:
        os.unlink(tmp.name)                       # delete the temp copy

class ChatIn(BaseModel):
    topicId: str
    question: str = Field(min_length=2, max_length=500)

@app.post("/chat")
def chat(body: ChatIn):
    chunks, vectors = get_topic(body.topicId)
    question = body.question.strip()
    if not question:
        raise HTTPException(422, "Empty question")
    result = rag.answer(question, chunks, vectors)
    image = images.pick_image(question, result["answer"], result["grounded"])
    return {**result, "image": image}

@app.get("/images/{topic_id}")
def list_images(topic_id: str):
    get_topic(topic_id)
    return [{**i, "url": f"/static/images/{i['filename']}"} for i in images.IMAGES]