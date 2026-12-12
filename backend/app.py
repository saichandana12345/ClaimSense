
from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.store import (
    get_all_claims,
    get_claim_by_id,
    create_claim,
    add_claim_document
)

from backend.agent import run_investigation_agent
from backend.chatbot import investigator_chat
from backend.tools import create_investigation_note
from backend.store import update_claim_status


app = FastAPI(
    title="ClaimSense API",
    version="1.0.0",
    description="AI-powered motor insurance claim investigation system"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class ClaimSubmissionRequest(BaseModel):
    customer: str = Field(min_length=2, max_length=100)
    policy_number: str = Field(min_length=3, max_length=50)
    policy_type: str = Field(min_length=2, max_length=50)
    policy_valid_from: str
    policy_valid_to: str
    incident_date: str
    vehicle_type: str = Field(min_length=2, max_length=50)
    vehicle_age: int = Field(ge=0, le=100)
    claim_amount: float = Field(gt=0)
    repair_estimate: float = Field(ge=0)
    incident_description: str = Field(min_length=10, max_length=2000)
    additional_notes: str = Field(default="", max_length=2000)
    documents_submitted: list[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    claim_id: str
    message: str


class StatusUpdateRequest(BaseModel):
    new_status: str
    human_confirmed: bool = False


class NoteRequest(BaseModel):
    note: str


class DocumentSubmissionRequest(BaseModel):
    document_name: str = Field(min_length=2, max_length=100)


@app.get("/")
def home():
    return {
        "message": "Welcome to ClaimSense API",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "ClaimSense API"
    }


@app.get("/claims")
def list_claims():
    return get_all_claims()


@app.post("/claims")
def submit_claim_endpoint(request: ClaimSubmissionRequest):
    claim_data = request.dict()
    claim_data["submission_date"] = date.today().isoformat()

    try:
        new_claim = create_claim(claim_data)

        return {
            "message": "Claim submitted successfully.",
            "claim": new_claim
        }

    except (RuntimeError, ValueError) as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.get("/claims/{claim_id}")
def claim_details(claim_id: str):
    claim = get_claim_by_id(claim_id)

    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found.")

    return claim


@app.post("/claims/{claim_id}/analyse")
def analyse_claim_endpoint(claim_id: str):
    from backend.ai_claim_engine import analyse_claim_with_ai

    claim = get_claim_by_id(claim_id)

    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found.")

    result = analyse_claim_with_ai(claim)
    return result


@app.post("/claims/{claim_id}/investigate")
def investigate_claim_endpoint(claim_id: str):
    result = run_investigation_agent(claim_id)
    return result


@app.post("/claims/{claim_id}/documents")
def submit_claim_document(
    claim_id: str,
    request: DocumentSubmissionRequest
):
    try:
        claim = add_claim_document(
            claim_id,
            request.document_name
        )

        if claim is None:
            raise HTTPException(
                status_code=404,
                detail="Claim not found."
            )

        return {
            "status": "success",
            "message": "Document recorded successfully.",
            "claim_id": claim_id,
            "documents_submitted": claim.get("documents_submitted", [])
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    return investigator_chat(
        message=request.message,
        claim_id=request.claim_id
    )


@app.post("/claims/{claim_id}/status")
def update_status_endpoint(
    claim_id: str,
    request: StatusUpdateRequest
):
    if not request.human_confirmed:
        raise HTTPException(
            status_code=403,
            detail="Human confirmation is required."
        )

    try:
        claim = update_claim_status(
            claim_id,
            request.new_status
        )

        if claim is None:
            raise HTTPException(
                status_code=404,
                detail="Claim not found."
            )

        return {
            "status": "success",
            "claim_id": claim_id,
            "new_status": claim["investigation_status"]
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/claims/{claim_id}/notes")
def add_note_endpoint(claim_id: str, request: NoteRequest):
    claim = get_claim_by_id(claim_id)

    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found.")

    return create_investigation_note(
    claim_id,
    request.note
)