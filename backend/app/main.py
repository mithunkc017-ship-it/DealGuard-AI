from fastapi import FastAPI, HTTPException
from backend.app.models import NegotiationRequest
from backend.app.services.negotiation import run_negotiation
from backend.app.services.contract import contract_json, write_pdf
from backend.app.services.lyzr_adapter import lyzr_configuration_status
from fastapi.responses import FileResponse
from pathlib import Path
from fastapi.staticfiles import StaticFiles

app=FastAPI(title="DealGuard AI",version="0.1.0",
 description="Bounded B2B negotiation prototype for synthetic/demo procurement data.")

# Prototype-only in-memory storage. Use a database for persistence.
STORE={}
REQUESTS={}

@app.get("/health")
def health():
    return {"status":"ok","service":"dealguard-ai"}

@app.get("/api/v1/integrations/lyzr/status")
def lyzr_status():
    return lyzr_configuration_status()

@app.post("/api/v1/negotiate")
def negotiate(req: NegotiationRequest):
    result=run_negotiation(req)
    STORE[req.negotiation_id]=result
    REQUESTS[req.negotiation_id]=req
    return result

@app.get("/api/v1/negotiations/{negotiation_id}")
def get_negotiation(negotiation_id: str):
    if negotiation_id not in STORE: raise HTTPException(404,"Negotiation not found")
    return STORE[negotiation_id]

@app.post("/api/v1/contracts/{negotiation_id}/pdf")
def make_contract_pdf(negotiation_id: str):
    if negotiation_id not in STORE: raise HTTPException(404,"Negotiation not found")
    req=REQUESTS[negotiation_id]
    try: contract=contract_json(STORE[negotiation_id],req.item_name,req.quantity,req.currency)
    except ValueError as exc: raise HTTPException(409,str(exc))
    path=write_pdf(contract,f"artifacts/{negotiation_id}-draft-contract.pdf")
    return FileResponse(path,media_type="application/pdf",filename=f"{negotiation_id}-draft-contract.pdf")

@app.get("/api/v1/contracts/{negotiation_id}/json")
def get_contract_json(negotiation_id: str):
    if negotiation_id not in STORE: raise HTTPException(404,"Negotiation not found")
    req=REQUESTS[negotiation_id]
    try: return contract_json(STORE[negotiation_id],req.item_name,req.quantity,req.currency)
    except ValueError as exc: raise HTTPException(409,str(exc))
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
