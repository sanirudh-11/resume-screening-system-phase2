from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dialogue_manager import DialogueManager

app = FastAPI(title="Phase 2 Rule-Based Resume Screening Chatbot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

dm = DialogueManager()


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    intent: Optional[str] = None
    context: Optional[Dict[str, Any]] = None


@app.post("/api/phase2/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    reply = dm.process(req.message)
    # best-effort intent exposure
    intent = ""
    try:
        intent, _, _ = dm.recognizer.recognize(req.message)
    except Exception:
        pass
    return {
        "reply": reply,
        "session_id": req.session_id,
        "intent": intent,
        "context": dict(dm.context),
    }


@app.get("/api/phase2/facts")
def facts():
    return {"facts": dm.facts}


@app.get("/api/phase2/rules")
def rules():
    return {"rules": [str(r) for r in dm.rules]}


@app.get("/api/phase2/summary")
def summary():
    from knowledge_base import get_fact_summary
    return get_fact_summary()


@app.get("/api/phase2/health")
def health():
    return {"status": "ok", "mode": "offline-rule-based"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)
