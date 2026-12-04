# app/chatbot_api.py

import logging
import os
import time
from pathlib import Path
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .database import create_table, log_qa_interaction
from .debug_chroma import chroma_query
from .embed_documents import query_ollama, load_config
from .utils import truncate_context
from .evaluate_metrics import get_bleu_score, get_rouge_score

logger = logging.getLogger(__name__)

app = FastAPI()

# Initialize the log table without deleting previous interactions
@app.on_event("startup")
async def on_startup():
    create_table()

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/ask")
async def ask(
    question: str = Form(...),
    model_name: str = Form(None)
):
    start = time.perf_counter()
    model = model_name or os.getenv("MODEL_NAME", load_config()["model_name"])

    # 1) Fetch & truncate context
    try:
        docs = chroma_query(question)
        context = truncate_context(docs)
    except Exception:
        logger.exception("Context fetch failed")
        return JSONResponse({"error": "Retrieval failed; build the local index first."}, status_code=503)

    # 2) Get answer
    try:
        answer = query_ollama(question, context, model)
    except Exception:
        logger.exception("Generation failed")
        return JSONResponse({"error": "Generation failed; check the Ollama service."}, status_code=503)

    response_time = round(time.perf_counter() - start, 4)

    # 3) Compute metrics
    try:
        bleu = get_bleu_score(question, answer)
        rouge = get_rouge_score(question, answer)
        eval_score = round((bleu + rouge) / 2, 4)
    except Exception:
        logger.exception("Metric calculation failed")
        bleu = rouge = eval_score = None

    # 4) (Optional) confidence placeholder
    confidence = None

    # 5) Log to DB
    try:
        log_qa_interaction(
            question=question,
            answer=answer,
            response_time=response_time,
            evaluation_score=eval_score,
            context=context,
            confidence_score=confidence,
            bleu_score=bleu,
            rouge_score=rouge
        )
    except Exception:
        logger.exception("Interaction logging failed")

    # 6) Return full JSON
    return JSONResponse({
        "answer": answer,
        "response_time": response_time,
        "evaluation_score": eval_score,
        "bleu_score": bleu,
        "rouge_score": rouge,
        "context": context
    })
