from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.extract import ExtractionError, extract_issue
from app.schemas import PaymentIssue

app = FastAPI(title="Payops Copilot")

class ExtractRequest(BaseModel):
    text: str


@app.post("/extract", response_model=PaymentIssue)
def extract(req: ExtractRequest) -> PaymentIssue:
    try:
        return extract_issue(req.text)
    except ExtractionError as e:
        raise HTTPException(status_code=422, detail=str(e))