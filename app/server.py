"""DischargeNote as a web service.   python -m uvicorn app.server:app --port 8000"""
import hashlib

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.safe_app import respond
from app.settings import ROOT, SETTINGS, mode

app = FastAPI(title="DischargeNote lab")
VERSION = SETTINGS["app"]["version"]
GUIDELINES = hashlib.sha256((ROOT / "data" / "guidelines.jsonl").read_bytes()).hexdigest()[:12]


class Task(BaseModel):
    task: str = Field(min_length=3, max_length=500)


@app.get("/health")
def health():
    """Shows exactly what is running, so a check can compare it with what was approved."""
    return {"status": "ok", "version": VERSION, "mode": mode(), "guidelines": GUIDELINES}


@app.post("/instruction")
def instruction(body: Task):
    return respond(body.task, VERSION)
