"""The web API. Run from the project folder: uvicorn api:app --app-dir backend"""

from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from answer import build_answer, find_date_error, show_rule
from explain import has_llm_settings
from options import BANK_TYPES, PROBLEMS
from rate_limit import WINDOW_SECONDS, is_allowed
from search import embed_summary, load_chunks
from sms import read_sms

BACKEND = Path(__file__).resolve().parent
FRONTEND = BACKEND.parent / "frontend" / "dist"
CHUNKS = load_chunks(BACKEND / "chunks.jsonl")
RULES_BY_ID = {chunk["id"]: chunk for chunk in CHUNKS}
INDIA_TIME = timezone(timedelta(hours=5, minutes=30))


@asynccontextmanager
async def prepare_model(app):
    """Load the model and embed the rules before the first user arrives."""
    for chunk in CHUNKS:
        embed_summary(chunk["summary"])
    yield


app = FastAPI(title="UPI Problem Helper", lifespan=prepare_model)


class AnalyzeRequest(BaseModel):
    sms: str = Field(min_length=1, max_length=2000)


class AnswerRequest(BaseModel):
    problem: Literal[tuple(PROBLEMS)]
    bank_type: Literal[tuple(BANK_TYPES)]
    paid_on: date
    returned_on: date | None = None
    complained_on: date | None = None
    question: str = Field(default="", max_length=1000)
    amount: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    reference: str | None = Field(default=None, pattern=r"^\d{12}$")


def today_in_india():
    """Return today's date in India, even if the server is in another country."""
    return datetime.now(INDIA_TIME).date()


def check_rate_limit(request: Request):
    """Stop the request if this address has sent too many."""
    address = request.client.host if request.client else "unknown"
    if not is_allowed(address):
        raise HTTPException(
            429,
            "Too many requests. Please wait a minute and try again.",
            headers={"Retry-After": str(WINDOW_SECONDS)},
        )


@app.exception_handler(RequestValidationError)
def explain_wrong_input(request, error):
    """Say which fields are wrong. The input is not repeated, because it may be private."""
    problems = []
    for item in error.errors():
        field = item["loc"][-1] if item["loc"] else "request"
        problems.append(f"{field}: {item['msg']}")
    return JSONResponse({"detail": "Please check your input. " + "; ".join(problems)}, status_code=422)


@app.post("/api/analyze", dependencies=[Depends(check_rate_limit)])
def analyze(request: AnalyzeRequest):
    """Read the amount, date and reference from an SMS. The SMS is not saved or logged."""
    return read_sms(request.sms)


@app.post("/api/answer", dependencies=[Depends(check_rate_limit)])
def answer(request: AnswerRequest):
    """Return the rules, possible amount, explanation, next steps and complaint."""
    today = today_in_india()
    date_error = find_date_error(request.paid_on, request.returned_on, request.complained_on, today)
    if date_error:
        raise HTTPException(422, date_error)
    return build_answer(CHUNKS, today=today, **request.model_dump())


@app.get("/api/sources/{rule_id}")
def source(rule_id: str):
    """Return one rule with its official text and link."""
    if rule_id not in RULES_BY_ID:
        raise HTTPException(404, "There is no rule with this id.")
    return show_rule(RULES_BY_ID[rule_id])


@app.get("/api/health")
def health():
    """Say that the server is running, and whether an LLM is set up."""
    return {"status": "ok", "rules": len(CHUNKS), "llm_configured": has_llm_settings()}


# After "npm run build", the same server also serves the front end.
if FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True))
